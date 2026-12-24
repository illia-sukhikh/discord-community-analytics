"""Check that the bot can log in and see the server. Reads no messages."""

import os
import sys

import discord
from dotenv import load_dotenv


def describe_guild(guild: discord.Guild) -> str:
    """Return a short report about what the bot can read on one server."""
    permissions = guild.me.guild_permissions
    readable = [
        channel
        for channel in guild.text_channels
        if channel.permissions_for(guild.me).view_channel
        and channel.permissions_for(guild.me).read_message_history
    ]
    hidden = [
        channel
        for channel in readable
        if not channel.permissions_for(guild.default_role).view_channel
    ]
    return "\n".join(
        [
            f"Server: {guild.name}",
            f"Server ID: {guild.id}",
            f"Administrator: {'YES, please turn it off' if permissions.administrator else 'no'}",
            f"Text channels the bot can read: {len(readable)}",
            f"  of them hidden from @everyone: {len(hidden)}",
        ]
    )


class CheckClient(discord.Client):
    """Log in, print the report and disconnect."""

    async def on_ready(self) -> None:
        print(f"Logged in as {self.user}")
        for guild in self.guilds:
            print(describe_guild(guild))
        if not self.guilds:
            print("The bot is not on any server.")
        await self.close()


def main() -> None:
    load_dotenv()
    token = os.getenv("DISCORD_TOKEN")
    if not token:
        sys.exit("DISCORD_TOKEN is empty. Check the .env file.")

    intents = discord.Intents.none()
    intents.guilds = True  # server and channel list only, no messages

    try:
        CheckClient(intents=intents).run(token, log_handler=None)
    except discord.LoginFailure:
        sys.exit("Discord rejected the token. Reset it and update .env.")


if __name__ == "__main__":
    main()
