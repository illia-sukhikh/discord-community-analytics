"""Collect message metadata from one Discord server into PostgreSQL.

Saved per message: ID, channel, time and an author code.
Texts, files, nicknames and Discord user IDs are never saved.
Every run continues where the last one stopped.
"""

import argparse
import hashlib
import hmac
import logging
import os
import sys

import discord
from dotenv import load_dotenv
from sqlalchemy import Engine, create_engine, text

BATCH_SIZE = 1000
KEPT_TYPES = {discord.MessageType.default, discord.MessageType.reply}

SAVE_CHANNEL = text("""
    INSERT INTO channels
        (channel_id, parent_id, channel_name, category_name, channel_kind, is_hidden)
    VALUES
        (:channel_id, :parent_id, :channel_name, :category_name, :channel_kind, :is_hidden)
    ON CONFLICT (channel_id) DO UPDATE SET
        channel_name  = EXCLUDED.channel_name,
        category_name = EXCLUDED.category_name,
        is_hidden     = EXCLUDED.is_hidden
    RETURNING last_seen_id
""")

SAVE_MESSAGES = text("""
    INSERT INTO messages (message_id, channel_id, author_code, created_at)
    VALUES (:message_id, :channel_id, :author_code, :created_at)
    ON CONFLICT (message_id) DO NOTHING
""")

SAVE_POSITION = text("""
    UPDATE channels SET last_seen_id = :last_seen_id WHERE channel_id = :channel_id
""")


def make_author_code(user_id: int, key: bytes) -> str:
    """Turn a Discord user ID into a code that cannot be repeated without the key."""
    return hmac.new(key, str(user_id).encode(), hashlib.sha256).hexdigest()


def is_member_message(message: discord.Message) -> bool:
    """Keep messages written by people; skip bots, webhooks and system notices."""
    return (
        not message.author.bot
        and message.webhook_id is None
        and message.type in KEPT_TYPES
    )


def describe_channel(channel: discord.abc.GuildChannel | discord.Thread) -> dict:
    """Prepare one row for the channels table."""
    is_thread = isinstance(channel, discord.Thread)
    source = channel.parent if is_thread else channel
    is_hidden = True
    if source is not None and channel.type is not discord.ChannelType.private_thread:
        everyone = channel.guild.default_role
        is_hidden = not source.permissions_for(everyone).view_channel
    category = source.category if source is not None else None
    return {
        "channel_id": channel.id,
        "parent_id": channel.parent_id if is_thread else None,
        "channel_name": channel.name,
        "category_name": category.name if category else None,
        "channel_kind": channel.type.name,
        "is_hidden": is_hidden,
    }


async def find_threads(guild: discord.Guild) -> list[discord.Thread]:
    """Find active and archived threads of all text channels and forums."""
    threads = {thread.id: thread for thread in await guild.active_threads()}
    for channel in [*guild.text_channels, *guild.forums]:
        searches = [channel.archived_threads(limit=None)]
        if channel.type is discord.ChannelType.text:
            searches.append(channel.archived_threads(private=True, limit=None))
        for search in searches:
            try:
                async for thread in search:
                    threads[thread.id] = thread
            except discord.Forbidden:
                print(f"No access to the threads of #{channel.name}, skipped")
    return list(threads.values())


class Collector(discord.Client):
    """Log in, read the history of every channel once and disconnect."""

    def __init__(
        self, engine: Engine, key: bytes, guild_id: int, limit: int | None
    ) -> None:
        intents = discord.Intents.none()
        intents.guilds = True
        super().__init__(intents=intents)
        self.engine = engine
        self.key = key
        self.guild_id = guild_id
        self.limit = limit
        self.opt_outs: set[str] = set()
        self.started = False
        self.finished = False
        self.error: Exception | None = None

    async def setup_hook(self) -> None:
        print("[2/4] Token accepted. Waiting for the server list ...", flush=True)

    async def on_ready(self) -> None:
        if self.started:  # Discord may send "ready" again after a reconnect
            return
        self.started = True
        print("[3/4] Connected. Opening the database ...", flush=True)
        try:
            await self.collect()
            self.finished = True
        except Exception as error:
            self.error = error
        finally:
            await self.close()

    async def collect(self) -> None:
        guild = self.get_guild(self.guild_id)
        if guild is None:
            raise RuntimeError("Server not found. Check GUILD_ID in .env.")

        with self.engine.begin() as connection:
            self.opt_outs = set(
                connection.scalars(text("SELECT author_code FROM opt_outs"))
            )
            for forum in guild.forums:  # forums hold threads, not messages
                connection.execute(SAVE_CHANNEL, describe_channel(forum))

        print("[4/4] Database is ready. Looking for threads ...", flush=True)
        channels = [*guild.text_channels, *await find_threads(guild)]
        total_read = total_saved = 0
        for number, channel in enumerate(channels, start=1):
            try:
                read, saved = await self.collect_channel(channel)
            except (discord.Forbidden, discord.NotFound):
                print(f"[{number}/{len(channels)}] {channel.name}: no access, skipped")
                continue
            total_read += read
            total_saved += saved
            print(
                f"[{number}/{len(channels)}] {channel.name}: read {read}, saved {saved}",
                flush=True,
            )
        print(f"Done. Read {total_read} messages, saved {total_saved}.")

    async def collect_channel(
        self, channel: discord.TextChannel | discord.Thread
    ) -> tuple[int, int]:
        """Read new messages of one channel, oldest first."""
        with self.engine.begin() as connection:
            last_seen = connection.scalar(SAVE_CHANNEL, describe_channel(channel))

        after = discord.Object(id=last_seen) if last_seen else None
        rows: list[dict] = []
        read = saved = 0
        async for message in channel.history(
            limit=self.limit, after=after, oldest_first=True
        ):
            read += 1
            last_seen = message.id
            if is_member_message(message):
                author_code = make_author_code(message.author.id, self.key)
                if author_code not in self.opt_outs:
                    rows.append(
                        {
                            "message_id": message.id,
                            "channel_id": channel.id,
                            "author_code": author_code,
                            "created_at": message.created_at,
                        }
                    )
            if read % BATCH_SIZE == 0:
                saved += self.save(channel.id, rows, last_seen)
                rows = []
                print(f"    {channel.name}: {read} read ...", flush=True)
        if read:
            saved += self.save(channel.id, rows, last_seen)
        return read, saved

    def save(self, channel_id: int, rows: list[dict], last_seen: int) -> int:
        """Write messages and the new position together: both or nothing."""
        with self.engine.begin() as connection:
            if rows:
                connection.execute(SAVE_MESSAGES, rows)
            connection.execute(
                SAVE_POSITION, {"channel_id": channel_id, "last_seen_id": last_seen}
            )
        return len(rows)


def read_setting(name: str) -> str:
    """Return a value from .env or stop with a clear message."""
    value = os.getenv(name, "").strip()
    if not value:
        sys.exit(f"{name} is empty. Check the .env file.")
    return value


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--limit", type=int, help="read at most this many messages per channel"
    )
    limit = parser.parse_args().limit

    load_dotenv()
    token = read_setting("DISCORD_TOKEN")
    guild_id = int(read_setting("GUILD_ID"))
    try:
        key = bytes.fromhex(read_setting("AUTHOR_HASH_KEY"))
    except ValueError:
        sys.exit("AUTHOR_HASH_KEY must be the 64 characters from the command.")
    if len(key) != 32:
        sys.exit("AUTHOR_HASH_KEY must be 64 characters long.")
    engine = create_engine(read_setting("DATABASE_URL"))

    client = Collector(engine, key, guild_id, limit)
    try:
        print("[1/4] Connecting to Discord ...", flush=True)
        client.run(token, log_level=logging.WARNING)  # show connection problems
    except discord.LoginFailure:
        sys.exit("Discord rejected the token. Reset it and update .env.")
    except OSError as error:
        sys.exit(f"No connection to Discord: {error}")
    if client.error:
        sys.exit(f"Stopped: {client.error}\nSaved data is safe, run again to continue.")
    if not client.finished:
        print("Interrupted. Saved data is safe, run again to continue.")


if __name__ == "__main__":
    main()
