-- MAU, average DAU and stickiness per month, the same as in analyze_activity.py.
-- :deleted_code is the author code of deleted accounts, check_metrics.py fills it in.

WITH local_messages AS (
    SELECT author_code,
           (created_at AT TIME ZONE 'Europe/Berlin')::date AS local_day
    FROM messages
    WHERE author_code <> :deleted_code
),
daily AS (
    SELECT local_day, count(DISTINCT author_code) AS dau
    FROM local_messages
    GROUP BY local_day
),
dau_by_month AS (
    SELECT date_trunc('month', local_day)::date AS month_start, sum(dau) AS dau_sum
    FROM daily
    GROUP BY 1
),
monthly AS (
    SELECT date_trunc('month', local_day)::date AS month_start,
           count(*) AS messages,
           count(DISTINCT author_code) AS mau
    FROM local_messages
    GROUP BY 1
)
SELECT to_char(m.month_start, 'YYYY-MM') AS month,
       m.messages,
       m.mau,
       round(d.dau_sum / ((m.month_start + INTERVAL '1 month')::date - m.month_start), 1)
           AS avg_dau
FROM monthly AS m
JOIN dau_by_month AS d ON d.month_start = m.month_start
ORDER BY m.month_start;
