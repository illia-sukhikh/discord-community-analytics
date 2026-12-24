-- Tables for the message history of one Discord server.
-- Run once in the database discord_analytics.

CREATE TABLE IF NOT EXISTS channels (
    channel_id    BIGINT PRIMARY KEY,
    parent_id     BIGINT,                 -- for threads: the channel they belong to
    channel_name  TEXT    NOT NULL,
    category_name TEXT,
    channel_kind  TEXT    NOT NULL,       -- text, thread, forum ...
    is_hidden     BOOLEAN NOT NULL,       -- hidden from @everyone (archive, team ...)
    last_seen_id  BIGINT                  -- last message read, the next run starts here
);

CREATE TABLE IF NOT EXISTS messages (
    message_id  BIGINT PRIMARY KEY,       -- Discord ID, blocks duplicates
    channel_id  BIGINT      NOT NULL REFERENCES channels (channel_id),
    author_code CHAR(64)    NOT NULL,     -- HMAC-SHA256 of the Discord user ID
    created_at  TIMESTAMPTZ NOT NULL      -- exact moment, reported in Europe/Berlin
);

CREATE TABLE IF NOT EXISTS opt_outs (
    author_code CHAR(64) PRIMARY KEY,     -- the collector skips these members
    added_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_messages_channel ON messages (channel_id, message_id);
CREATE INDEX IF NOT EXISTS idx_messages_author  ON messages (author_code, created_at);
CREATE INDEX IF NOT EXISTS idx_messages_created ON messages (created_at);
