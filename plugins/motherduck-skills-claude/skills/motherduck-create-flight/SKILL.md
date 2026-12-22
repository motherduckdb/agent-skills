---
name: motherduck-create-flight
description: Create, run, schedule, or debug MotherDuck Flights, Python jobs executed on MotherDuck compute.
argument-hint: [flight-goal]
license: MIT
---

# Create and Manage MotherDuck Flights

## Source Of Truth

- Call `get_flight_guide` first for hosted MCP Flight work, including operations and write-back. Read it before `create_flight`, `update_flight` or `edit_flight_source`. Follow its runtime, review and sizing rules.
- `get_flight_guide` also surfaces conventions from the reserved `flights` Guide topic. Apply those conventions when they fit the requested workload.
- Prefer current MotherDuck Flights docs over memory. Verify lifecycle status, runtime limits, and tool semantics instead of preserving them as durable prompt claims.
- Without MCP, the same operations exist as SQL functions (`MD_CREATE_FLIGHT`, `MD_RUN_FLIGHT`, `MD_LIST_FLIGHTS()`, ...) that execute server-side on a MotherDuck connection. Parameter names differ slightly between the two surfaces; see the naming table in `references/FLIGHTS_GUIDE.md`.

## Default Posture

- One Flight = one single-file Python script with `def main(): ...` and `if __name__ == "__main__": main()`. No CLI args — every knob comes from env vars via `config` (non-secret) or `TYPE flights` secrets (sensitive).
- Connect with `duckdb.connect("md:")`; the runtime injects `MOTHERDUCK_TOKEN` automatically. Never hardcode a token in source, config, or requirements.
- Always pin dependencies in `requirements_txt`, including in code-only examples. Pin `duckdb` to the version `get_flight_guide` names (`duckdb==2.0.1` as of December 2026), or read it from `https://api.motherduck.com/latest_supported_duckdb_version.txt` when the guide isn't available. An unpinned or unsupported `duckdb` can fail at connect.
- Each secret param is injected under a stable namespaced `<secret_name>_<PARAM>` key and, when safe, a bare `<PARAM>` convenience alias. Prefer namespaced keys in deployed Flight code; bare aliases can collide, be overridden by config, and are withheld for reserved runtime keys.
- Bulk-load, never row-by-row: stage to `/tmp/` and `read_csv_auto`/`read_json_auto`/`read_parquet`, or one CTAS / `INSERT ... SELECT`. No `executemany()` against MotherDuck.
- Make each run replayable. Use a keyed merge, complete rebuild or transactional partition replacement. Serialize overlapping runs on the target, including backfills. A larger Flight runner cannot add a second writer Duckling. Only bootstrap a new database when intended.
- Validate any config-supplied identifier against an owner-defined allowlist before use. A syntactically valid target may still be unauthorized. Check the shape of allowed names (database, schema, table names) against `[A-Za-z_][A-Za-z0-9_]*` before interpolating them into DDL. Bind all data values as `?` parameters.
- For change-driven jobs, prefer a same-database queue written by a native statement trigger and drained by a scheduled Flight. Check all writers use supported DuckDB 2.0.1+ clients. Direct `MD_RUN_FLIGHT` can start before commit and survives rollback. See `references/FLIGHTS_GUIDE.md` for retries and permissions.
- Deploy a new Flight **without** a schedule. Validate an authorized on-demand run, logs and outputs before enabling a requested `schedule_cron` (5-field cron, UTC).
- Set and validate `max_runtime_sec` when the workload needs an explicit cap; read the current plan limit from `get_flight_guide` instead of hardcoding it.
- For production, use a service-account token via `access_token_name` and keep its database permissions as narrow as the workload allows.
- Treat a Flight as orchestration and light processing, not a place to crunch large tables in Python memory. Push heavy compute into SQL and verify runtime capacity with `get_flight_guide` before sizing disk- or memory-intensive work.
- Leave `instance_type` out: each plan has its own default size, the default always works, and a size the plan doesn't allow is rejected. Choose `F4` only for light jobs that mostly call APIs or send SQL (SQL over `md:` runs on a Duckling, not the Flight), and raise the size only when runs still fail from memory after reducing peak memory. The end of `get_flight_guide` names this organization's default and allowed sizes.
- When a Flight touches only one or a few databases, connect with `duckdb.connect("md:<db>?attach_mode=single")` and attach the others explicitly; attaching the whole workspace slows every run's startup.
- For classification, extraction, or embeddings inside a Flight, call `prompt_jev()`, `prompt()`, or `embedding()` in SQL over the existing connection instead of adding an LLM SDK.
- Only the owner can grant `RUN` (MCP `grant_access` or `GRANT RUN ON FLIGHT '<flight_id>' TO ROLE <role>`). Admins can inspect and revoke grants on other owners' Flights, review run history and cancel active runs. Confirm the audience separately from Dive sharing. Prefer a role over `ORGANIZATION`, which includes service accounts. Every run uses the owner's token and secrets. Validate caller overrides even for existing config keys.
- Include both parts of the Flight Explainer in new Flight examples and deployments by default: a separate Mermaid `chart.mmd` file for CLI projects or `metadata.chart` for MCP (never in Python source) plus a `mark()` helper that prints `@flight-run <step> <status>` lines (see the templates). It costs a few lines and cannot be added to a run after it starts, so skip it only when the user asks. Call `get_flight_viz_guide` for instrumentation or progress review, including fan-out, branches and child Flights, and use `view_flight_run` to show a run as a step diagram instead of pasting raw logs.
- Ask the user to create Flight secrets in the MotherDuck UI (Settings, Secrets) so values never pass through chat; check existence with `SELECT name FROM duckdb_secrets() WHERE type = 'flights'`.

## Workflow

For Blueprints or Terraform managed Flights, change the owning definition. Review the rendered target, identity, run effects, grants and schedule before deploying. A package preview can run real code with the deployment account's secrets.

1. Classify the job: ingestion, transformation/refresh, export or alerting, or admin automation. If the job is interactive analysis or a one-off query, use `motherduck-query` instead — no Flight needed.
2. Call `get_flight_guide` (MCP) and confirm which database the flight writes to with `motherduck-explore`.
3. Reuse a matching template in `references/FLIGHT_EXAMPLES.md` when it fits; otherwise write a focused script that preserves the runtime, secrets, and idempotency contracts.
4. Define every key a caller or Dive will override in `config` at creation, with `''` as the default when there is none. A run can override only keys the Flight already defines. For direct deployment, create any required `TYPE flights` secret first, then `create_flight` with `name`, `source_code`, pinned `requirements_txt`, `metadata.chart`, and only the `config` and secret names the Flight needs; no `schedule_cron` or `instance_type` yet.
5. Keep the Flight ID and `run_number` from `run_flight`. Poll that run with `get_flight_run` or `MD_GET_FLIGHT_RUN`. A caller with only `RUN` can check their own runs by number but cannot list history, read logs or source, edit or cancel. If submission times out without a number, have the owner or an Admin reconcile history with the batch and downstream effects before considering a retry.
6. As the owner, inspect `get_flight_logs` and verify the actual output before scheduling. For authorized changes, use `edit_flight_source` for a patch or `update_flight` for full field replacement. Each content change creates a version.
7. If scheduling was requested, set it only after a successful run with `update_flight(schedule_cron = ...)` and state that cron is UTC. Clear it with `schedule_cron = ""` only when requested; preserve an existing schedule during unrelated edits.
8. After the first successful durable table refresh, follow the live guide’s `data-sources` conventions. When Guide maintenance is in scope, preserve any existing Guide’s owner and grants, default new ones to private, and report the change. Otherwise provide the proposed metadata.
9. If other users or a Dive must trigger the Flight, recommend `run` grants, apply them only after the user confirms, and verify with `SELECT * FROM md_list_flight_grantees('<flight_id>'::UUID)`.

For advice, drafts or reviews, do not create, deploy, run or schedule a Flight unless requested. Isolate unapproved effects such as publishing data. To preview a notification, render a sample through a local fake sender. Show the observed output or label it illustrative if you could not run the preview. Never test against a real destination without authorization.

For a machine-readable request, return only the requested payload. Keep Flight scaffolding, Markdown fences and explanatory text out of raw JSON.

## References

Read only the reference sections needed for the current task.

- Read `references/FLIGHTS_GUIDE.md` for the full concept and operations reference: anatomy, runtime environment and sizes, config vs secrets, scheduling, versioning, run lifecycle, run grants, Flight Explainer instrumentation, the complete MCP tool reference, MCP-vs-SQL naming, loading strategies by data volume, and troubleshooting.
- Read `references/FLIGHT_EXAMPLES.md` for three complete, best-practice flight templates (dlt ingestion, Postgres ingestion, scheduled S3 partition refresh) with their `requirements.txt`, secret setup, and deploy calls.

## Related Skills

Load related skills only for missing capabilities; reuse established context.

- `motherduck-duckdb-sql` for a tested trigger queue example and writer compatibility
- `motherduck-load-data` for choosing the ingestion SQL the flight will run (CTAS, `INSERT ... SELECT`, cloud-storage secrets)
- `motherduck-query` for validating the DuckDB SQL inside the flight before deploying it
- `motherduck-explore` for confirming target databases, schemas, and tables exist
- `motherduck-build-data-pipeline` when the work is a full raw/staging/analytics pipeline design and the flight is just its scheduler
- `motherduck-create-dive` when a Dive button or form should start the Flight (write-back)
- `motherduck-cli` when the agent has a shell and should keep Flight source in local files
- `motherduck-manage-guides` for reusable personal or organization Flight conventions
