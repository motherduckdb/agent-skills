-- A missing key, a gap and an overlapping price window can hide behind a plausible total.
-- Check that event_id is unique and non-null before adapting this to your data.
-- This fixture assumes inclusive starts, exclusive ends and an open end for NULL.
WITH events(event_id, segment, plan_id, occurred_on) AS (
    VALUES (1, 'new', NULL, DATE '2026-03-03'),
           (2, 'new', 10,   DATE '2026-03-03'),
           (3, 'new', 20,   DATE '2026-03-03'),
           (4, 'existing', 30, DATE '2026-03-03')
), prices(plan_id, starts_on, ends_on) AS (
    VALUES (10, DATE '2026-03-04', NULL),
           (20, DATE '2026-03-01', DATE '2026-03-05'),
           (20, DATE '2026-03-03', NULL),
           (30, DATE '2026-03-01', DATE '2026-03-03'),
           (30, DATE '2026-03-03', NULL)
), coverage AS (
    SELECT e.segment, e.event_id, e.plan_id, count(p.plan_id) AS matches
    FROM events e
    LEFT JOIN prices p ON e.plan_id = p.plan_id
        AND e.occurred_on >= p.starts_on
        AND (e.occurred_on < p.ends_on OR p.ends_on IS NULL)
    GROUP BY ALL
)
SELECT segment, count(*) AS base_rows,
       count(*) FILTER (WHERE plan_id IS NULL) AS missing_key,
       count(*) FILTER (WHERE plan_id IS NOT NULL AND matches = 0) AS unmatched,
       count(*) FILTER (WHERE matches = 1) AS matched_once,
       count(*) FILTER (WHERE matches > 1) AS ambiguous
FROM coverage
GROUP BY segment
ORDER BY segment;
