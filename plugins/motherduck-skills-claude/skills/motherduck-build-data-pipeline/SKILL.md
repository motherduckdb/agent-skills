---
name: motherduck-build-data-pipeline
description: Build recurring MotherDuck ingestion and transformation pipelines from APIs, SaaS or databases, coordinating writers, retries and publication.
argument-hint: [pipeline-goal]
license: MIT
---

# Build a Data Pipeline with MotherDuck

## Start Here: Is a MotherDuck Server Active?

Use the active remote MotherDuck MCP server or local MotherDuck server to verify the relevant schema, grain and keys. Reuse scoped context. For business SQL, call `get_query_guide` when exposed and read only relevant Guides. Resolve ambiguous targets before writes. Without live access, plan from supplied schema and state what remains unverified.

## Pipeline Defaults

- One writer per database means the owner's read-write Duckling. Multiple connections share it. Stage parallel extracts as immutable batches, then queue overlapping loads, backfills and retries through one writer job. Deduplicate by stable keys. Replay one batch to verify the result.
- Each transaction writes one database. For separate stage owners, read an upstream share and verify its watermark before writing the next database. Track success per stage. Size up a saturated writer or isolate independent databases under separate owners.
- In managed projects, let Terraform provision platform resources and Blueprints deploy the Flight, package shares and consumers. Keep one owner per grant set. Verify the rendered preview target and the reader-visible batch before promotion.

- prefer batches with explicit raw, staging and analytics boundaries
- bulk ingest paths over row-by-row writes: stage files and load with `read_parquet`/`read_json_auto` or one `INSERT ... SELECT`; never `executemany()` or per-row `INSERT` loops against MotherDuck
- verify the MotherDuck-supported DuckDB client version before recommending upstream-only write, checkpoint, or lakehouse features
- native MotherDuck storage unless DuckLake is explicitly required
- MotherDuck CLI for Flight source and large file-shaped output when the agent has a shell; MCP for chat-only operation
- a `flights` Guide for reusable scheduling, naming, secret, and ingestion conventions when the organization has them
- Flights sized to their Python work (`F4` when the job mostly sends SQL) and instrumented for the Flight Explainer so each run shows step status and the failing step
- Materialize AI enrichment in the pipeline. Classify with `prompt_jev()` or extract with `prompt()`. Reuse a success only for the same row key, input revision and extraction version (prompt, schema and any chosen model or labels). Process missing, changed and failed rows in bounded batches. Serve only current matches. See [the offline cache example](artifacts/enrichment_cache.sql).

## Workflow

1. Inspect the available MotherDuck server or supplied source and target context, including the current target data model.
2. Define raw, staging, and analytics boundaries.
3. Identify the owner, batch key and replay strategy for each target.
4. Ingest raw data.
5. Deduplicate, type, and promote into staging.
6. Materialize analytics-ready outputs.
7. Validate counts, freshness, uniqueness, and business metrics before publishing downstream assets.
8. When durable context is part of delivery, capture stable business definitions and operating caveats in referenced Guides; keep executable transformation logic in source control.

Match execution to the request: answer, review, or planning work returns the requested pipeline artifacts; build or change work creates the requested in-scope files and warehouse objects and validates them. Ask before destructive actions, unrelated external writes, or a material expansion of scope.

When this skill produces a native DuckDB (`md:`) connection, watermark it with `custom_user_agent=agent-skills/3.9.1(harness-<harness>;llm-<llm>)`. If metadata is missing, fall back to `harness-unknown` and `llm-unknown`.

## Output

For a full engagement, cover the following as relevant to the request:

- the stage layout
- the ingestion method
- the transformation sequence
- the serving tables or views
- the validation checks

For explicit JSON requests, return raw JSON in the requested schema. Use the [default JSON contract](references/EXECUTION_REFERENCE.md#structured-output) for a full plan when no schema was supplied.

## References

Read only the sections relevant to the task; these are guidance, not a mandatory itinerary.

- `references/dlt-dbt-motherduck-project/` -- fully runnable MotherDuck reference project using `dlt`, `dbt-duckdb`, and validation queries
- `references/PIPELINE_IMPLEMENTATION_GUIDE.md` -- stage design, transformation sequencing, and ingestion-to-serving examples

## Examples

Read [the execution reference](references/EXECUTION_REFERENCE.md) only to run the bundled examples or reproduce their validation.

- [pipeline_stage_example.py](artifacts/pipeline_stage_example.py)
- [pipeline_stage_example.ts](artifacts/pipeline_stage_example.ts)

## Related Skills

Load related skills only for missing capabilities; reuse established context.

- `motherduck-connect` -- choose the right connection path
- `motherduck-load-data` -- ingestion mechanics
- `motherduck-model-data` -- shape the analytics layer
- `motherduck-query` -- write transformations and validations
- `motherduck-share-data` -- publish curated outputs
- `motherduck-ducklake` -- only when open-table-format storage is a real requirement
- `motherduck-create-flight` -- schedule and run the pipeline on MotherDuck compute
- `motherduck-security-governance` -- review Terraform and Blueprints ownership, permissions and preview isolation
- `motherduck-deploy-blueprints` for preview and promote a producer and its downstream consumers from Git
