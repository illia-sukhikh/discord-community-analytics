-- Size and retention of every season, the same as in analyze_activity.py.
-- check_metrics.py creates the temporary table seasons from reports/seasons.csv.

WITH local_messages AS (
    SELECT DISTINCT author_code,
           (created_at AT TIME ZONE 'Europe/Berlin')::date AS local_day
    FROM messages
    WHERE author_code <> :deleted_code
),
first_days AS (
    SELECT author_code, min(local_day) AS first_day
    FROM local_messages
    GROUP BY author_code
),
season_members AS (
    SELECT DISTINCT s.season, l.author_code
    FROM seasons AS s
    JOIN local_messages AS l ON l.local_day BETWEEN s.start_day AND s.end_day
),
next_main AS (
    SELECT s.season, min(n.season) AS next_season
    FROM seasons AS s
    JOIN seasons AS n ON n.season > s.season AND n.kind = 'main'
    GROUP BY s.season
),
flags AS (
    SELECT sm.season,
           f.first_day >= s.start_day AS is_newcomer,
           EXISTS (
               SELECT 1
               FROM local_messages AS l
               WHERE l.author_code = sm.author_code
                 AND l.local_day BETWEEN s.end_day + 29 AND s.end_day + 56
           ) AS has_stayed,
           EXISTS (
               SELECT 1
               FROM season_members AS later
               WHERE later.author_code = sm.author_code
                 AND later.season = nm.next_season
           ) AS has_returned
    FROM season_members AS sm
    JOIN seasons AS s ON s.season = sm.season
    JOIN first_days AS f ON f.author_code = sm.author_code
    LEFT JOIN next_main AS nm ON nm.season = sm.season
)
SELECT season,
       count(*) AS members,
       round(100.0 * count(*) FILTER (WHERE is_newcomer) / count(*), 1) AS newcomers_pct,
       round(100.0 * count(*) FILTER (WHERE has_stayed) / count(*), 1) AS stayed_pct,
       round(100.0 * count(*) FILTER (WHERE has_returned) / count(*), 1) AS returned_pct
FROM flags
GROUP BY season
ORDER BY season;
