---
name: motherduck-query
description: Write, fix or speed up any SQL query on MotherDuck, even a simple one, and classify data with prompt_jev. Use before writing SQL, because MotherDuck rejects some common patterns.
argument-hint: [query-or-task]
license: MIT
---

# Query MotherDuck

## Prerequisites

- An established MotherDuck connection (or an active MotherDuck MCP server)
- Target database and tables identified

## Default Posture

- When MotherDuck MCP is available and the SQL answers a business question, call `get_query_guide` first, then read only the relevant Guide topics and validate their claims against the live schema.
- Write DuckDB SQL, not PostgreSQL SQL, even when using the PG endpoint.
- Prefer fully qualified `"database"."schema"."table"` names; they are required once more than one database or share is attached.
- Preserve result grain. For independent one-to-many joins, aggregate each child to the parent key before combining totals. For lookups, count matches per base row by reporting group, separating null keys, no match and multiple matches. Keep validity conditions in the left join and confirm date boundaries before reporting.
- Filter early, aggregate early, and prefer serving tables or summaries for repeated reads. For native `VARIANT` columns, project and cast specific fields early and check scan projections in `EXPLAIN`. Keep the optimizer enabled on MotherDuck.
- Check for side effects before treating a statement as read-only. Keep data-modifying CTEs at the top level. In a notebook, rerunning a busy cell with Cmd/Ctrl+Enter cancels and restarts it. Earlier statements may already have committed. Verify before replaying writes.
- Keep SQL obvious, multi-line, and explicit about grain, filters, and output shape.
- Use hosted MCP `query` for reads. DDL, DML, `ATTACH`, `DETACH`, snapshot, restore and `SHUTDOWN` operations change state. For `query_rw`, specify the exact change, require write authorization and follow the active tool's confirmation rules. Supply `database` for table operations. Never switch tools to bypass a denial.
- Hosted MCP `query` and `query_rw` stop at 55 seconds and return at most 2,000 rows or 50,000 characters. Aggregate and filter in SQL. After a timeout reduce the scan or fix the plan instead of resending the same statement. Run longer work from a DuckDB client or a Flight.
- Write `AS` before every alias, since bare keyword aliases such as `days` or `any` fail. Use explicit `GROUP BY` keys with `QUALIFY`, which rejects `GROUP BY ALL`. Parenthesize a cast before slicing it: `(x::VARCHAR)[1:7]`.
- Check `truncated` and `warning` before interpreting results. Use a SQL aggregate for totals. A returned row count can describe only the preview.
- Only the database owner's read-write Duckling accepts writes. Keep a transaction on one connection and write one database per transaction. After a timeout check the committed batch before replaying it.
- Tag long-lived integrations with `custom_user_agent` when the connection path supports it; the tag appears per query in the Duckling Overview and in query history.
- For classification, scoring, routing, or yes/no judgments over text or images, use `prompt_jev()`: it returns typed probabilities and labels, bills input tokens only, and batches rows. Use `prompt()` for generated text or open extraction with `struct` or `json_schema`. Both bill per row. Test on a small `LIMIT`. Cache successful results by input revision and prompt or schema version. Process missing, changed or failed rows and exclude stale outputs.

## Workflow

1. Confirm the actual tables, columns, and grain before writing SQL.
2. Load relevant Guide context when MCP is available, without treating it as a substitute for schema inspection.
3. Write the query in SQL first, then wrap it in Python or TypeScript only if needed.
4. Use DuckDB-native patterns when they simplify the query; a simple lookup does not need a CTE or a materialization.
5. Verify result shape and key aggregates. When performance is part of the request or execution shows a problem, check `EXPLAIN` (use `EXPLAIN ANALYZE` only when executing the statement is safe and in scope) and `md_information_schema.query_history` (`wait_time`, `bytes_spilled_to_disk`, `instance_type`) before changing the query or the Duckling size.
6. Recommend a serving table for repeated heavy queries and a view for reusable SQL. Materialize only within an authorized write.

## References

Read only the reference sections needed for the current task.

- Read `references/QUERY_PLAYBOOK.md` for DuckDB query patterns, exploration SQL, performance rules, common analytical shapes, and common mistakes
- Read `references/AI_FUNCTIONS.md` when a query calls `prompt_jev()`, `prompt()`, or `embedding()`
- Read `references/PERFORMANCE.md` when a query is slow, spills, runs out of memory, or a Duckling looks undersized

## Related Skills

Load related skills only for missing capabilities; reuse established context.

- `motherduck-connect` for session setup
- `motherduck-duckdb-sql` for syntax and function reference
- `motherduck-explore` for understanding the source schema before writing queries
- `motherduck-manage-guides` when semantic definitions or reusable query rules need to be read or maintained
