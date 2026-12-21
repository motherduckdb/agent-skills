---
name: motherduck-migrate-to-motherduck
description: Plan or implement migrations to MotherDuck with SQL translation, source-to-target validation, cutover, and rollback.
argument-hint: [source-system-or-migration-goal]
license: MIT
---

# Migrate to MotherDuck

## Start Here: Is a MotherDuck Server Active?

Use the active remote MotherDuck MCP server or local MotherDuck server to verify the relevant schema, grain and keys. Reuse scoped context. For business SQL, call `get_query_guide` when exposed and read only relevant Guides. Resolve ambiguous targets before writes. Without live access, plan from supplied schema and state what remains unverified.

## Migration Defaults

- native MotherDuck storage first
- `pg_duckdb` when extending an existing PostgreSQL estate is the least disruptive path
- before importing a local DuckDB file, capture source definitions with `SELECT database_name, schema_name, table_name, trigger_name, sql FROM duckdb_triggers()`. Import omits triggers. Recreate the intended ones after loading, verify writer compatibility and test a controlled change before cutover
- port SQL dialect and data types deliberately before performance tuning
- phased cutover over big-bang replacement
- remote DuckDB database-file import (`CREATE DATABASE ... FROM 's3://...'`) when the source is already packaged in cloud storage
- target environment (databases, roles, shares, service accounts) defined in Terraform when it must be recreated across dev, staging, and production
- secure views on Shares when the legacy warehouse enforced row access policies, column masking, or secure views; map each policy and test it as the affected consumer
- capture validated business definitions, join rules, and cutover caveats in Guides after the target model stabilizes

## Workflow

1. Inspect the available MotherDuck server or supplied source and target context.
2. Classify the source system and the target serving pattern.
3. Inspect the target-side MotherDuck layout if available.
4. Pick the connection and ingestion path.
5. Inventory incompatible SQL, functions, data types, and operational assumptions.
6. Rebuild the analytical model in DuckDB SQL.
7. Reconcile at a common watermark. Coordinate backfill and incremental writes through one target owner. Pause overlapping jobs, catch up deltas and check the last committed batch on the writer and then through the actual reader. Replica lag can mimic missing rows.
8. When Guide maintenance is in scope, create or update the relevant MotherDuck Guides so post-cutover agents use the validated target definitions.
9. Cut over one workload at a time. Preserve the source checkpoint and route back on failed reconciliation or access tests. Do not let old and new loaders race on the same target.

Match execution to the request: answer, review, or planning work returns the requested migration artifacts; build or change work executes only the requested in-scope migration slice and validates it. Require confirmation for cutover, destructive source changes, or external writes not already authorized.

When this skill produces a native DuckDB (`md:`) connection, watermark it with `custom_user_agent=agent-skills/3.8.0(harness-<harness>;llm-<llm>)`. If metadata is missing, fall back to `harness-unknown` and `llm-unknown`.

## Output

For a full engagement, cover the following as relevant to the request:

- the target pattern
- the migration sequence
- the validation plan
- the rollback path
- the first cutover slice

For explicit JSON requests, return raw JSON in the requested schema. Use the [default JSON contract](references/EXECUTION_REFERENCE.md#structured-output) for a full plan when no schema was supplied.

## References

Read only the sections relevant to the task; these are guidance, not a mandatory itinerary.

- `references/MIGRATION_PLAYBOOK.md` -- target-pattern selection, migration decision matrix, DuckLake posture, and source-specific questions (Snowflake, Redshift, Postgres, dbt, lakehouse)
- `references/MIGRATION_VALIDATION.md` -- copy-adaptable validation SQL (row counts, metrics with `pct_variance`, new/deleted/changed records) and a Python orchestrator

## Examples

Read [the execution reference](references/EXECUTION_REFERENCE.md) only to run the bundled examples or reproduce their validation.

- [migration_validation_example.py](artifacts/migration_validation_example.py)
- [migration_validation_example.ts](artifacts/migration_validation_example.ts)

## Related Skills

Load related skills only for missing capabilities; reuse established context.

- `motherduck-connect` -- choose the connection path for the target system
- `motherduck-explore` -- inspect the target-side MotherDuck workspace
- `motherduck-load-data` -- bulk movement and raw landing patterns
- `motherduck-model-data` -- shape the target analytical model
- `motherduck-query` -- port and validate critical SQL
- `motherduck-ducklake` -- only when open-table-format requirements are explicit
- `motherduck-security-governance` -- map source access policies to roles, grants, and secure views
- `motherduck-manage-guides` -- preserve validated target semantics and migration caveats
