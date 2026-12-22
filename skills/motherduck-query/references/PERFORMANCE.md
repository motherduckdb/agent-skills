# Query Performance and Troubleshooting

Diagnose before tuning: decide whether a slow query is limited by compute, by data transfer, or by waiting for a busy Duckling.

## Contents

| Section | Covers |
| --- | --- |
| Read the Plan | `EXPLAIN`, `EXPLAIN ANALYZE`, warning signs |
| Use Query History | Columns that explain slowness |
| Fix the Query | Filters, joins, columns, types, sort order |
| Rewrite Nested-Loop Joins | `OR`, `CASE`, `LIKE` and mixed-column join conditions |
| Reduce Data Transfer | Local versus cloud work |
| Size the Duckling | When a bigger instance is the fix |
| Concurrency | Writes, read scaling |

## Read the Plan

```sql
EXPLAIN SELECT ...;                       -- plan only; (L) local, (R) remote operators
EXPLAIN ANALYZE SELECT ...;               -- runs it; actual time and rows per operator
EXPLAIN (ANALYZE, FORMAT JSON) SELECT ...; -- tree view in the MotherDuck editor
```

Warning signs:

- an operator emitting far more rows than the final result (a missing or non-pushed filter)
- a scan reading most of a large table with no filter applied inside the scan
- `UPLOAD_*` or `DOWNLOAD_*` operators moving large volumes between the client and the cloud
- a join producing more rows than either input (non-unique keys or an accidental cross join)

## Use Query History

```sql
SELECT query_id, start_time, execution_time, wait_time,
       bytes_spilled_to_disk, bytes_uploaded, bytes_downloaded,
       instance_type, user_agent, query_text
FROM md_information_schema.query_history
ORDER BY start_time DESC
LIMIT 20;
```

- High `wait_time` relative to `execution_time`: the Duckling is busy; spread load or add read scaling.
- Non-zero `bytes_spilled_to_disk`: the query outgrew memory; reduce the working set or move to a larger Duckling.
- Large `bytes_uploaded` or `bytes_downloaded`: hybrid (dual) execution is moving data; keep the work on one side.
- `instance_type` tells you which Duckling size ran it; `user_agent` tells you which workload sent it.
- `query_history` can lag. `md_information_schema.recent_queries` refreshes every few seconds and includes running queries. The UI can cancel running queries, and the Duckling Overview shows per-Duckling trends.

## Fix the Query

- Keep single-table predicates simple so they push down into the scan; a predicate spanning two tables cannot be pushed down.
- Filter or pre-aggregate the large side in a subquery before joining.
- Look for `BLOCKWISE_NL_JOIN` or `NESTED_LOOP_JOIN` in the plan (text plans print `Blockwise Nl Join`). They compare every pair of rows, and a larger Duckling only hides that. See [Rewrite Nested-Loop Joins](#rewrite-nested-loop-joins).
- Join on keys that are unique on at least one side; deduplicate first when they are not.
- Select only the columns you need; storage is columnar.
- Store numbers and timestamps as native types, not text.
- Rebuild large tables ordered by the column most queries filter on (`CREATE OR REPLACE TABLE ... AS SELECT ... ORDER BY <col>`), or sort at load time, so scans skip row groups.
- Use `LIMIT` or `USING SAMPLE` while exploring.
- Prefer Parquet for external files so scans prune columns and push down predicates.
- Materialize expensive results that many readers repeat into a serving table.

## Rewrite Nested-Loop Joins

A hash join needs at least one plain equality between an expression on the left and one on the right. These conditions have none:

- `a.x = b.x OR a.y = b.y`
- `CASE WHEN ... THEN a.x = b.x ELSE ... END`
- `a.name LIKE '%' || b.name || '%'`
- one expression that mixes columns from both sides, such as `a.x - b.x = 0`

Split an `OR` into one equality join per branch. `UNION` keeps each matching pair once:

```sql
SELECT o.order_id, c.customer_id
FROM "analytics"."main"."orders" AS o
JOIN "analytics"."main"."customers" AS c ON o.email = c.email
UNION
SELECT o.order_id, c.customer_id
FROM "analytics"."main"."orders" AS o
JOIN "analytics"."main"."customers" AS c ON o.phone = c.phone;
```

Select the unique key of both sides, because `UNION` also removes real duplicate rows. For a left join, add the unmatched left rows after the union. For other conditions, precompute a normalized key on each side or add a selective equality such as tenant or date. `IS NOT DISTINCT FROM` and `coalesce(a.x, '') = coalesce(b.x, '')` still use a hash join. Confirm a hash join in the new plan and compare row counts with the original on a small sample.

## Reduce Data Transfer

- Keep tables that are queried together in `md:` databases so the whole query runs in the cloud.
- Filter local data before joining it with cloud tables.
- Load large local datasets into MotherDuck instead of attaching them for repeated queries.

## Size the Duckling

Start small and move up on evidence (spilling or timeouts), not by default: Pulse for ad hoc work and dashboards, Standard for recurring analytics, Jumbo for large joins and heavy aggregations, Mega and Giga beyond that (with longer startup). Resize in the UI or through the Duckling configuration API (see `motherduck-rest-api`). Verify current sizes and plan availability in the Duckling sizes docs.

## Concurrency

- Batch through the database owner’s single read-write Duckling. Concurrent writes share memory and can conflict. Serialize overlapping changes and retry only a complete replay-safe transaction.
- Separate a slow query from queueing under load. Profile the former. For the latter, bound in-flight requests and test a small read-scaling pool at comparable traffic. Track p95 latency, billed uptime and replica lag. Stable `session_name` aids personalized reads.
