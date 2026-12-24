# Discord Community Analytics

> Message history of a Discord server → PostgreSQL → pandas and SQL → what a season-driven community keeps after the peak.

**Business question:** the community lives in seasons. How many members stay after a season, how many come back for the next one, and what should the moderators do?

**Short answer:** silence after a season does not mean that members are lost. After the 2025 season only 4% were still writing, yet 46% came back for the 2026 season.

## Data

I have been running this server since 2022. Its members play role-playing game seasons together and rest in between.

- **135,731 messages by 753 members**, 4 November 2022 to 24 December 2026.
- **Saved for each message:** message ID, channel, timestamp and a pseudonymous author code (HMAC-SHA256).
- **Not saved:** message texts, files and nicknames. Only code and summary numbers are published here, never the records or the name of the server.

Details: [PRIVACY.md](PRIVACY.md).

## Method

1. **Collect:** `collect_history.py` reads all text channels and threads through the Discord API. It loads incrementally: after a break it continues where it stopped, without duplicates.
2. **Clean:** bots, webhooks and system notices are skipped. 3,319 messages of deleted accounts are left out, because Discord merges those accounts into a single author.
3. **Find seasons:** a season is a peak of weekly active members that rises by at least 15% of the record week and is at least 1.5 times higher than the quiet weeks around it. Main seasons have at least half as many members as the largest one.
4. **Measure:** for every season, the share of members who still write 5–8 weeks later and the share who return for the next main season. Also DAU, MAU and stickiness per month.
5. **Verify:** the metrics are calculated a second time in SQL. All 173 compared numbers match.

## Findings

### 1. The community lives in seasons

Eight peaks cover a third of the weeks but contain 71% of all messages. The 2026 season was the largest so far, with 213 members.

![Weekly activity](reports/01_weekly_activity.png)

### 2. Few members stay after a season, but many come back

| Main season | Members | Still writing after 5–8 weeks | Came back for the next main season |
| --- | --- | --- | --- |
| Nov 2022 – Jan 2023 | 187 | not measurable | 25% |
| Aug – Oct 2023 | 202 | 16% | 19% |
| Jun – Aug 2025 | 128 | 4% | 46% |
| Jul – Aug 2026 | 213 | 21% | no next season yet |

![Season retention](reports/03_season_retention.png)

### 3. A small core carries the conversation

The most active 10% of members wrote 87% of all messages, and 36% of members wrote on one day only. Most members are around between 16:00 and 21:59 (Berlin time); the hour matters more than the weekday.

![Active hours](reports/02_active_hours.png)

## Recommendation

1. **Do not fight the quiet months.** Keep a way to reach former members and invite them personally before the next season.
2. **Give newcomers a role on their first day,** because one in three members never writes on a second day.
3. **Start events between 16:00 and 21:00.**

To measure it: compare the return rate of the 2026 season with the 46% of the season before.

## Limitations

- **Seasons are derived from the data.** The analysis shows what remains after a peak, not what caused it.
- **Some old channels were deleted** and are missing in the history. Earlier years and the quiet months of 2025 may be understated.
- **Text only.** Voice channels and silent readers are not visible.
- **The breaks between seasons differ** (20 months before the 2025 season, 10 months before 2026), so the return rates are not strictly comparable.

## Run it

Needs Python 3.13, PostgreSQL and a Discord bot with the permissions View Channels and Read Message History.

```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Fill in `.env`, create the database `discord_analytics` and run `sql/01_schema.sql` in it. Then:

```bat
python check_bot.py
python collect_history.py
python analyze_activity.py
python check_metrics.py
```

`forget_member.py` deletes all records of one member on request.

## Kurzfassung (DE)

Analyse einer saisonalen Discord-Community mit Python, PostgreSQL und pandas (135.731 Nachrichten, 753 Mitglieder, 2022–2026). Kernergebnis: Nach der Saison 2025 schrieben nur noch 4 % der Mitglieder, zur nächsten Saison kamen aber 46 % zurück. Empfehlung: ehemalige Mitglieder vor dem Saisonstart persönlich einladen, statt die ruhigen Monate zu bekämpfen.

## AI assistance

I built this project with Claude: the AI wrote the code, I ran it on my own server, checked the numbers and contributed the knowledge about the community.
