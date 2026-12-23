---
name: motherduck-duckdb-sql
description: Check if DuckDB SQL runs on MotherDuck, what it returns or why it fails, including transactions, triggers, VARIANT and client versions. Use before porting or reviewing SQL and load scripts.
argument-hint: [syntax-or-error]
license: MIT
---

# DuckDB SQL Reference for MotherDuck

## Source Of Truth

- Prefer current DuckDB SQL docs for language features and function semantics.
- Use current MotherDuck SQL docs for MotherDuck-only commands such as shares, secrets, snapshots, and Dive operations.
- MotherDuck can lag upstream DuckDB releases for client compatibility; check MotherDuck version-lifecycle docs before promising newly released DuckDB syntax or types are available.
- If the connection path matters, verify behavior against the current Postgres-endpoint docs before promising server-mode support.

## Default Posture

- Write DuckDB SQL, not PostgreSQL SQL, even when the client connects through the Postgres endpoint.
- Prefer fully qualified `"database"."schema"."table"` names; they are required once more than one database or share is attached.
- Prefer DuckDB-native constructs when they simplify the query: `GROUP BY ALL`, `QUALIFY`, `UNION BY NAME`, `arg_max`, `EXCLUDE`, and `REPLACE`. `QUALIFY` does not combine with `GROUP BY ALL`; list the grouping keys.
- Write `AS` before every column alias. Bare keyword aliases such as `days`, `month`, `any`, `both` and `at` are syntax errors. Read [Common Rejected Syntax](references/SYNTAX_REFERENCE.md#common-rejected-syntax) before retrying a parser or binder error.
- DuckDB 2.0 converts fewer types implicitly than 1.x, but MotherDuck keeps some 1.x defaults for errors in transactions, division by zero, regex operators and lambdas. Read [DuckDB 2.0 Behavior](references/SYNTAX_REFERENCE.md#duckdb-20-behavior) before predicting a result, porting 1.x SQL, or writing upserts, transactions or `ALTER TABLE`. When a client is available, run the statement on a MotherDuck connection, because plain DuckDB can answer differently.
- When porting SQL from another engine, translate functions, date arithmetic, identifier quoting, and type casts explicitly instead of assuming compatibility.
- Native MotherDuck supports `CREATE TRIGGER` and shredded `VARIANT`. Check every writer for a supported DuckDB 2.0.1+ client before adding triggers. Parse JSON text as `::JSON::VARIANT` and use `EXPLAIN` to verify field projections. DuckLake reads the full column. Nested schemas and Quack remain unsupported.
- A 2.0 database can still reject `NEAREST BY` in views or macros during catalog serialization. Run it inline or materialize the result. Keep data-modifying CTEs at the top level. See the version-sensitive section in `references/SYNTAX_REFERENCE.md`.
- For trigger side effects, queue work in the same database for a scheduled Flight. A direct `MD_RUN_FLIGHT` call can start before commit and survives rollback. DuckLake 1.1 catalogs migrate automatically and do not support triggers.
- Before a copy or rename, inspect `SELECT database_name, schema_name, table_name, trigger_name, sql FROM duckdb_triggers()`. Plain `COPY FROM DATABASE` and local file imports omit triggers. A native zero-copy clone keeps them, including old database names in trigger bodies. Recreate affected triggers against the intended target and test a write before cutover.
- Check whether the statement depends on local files, extension install/load, temporary-table behavior, or other client-only features before claiming it will work in MotherDuck.
- Treat snapshot, restore, clone, overwrite and `UNDROP DATABASE` statements as operational SQL with plan-specific retention behavior, not ordinary analytical syntax. Read [Operational SQL](references/SYNTAX_REFERENCE.md#operational-sql) before replacing or restoring a database.
- One transaction can read across attached databases but write only one database. Keep dependent writes on one connection. Use a checked handoff between databases instead of promising atomic cross-database publication.
- Treat `INCLUDE_PATTERN` as whole-table/view filtering on a Share. Row filters, hidden columns, and masking use share secure views (`WITH SECURE VIEW ... REPLACES <table> AS (SELECT ...)`, `ALTER SHARE ... ADD|DROP SECURE VIEW`), which are unrelated to DuckDB's `CREATE SECURE VIEW` optimizer barrier.
- Distinguish physical import (`CREATE DATABASE ... FROM '<file-url>'`, including a DuckDB file in cloud storage such as `'s3://bucket/app.db'`) from zero-copy clone sources. Neither an alias nor a URL lets a filtered share or a share with secure views seed a clone. Plain `COPY FROM DATABASE` copies visible data physically. Adding `OVERWRITE` requests a clone.
- Use role/grant SQL for governed access and audit it with `SHOW ...` statements; do not preserve `ACCESS ORGANIZATION` as the preferred RBAC pattern.
- Treat MotherDuck SQL as an additional surface on top of DuckDB SQL, not a replacement for it.
- MotherDuck adds SQL AI functions: `prompt()` for generated or structured text, `embedding()` for vectors, and `prompt_jev()` for typed classification, scoring, yes/no probabilities, and image bounding boxes. See `motherduck-query` for usage and cost rules.

## Workflow

1. Confirm the connection path and whether the question is about syntax, feature support, or a specific error.
2. Write or repair the statement in DuckDB SQL first.
3. Verify any MotherDuck-only command or server-mode limitation against the current docs.
4. If the user needs exact syntax or function details, open `references/SYNTAX_REFERENCE.md`.
5. For SQL-only or JSON-only output, return the requested statement or value directly. Markdown fences and explanatory text break machine consumers.

## References

Read only the reference sections needed for the current task.

- Read `references/SYNTAX_REFERENCE.md` for version limits, trigger and copy semantics, `VARIANT` field projections, data types, functions and SQL patterns.
- Run `uv run --with duckdb==2.0.1 python artifacts/trigger_queue_example.py` from this skill to test a batch insert and rollback. It runs locally by default. With `MOTHERDUCK_ARTIFACT_USE_MOTHERDUCK=1` and a managed `MOTHERDUCK_TOKEN` it creates and drops a temporary native database. It never launches a Flight.

## Related Skills

Load related skills only for missing capabilities; reuse established context.

- `motherduck-query` for writing and validating analytical SQL against live MotherDuck data
- `motherduck-connect` when syntax support depends on PG endpoint versus native DuckDB behavior
- `motherduck-explore` when the problem is really missing schema context rather than missing syntax knowledge
