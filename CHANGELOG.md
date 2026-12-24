# Changelog

Customer-facing release notes for MotherDuck Skills. Each section becomes the GitHub release notes for its tag, and editing a published section updates that release when the change merges to `main`.

## 3.9.3

### Highlights

- **`prompt_jev()` is on by default in every region, including the EU.** The query and governance skills stated that it was off by default in EU regions. It sends input to TypeSafe servers in the US, so an Admin must turn it off to keep text in region. The [governance guidance](https://github.com/motherduckdb/agent-skills/blob/v3.9.3/skills/motherduck-security-governance/references/SECURITY_GOVERNANCE_PLAYBOOK.md) now states this. [#89](https://github.com/motherduckdb/agent-skills/pull/89)
- **DuckLake data inlining is on by default.** Inserts of up to 10 rows go into the metadata catalog. With a customer-owned bucket, those rows stay in the MotherDuck-managed catalog until they are flushed. The [DuckLake guidance](https://github.com/motherduckdb/agent-skills/blob/v3.9.3/skills/motherduck-ducklake/references/DUCKLAKE_PLAYBOOK.md) explains how to turn inlining off and how to flush. [#90](https://github.com/motherduckdb/agent-skills/pull/90)
- **Published Dives keep `REQUIRED_DATABASES`.** The Dive guidance allowed deploy scripts to remove the declaration. A Dive without it can work for its author and fail with "Catalog does not exist" for other viewers. [#91](https://github.com/motherduckdb/agent-skills/pull/91)

### Bug Fixes

- The `ST_Transform` example returned wrong coordinates because `EPSG:4326` input is read latitude first. It now passes `always_xy := true`. The [spatial reference](https://github.com/motherduckdb/agent-skills/blob/v3.9.3/skills/motherduck-duckdb-sql/references/SYNTAX_REFERENCE.md) also states that `ST_Distance_Sphere` takes latitude first. [#90](https://github.com/motherduckdb/agent-skills/pull/90)
- These examples failed and now use the correct form: [#90](https://github.com/motherduckdb/agent-skills/pull/90)
  - `CREATE SNAPSHOT OF <database>`
  - `CALL ducklake_flush_inlined_data(...)` with named schema and table arguments
  - `embedding()` with the model passed by position
  - `motherduck flight pull` with a Flight ID or app URL
- `CREATE SNAPSHOT` does not interrupt running queries. The guidance now explains which writes it waits for and why to run it after a load finishes. [#90](https://github.com/motherduckdb/agent-skills/pull/90)
- Recipients who attached a share can keep querying it for about a minute after it is dropped. The guidance stated that they lose access immediately. [#89](https://github.com/motherduckdb/agent-skills/pull/89)
- The [Flight guidance](https://github.com/motherduckdb/agent-skills/blob/v3.9.3/skills/motherduck-create-flight/references/FLIGHTS_GUIDE.md) now states that `MD_GET_FLIGHT_LOGS` returns the last 100 lines without `"LIMIT"`, and that `max_runtime_sec` 0 is rejected on Lite and free trials. [#90](https://github.com/motherduckdb/agent-skills/pull/90)
- Corrected limits and roles: hosted MCP queries return at most 2,000 rows, a share can have 1,000 secure views, and the Builder role can manage service accounts through the REST API. [#90](https://github.com/motherduckdb/agent-skills/pull/90)

### Compatibility

- Skill names are unchanged. If you have data residency requirements, check whether `prompt_jev()` is on in the AI Features settings. [#89](https://github.com/motherduckdb/agent-skills/pull/89)
- If DuckLake rows must be stored in your own bucket, set `DATA_INLINING_ROW_LIMIT` to 0 and flush the rows that are already inlined. [#90](https://github.com/motherduckdb/agent-skills/pull/90)
- If a deploy script removes `REQUIRED_DATABASES` from a Dive, keep the declaration and publish the Dive again. [#91](https://github.com/motherduckdb/agent-skills/pull/91)
- Recalculate coordinates that were created with the earlier `ST_Transform` example. [#90](https://github.com/motherduckdb/agent-skills/pull/90)
- Flight statuses have no `RUN_STATUS_` prefix on DuckDB 1.5.5 and later clients. Update filters that expect the prefix. [#90](https://github.com/motherduckdb/agent-skills/pull/90)

## 3.9.2

### Highlights

- **Primary, unique, check and foreign keys are enforced.** The modeling guidance described these constraints as informational or unsupported. Native MotherDuck tables enforce all of them, and one violating row fails the whole write. The [constraints guidance](https://github.com/motherduckdb/agent-skills/blob/v3.9.2/skills/motherduck-model-data/references/MODELING_PLAYBOOK.md#constraints) now covers when a key is worth its memory cost, how to delete parent and child rows, and what DuckLake rejects. [#87](https://github.com/motherduckdb/agent-skills/pull/87)
- **Agents can check how SQL behaves on DuckDB 2.0 and MotherDuck.** The new [DuckDB 2.0 behavior section](https://github.com/motherduckdb/agent-skills/blob/v3.9.2/skills/motherduck-duckdb-sql/references/SYNTAX_REFERENCE.md#duckdb-20-behavior) covers type conversion, name resolution, transactions, upserts and schema changes. It lists the settings where MotherDuck keeps the DuckDB 1.x default, because a test on DuckDB without MotherDuck can give a different result. [#87](https://github.com/motherduckdb/agent-skills/pull/87)

### Features

- The `motherduck-duckdb-sql` description now covers questions about whether a statement runs, what it returns and why it fails. Agents could answer these questions without opening the skill. [#87](https://github.com/motherduckdb/agent-skills/pull/87)

### Bug Fixes

- The loading guidance now tells agents to stop a multi-statement load at the first error and send `ROLLBACK`. After a misspelled or missing table, a DuckDB client leaves the transaction open, so a later `COMMIT` publishes a partial load. [#87](https://github.com/motherduckdb/agent-skills/pull/87)
- The connection guide stated that `CREATE INDEX` fails on MotherDuck. It works on native tables, and the guide now explains when an index helps. [#87](https://github.com/motherduckdb/agent-skills/pull/87)
- The [SQL reference](https://github.com/motherduckdb/agent-skills/blob/v3.9.2/skills/motherduck-duckdb-sql/references/SYNTAX_REFERENCE.md) replaces examples that failed or returned a different result than stated: `IIF`, `json_serialize`, `read_excel`, `date_sub` with an interval, two H3 function names, a `SIMILAR TO` pattern and a `regexp_split_to_array` pattern. Lambda examples use `lambda x:`, which works with and without MotherDuck. [#87](https://github.com/motherduckdb/agent-skills/pull/87)

### Compatibility

- Skill names are unchanged. If you declared keys because the earlier guidance called them informational, expect writes with duplicate or orphan rows to fail. Remove those rows before loading, or leave out the key and test for them in the pipeline. [#87](https://github.com/motherduckdb/agent-skills/pull/87)
- Load scripts that continue after an error can have committed part of a load. Check the affected tables, then change the script to roll back at the first error. [#87](https://github.com/motherduckdb/agent-skills/pull/87)

### Maintenance

- The [paired evaluations](https://github.com/motherduckdb/agent-skills/blob/v3.9.2/docs/paired-evals.md) include an expert set of 51 synthetic cases and an offline test that rejects common wrong answers. [#87](https://github.com/motherduckdb/agent-skills/pull/87)

## 3.9.1

### Highlights

- **Database replacement and recovery rules are explicit.** The [SQL reference](https://github.com/motherduckdb/agent-skills/blob/v3.9.1/skills/motherduck-duckdb-sql/references/SYNTAX_REFERENCE.md#operational-sql) now states how clones, overwrites, snapshots and restores affect shares, retention and open writes. It warns against `DROP DATABASE ... CASCADE` as a response to a failed replacement, because that command deletes the shares. [#85](https://github.com/motherduckdb/agent-skills/pull/85)
- **The Explorer role is no longer easy to mistake for read-only access.** The [governance guidance](https://github.com/motherduckdb/agent-skills/blob/v3.9.1/skills/motherduck-security-governance/references/SECURITY_GOVERNANCE_PLAYBOOK.md#roles-and-grants) lists what the role can create and change by default. [#85](https://github.com/motherduckdb/agent-skills/pull/85)

### Bug Fixes

- The [Flight version guidance](https://github.com/motherduckdb/agent-skills/blob/v3.9.1/skills/motherduck-create-flight/references/FLIGHTS_GUIDE.md#versioning-and-update-semantics) omitted two fields that create a version, `instance_type` and `metadata.chart`. It now covers both, and states that a configuration key left out of an update is removed. [#85](https://github.com/motherduckdb/agent-skills/pull/85)
- The governance guidance now explains that an Admin does not automatically receive a Share granted to a custom role. It also separates deprovisioning a user through SCIM from deleting the user. [#85](https://github.com/motherduckdb/agent-skills/pull/85)

### Compatibility

- Skill names are unchanged. Scripts that send the current `instance_type` with every Flight update create a new version and redeploy each time. Compare the sizes first and send the field only when it changes. [#85](https://github.com/motherduckdb/agent-skills/pull/85)
- Access reviews that treated Explorer as a view-only role should be checked against the [capability table](https://motherduck.com/docs/concepts/security-and-access/roles-and-access-control/#what-each-role-can-do). [#85](https://github.com/motherduckdb/agent-skills/pull/85)

### Maintenance

- The [paired evaluations](https://github.com/motherduckdb/agent-skills/blob/v3.9.1/docs/paired-evals.md#try-the-harder-set) include twelve harder synthetic cases and an offline test that rejects common wrong answers. [#85](https://github.com/motherduckdb/agent-skills/pull/85)

## 3.9.0

### Highlights

- **MotherDuck skills load more reliably for SQL and data loads.** Agents running Claude Opus 5.6 or Claude Sonnet 5.6 could answer simple SQL and load requests without opening a skill. The `motherduck-query` and `motherduck-load-data` descriptions now cover simple queries, slow queries and incremental refreshes. [#83](https://github.com/motherduckdb/agent-skills/pull/83)
- **Incremental loads retain changed and late rows.** The previous pipeline example filtered on the latest order date, which omitted refunds, status changes and late orders. The [replacement example](https://github.com/motherduckdb/agent-skills/blob/v3.9.0/skills/motherduck-build-data-pipeline/references/PIPELINE_IMPLEMENTATION_GUIDE.md#incremental-load-patterns) merges on the key by last update time. [#83](https://github.com/motherduckdb/agent-skills/pull/83)

### Features

- A [table of rejected DuckDB syntax](https://github.com/motherduckdb/agent-skills/blob/v3.9.0/skills/motherduck-duckdb-sql/references/SYNTAX_REFERENCE.md#common-rejected-syntax) lists a working replacement for each common error, including `QUALIFY` combined with `GROUP BY ALL`. [#83](https://github.com/motherduckdb/agent-skills/pull/83)
- The query guidance explains how to [replace nested-loop joins](https://github.com/motherduckdb/agent-skills/blob/v3.9.0/skills/motherduck-query/references/PERFORMANCE.md#rewrite-nested-loop-joins) before a larger Duckling is considered. It also covers full-text, semantic and hybrid search. [#83](https://github.com/motherduckdb/agent-skills/pull/83)
- The loading guidance covers [changing source rows](https://github.com/motherduckdb/agent-skills/blob/v3.9.0/skills/motherduck-load-data/references/INGESTION_PATTERNS.md#changing-source-rows), file sizes, Kafka, Excel and XML. [#83](https://github.com/motherduckdb/agent-skills/pull/83)
- The cost guidance identifies idle uptime caused by health checks and frequent polling. It states that MotherDuck has no spend cap or built-in spend alert. [#83](https://github.com/motherduckdb/agent-skills/pull/83)
- The guidance for Flights, Blueprints, shares, service accounts and the Postgres endpoint now covers additional setup errors: [#83](https://github.com/motherduckdb/agent-skills/pull/83)
  - configuration keys that a Flight run cannot override
  - source firewalls that block Flight connections
  - previews that read a share from another environment
  - shared views that require the consumer's cloud storage credentials
  - tenant identifiers that are not valid service account names
  - synchronization tools that require temporary tables

### Bug Fixes

- The `dlt` API example appended rows by default, so each rerun created duplicates. It now merges on a primary key. [#83](https://github.com/motherduckdb/agent-skills/pull/83)

### Compatibility

- Skill names are unchanged. Pipelines based on the earlier incremental example can have missing updates. Compare the target with the source by key and last update time, then reload the affected period with the new example. [#83](https://github.com/motherduckdb/agent-skills/pull/83)
- Tables loaded with the earlier `dlt` example can contain duplicate rows if the load ran more than once. Check for repeated keys and deduplicate before changing to a merge. [#83](https://github.com/motherduckdb/agent-skills/pull/83)

### Maintenance

- The [paired evaluations](https://github.com/motherduckdb/agent-skills/blob/v3.9.0/docs/paired-evals.md) include Claude Opus 5.6 profiles, and the Claude Sonnet profiles use version 5.6. [#83](https://github.com/motherduckdb/agent-skills/pull/83)

## 3.8.1

### Highlights

- **Check a Flight without starting it twice.** With only `RUN` access, use the Flight ID and run number to check a run you started. If the submission timed out before returning a number, ask the owner or an Admin to check history and downstream effects before retrying. [#81](https://github.com/motherduckdb/agent-skills/pull/81)
- **Keep your JSON schema.** The seven use-case skills now give your requested fields priority. The five-field default still applies when you request a full plan as JSON without specifying a schema. [#81](https://github.com/motherduckdb/agent-skills/pull/81)

### Features

- Try the [offline enrichment example](https://github.com/motherduckdb/agent-skills/blob/v3.8.1/skills/motherduck-build-data-pipeline/artifacts/enrichment_cache.sql) to identify rows that need a new model call after an input, prompt or schema change. It also handles failed attempts and duplicate successes. [#81](https://github.com/motherduckdb/agent-skills/pull/81)

### Bug Fixes

- Inspect the target of a trigger after cloning a database or attaching it under another name. A qualified reference can still point to the old name. The [queue example](https://github.com/motherduckdb/agent-skills/blob/v3.8.1/skills/motherduck-duckdb-sql/artifacts/trigger_queue_example.py) checks its destination before writing. [#81](https://github.com/motherduckdb/agent-skills/pull/81)
- Use fractions for current and prior KPI percentages. Set `good: 'down'` when a decrease is favorable so the card keeps the correct sign and color. [#81](https://github.com/motherduckdb/agent-skills/pull/81)
- Keep embedded Dive preferences separate from data access. Reauthorize a tenant switch on the backend and issue a new session with the correct scope. [#81](https://github.com/motherduckdb/agent-skills/pull/81)

### Maintenance

- Check ownership and verify the client can refresh its data independently before retiring an agency account. Deleting a service account immediately revokes its tokens and permanently deletes its data. [#81](https://github.com/motherduckdb/agent-skills/pull/81)

### Tooling and Release

- Regression checks now cover run-only Flight access, renamed trigger destinations and stale enrichment results. [#81](https://github.com/motherduckdb/agent-skills/pull/81)

### Compatibility

- All 24 skill names and dependencies are unchanged. Follow the [upgrade instructions for your agent](https://github.com/motherduckdb/agent-skills/blob/v3.8.1/docs/install-matrix.md#updates). [#81](https://github.com/motherduckdb/agent-skills/pull/81)

### Verification

- [Skill and plugin checks](https://github.com/motherduckdb/agent-skills/actions/runs/50764350425) and [code snippet checks](https://github.com/motherduckdb/agent-skills/actions/runs/50764350423) passed on [#81](https://github.com/motherduckdb/agent-skills/pull/81).

## 3.8.0

### Highlights

- **Check access before removing the last SCIM role.** When your identity provider manages roles, MotherDuck blocks an owner's access and retains their data. It deletes users who own no resources. The skills now prompt agents to check ownership first, including the default database. [#79](https://github.com/motherduckdb/agent-skills/pull/79)
- **Catch missing and duplicated rows even when totals look right.** Run the new [join coverage example](https://github.com/motherduckdb/agent-skills/blob/v3.8.0/skills/motherduck-explore/artifacts/join_coverage.sql) to distinguish missing keys, gaps and overlapping price windows by reporting group. [#79](https://github.com/motherduckdb/agent-skills/pull/79)

### Features

- Compare answers with and without MotherDuck skills or test an edit against a second checkout. The [paired evals](https://github.com/motherduckdb/agent-skills/blob/v3.8.0/docs/paired-evals.md) show which tasks improved, which regressed and where critical errors occurred. [#79](https://github.com/motherduckdb/agent-skills/pull/79)

### Bug Fixes

- Copy the visible data from a filtered share with plain `COPY FROM DATABASE`. The updated guidance explains why a zero-copy clone fails even when you use a share URL, and when a filtered DuckLake share hides history. [#79](https://github.com/motherduckdb/agent-skills/pull/79)
- Check trigger definitions before and after a local DuckDB file import. The rows can arrive without their triggers. Recreate the intended triggers and test a write before cutover. [#79](https://github.com/motherduckdb/agent-skills/pull/79)
- Open an isolated job with `md:<db>?attach_mode=single`. Opening `md:<db>` directly still loads the saved workspace, where attachment changes can affect other sessions. [#79](https://github.com/motherduckdb/agent-skills/pull/79)

### Maintenance

- Agents now check inherited Guide access, distinguish Dive access from permission to read the data or run a Flight, and verify that a client can refresh its data before retiring agency credentials. [#79](https://github.com/motherduckdb/agent-skills/pull/79)

### Tooling and Release

- Seven [public examples](https://github.com/motherduckdb/agent-skills/tree/v3.8.0/evals/paired/examples) cover SQL, structured answers, simulated actions, advice and unrelated questions. CI checks the examples and graders offline. Live model comparisons are opt-in. [#79](https://github.com/motherduckdb/agent-skills/pull/79)

### Compatibility

- All 24 skill names and layers are unchanged. The eval harness runs from a repository checkout and adds no dependencies to installed skills. See the [upgrade notes for your agent](https://github.com/motherduckdb/agent-skills/blob/v3.8.0/docs/install-matrix.md#updates). [#79](https://github.com/motherduckdb/agent-skills/pull/79)

### Verification

- The [catalog and plugin checks](https://github.com/motherduckdb/agent-skills/actions/runs/50308813275) passed, including the offline eval tests, runnable examples and Gemini extension build. [#79](https://github.com/motherduckdb/agent-skills/pull/79)

## 3.7.0

### Highlights

- **Check what leaves your region.** Agent Chat web search defaults on for paid plans and free trials in the US and Asia Pacific, including existing organizations without an override. It defaults off in EU regions and Azure UK South. Explicit admin choices persist. Context.dev processes searches and page fetches in the US. Review [AI Features](https://app.motherduck.com/settings/ai-features) separately from model inference.
- **Process committed changes with Flights.** The [trigger queue example](https://github.com/motherduckdb/agent-skills/blob/v3.7.0/skills/motherduck-duckdb-sql/artifacts/trigger_queue_example.py) shows how a batch insert queues work and a rollback removes it. A Flight launched directly by a trigger can start before commit and continue after rollback.

### Added

- [MCP setup](https://github.com/motherduckdb/agent-skills/blob/v3.7.0/skills/motherduck-connect/references/MCP_SETUP.md) distinguishes Microsoft 365 Copilot Chat from Copilot Studio, covers Gemini web and Enterprise, and explains how to verify existing Claude and ChatGPT connections in coding agents.
- Estimate Flight runner hours by Flight and size where per-run usage is available. Check access and coverage before interpreting missing rows, and keep Duckling SQL charges separate.

### Changed

- Choose `VARIANT` for evolving events queried by field on native storage. Parse JSON text before conversion and inspect field projections. MotherDuck migrates DuckLake catalogs to 1.1 automatically.
- Verify individual and role grants before calling a Guide private. Check the actual filters behind a share's **Filtered** tag and the exact origin trusted for external links in a Dive.

### Fixed

- The dlt/dbt example now locks Python `semver` to 3.1.3 for [GHSA-3qgw-g8j9-rcg4](https://github.com/advisories/GHSA-3qgw-g8j9-rcg4). Run `uv sync --locked` in the updated example to pick up the fix.
- Recover a hosted MCP connection when the last owned database was detached or dropped. A share alone cannot supply its default database.
- Check every writer before adding native table triggers. Older clients can fail on writes and on reads of newer types, even with a cast. The SQL reference also covers stored definition errors when an ad hoc nearest join works but a view or macro fails.

### Upgrade notes

- All 24 skill names and their layers are unchanged. Update using the [install matrix](https://github.com/motherduckdb/agent-skills/blob/v3.7.0/docs/install-matrix.md#updates).
- Use a supported DuckDB 2.0.1 or later client for triggers and `VARIANT`. DuckDB 2.0.0 clients cannot connect. The queue example runs offline by default. A live run uses a temporary native database and never starts a Flight.

## 3.6.0

### Highlights

- **Deploy a Flight and Dive together.** The new `motherduck-deploy-blueprints` skill shows what a pull request can run, which service account owns the results and how to verify the deployment. The catalog now includes 24 skills. All previous skill names still work.
- **Plan for concurrent use.** The refreshed skills explain how several connections share the owner's single writer Duckling, when to queue overlapping loads and how to weigh reader latency against replica cost and freshness.

### Added

- Try the [daily revenue example](https://github.com/motherduckdb/agent-skills/tree/v3.6.0/skills/motherduck-deploy-blueprints/artifacts/daily-aggregate-blueprint). Render preview and production settings without a token. The sample Flight computes daily totals from synthetic orders and publishes a restricted share for a Dive.
- Follow the [deployment guide](https://github.com/motherduckdb/agent-skills/blob/v3.6.0/skills/motherduck-deploy-blueprints/references/OPERATIONS.md) to adopt a paused Flight without rescheduling it, resolve conflicting Terraform and Blueprints ownership, or recover after a partial deployment.

### Changed

- Agents check the connected MCP server's capabilities and reuse relevant Guide and schema context. Dive read access, data sharing and permission to run a Flight are checked separately.
- Customer-facing examples route authenticated tenants to a reader identity and use parameterized queries defined by the backend.
- Generated briefing Dives batch feedback writes and save each page with its run history in one transaction. Viewer requests reuse the prepared tables.

### Fixed

- The six standalone Python examples now run from an installed skill without the repository checkout. The pipeline example checks replay locally. The dlt and dbt reference project verifies the final totals with DuckDB 2.0.1.
- Migration checks now catch changes outside the first compared column and differences when the source metric is zero or missing.

### Upgrade notes

- **Generated Dives** need one owner-run briefing or refresh after updating the Flight, before viewers ask questions or submit feedback.
- **Blueprints** users can validate and render the example offline. A real deploy runs the Flight even in preview. Only production enables its daily schedule. Choose unused names and an isolated test identity before deployment.
- **Codex** users can update MotherDuck Skills in `/plugins`. In Claude Code run `/plugin update motherduck-skills@motherduck-skills`. In Gemini CLI run `gemini extensions update motherduck-skills` and restart the session. See the [install matrix](https://github.com/motherduckdb/agent-skills/blob/v3.6.0/docs/install-matrix.md#updates) for Copilot, Antigravity and Skills CLI updates.

## 3.5.0

### Highlights

- **DuckDB 2.0.1 everywhere.** The `dlt + dbt + MotherDuck` reference pipeline, the MotherDuck artifact test harness, and snippet validation now pin DuckDB 2.0.1, matching the Flight and client guidance from 3.4.0.

### Changed

- `motherduck-build-data-pipeline`: the `dlt-dbt-motherduck-project` reference pins `duckdb==2.0.1` (was 1.5.1) and its `uv.lock` is regenerated. `dlt` 1.24.0 and `dbt-duckdb` 1.10.1 are unchanged; a local dlt load plus `dbt build` passes 13 of 13 on 2.0.1.
- The MotherDuck artifact tests default `MOTHERDUCK_DUCKDB_VERSION` to 2.0.1 (was 1.5.4). Set the variable to test another supported version.
- Snippet validation in CI, release, and the contributor docs runs on `duckdb==2.0.1` instead of the latest upstream DuckDB, so it tracks the version MotherDuck supports.

### Upgrade notes

- **Reference pipeline:** run `uv sync` in `dlt-dbt-motherduck-project` to pick up DuckDB 2.0.1. Projects copied from it can keep 1.5.x, which MotherDuck still supports, but can't use 2.0.0.
- **Claude Code:** `/plugin update motherduck-skills@motherduck-skills`
- **GitHub Copilot CLI:** `/plugin update motherduck@motherduck-skills`
- **Codex:** update **MotherDuck Skills** from `/plugins`.
- **Gemini CLI:** `gemini extensions update motherduck-skills`
- **Google Antigravity:** update the `motherduck` plugin.
- **Skills CLI:** `npx -y skills update -g` (or `-p` for project installs).

## 3.4.0

### Highlights

- **DuckDB 2.0.1 on MotherDuck.** Skills now pin `duckdb==2.0.1` for new Flights and clients, explain that 2.0.0 clients can't connect and 1.3.x is unsupported, and list the DuckDB 2.0 features MotherDuck doesn't support yet (triggers, nested schemas, DuckLake 1.1, `NEAREST BY` in stored views or macros).
- **Dives are private until shared.** Dive skills now grant `READ ON DIVE` to the audience, share the Dive's data and Flights to match, check access with `md_list_dive_grantees`, and act on the `follow_ups` that `grant_access` returns.
- **Row filtering with session context.** Share and customer-facing analytics skills cover secure views keyed on `session_context('<key>')`, with context set by a short-lived token from `POST /v1/tokens/short-lived` or by an embed session.

### Added

- `motherduck-share-data`: a Session Context section (sources, precedence, limits, locked keys) and `md_list_share_grantees`.
- `motherduck-build-cfa-app`: a shared-database pattern with session-context row filtering and server-minted tokens.
- `motherduck-rest-api`: the short-lived token endpoint with `context`, and the embed session's `session_name` and `context` fields.
- `motherduck-pricing-roi`: `MD_INFORMATION_SCHEMA.COMPUTE_USAGE` and `AGENT_USAGE` views, the Usage page, and Azure pricing tiers.
- `motherduck-load-data`: attached Iceberg catalogs, including Microsoft Fabric OneLake, `table_resolution = 'eager'`, and the `__` placeholder column.
- `motherduck-connect` and `motherduck-enable-self-serve-analytics`: Sigma (public beta) and the MotherDuck for Excel add-in (preview).
- `motherduck-security-governance`: Azure regions (`eastus`, `uksouth`), SCIM role assignment from the IdP, and Dive and Flight grantee functions.
- `motherduck-cli`: Dive sharing through `motherduck query`, `dive list --all`, and `guide push --access` as the only CLI way to change a Guide's sharing.

### Changed

- `motherduck-create-flight`: the chart goes in `metadata.chart` instead of `# @flight` source blocks, every new Flight gets one, `instance_type` defaults by plan and should be left out, and run access is checked with `md_list_flight_grantees`.
- `useSQLQuery` examples and artifacts use `isPending` for first load and `isFetching` for background refreshes (TanStack Query v5), replacing `isLoading`.
- `motherduck-ducklake`: bring-your-own-bucket now works across clouds and regions, including Azure.
- Embedding guidance grants the service account `READ` on the Dive and passes tenant context instead of `session_hint`.

### Upgrade notes

- **Claude Code:** `/plugin update motherduck-skills@motherduck-skills`
- **GitHub Copilot CLI:** `/plugin update motherduck@motherduck-skills`
- **Codex:** update **MotherDuck Skills** from `/plugins`.
- **Gemini CLI:** `gemini extensions update motherduck-skills`
- **Google Antigravity:** update the `motherduck` plugin.
- **Skills CLI:** `npx -y skills update -g` (or `-p` for project installs).

## 3.3.0

### Highlights

- **Native Google Antigravity plugin (`motherduck`).** Install MotherDuck in Google Antigravity with one command to get all 23 skills, the hosted remote MotherDuck MCP server (`https://api.motherduck.com/mcp`, OAuth sign-in), the `motherduck-analyst` specialist agent, and DuckDB SQL/Guide guardrails.
- **Reusable Dive UI component kit (`motherduck-dive-components`).** Build consistent, multi-theme Dive UIs with KPI rows, gauges, area/line/bar charts, heatmaps, Sankey diagrams, treemaps, timelines, date pickers, narrative context blocks, and custom component registration — plus a standalone offline gallery and single-file `index.tsx` assembler.
- **Generative briefing Dives (`motherduck-build-malleable-dive`).** Build Dives where a MotherDuck Flight generates daily or monthly briefings from a semantic catalog and viewers can ask follow-up questions, investigate insights, rate pages, and rearrange blocks.

### Added

- `plugins/motherduck-skills-antigravity`: native Google Antigravity plugin bundling all 23 skills, `mcp_config.json` for the hosted MotherDuck MCP server, `agents/motherduck-analyst.md`, `rules/AGENTS.md`, and the official MotherDuck logo.
- `motherduck-dive-components` (workflow skill): component kit, themes (`motherduck`, `swiss`, `paper`, `duck`, `night`, plus `makeTheme`), custom component examples, and `assemble.py` bundler.
- `motherduck-build-malleable-dive` (use-case skill): Flight + Dive templates, learning-loop and spec-contract references, and an end-to-end `nyc-311` recipe.
- Google Antigravity client setup instructions in `motherduck-connect` (`references/MCP_SETUP.md`).

### Changed

- Updated the MCP Registry entry (`mcp-registry/server.json`) and Antigravity plugin to use MotherDuck's official logo and canonical MCP setup documentation URL.
- Added `get_flight_guide` and `motherduck-cli` defaults to Gemini CLI (`GEMINI.md`) and Antigravity (`rules/AGENTS.md`) guidelines.
- Refreshed transitive dependencies in the `dlt + dbt + MotherDuck` reference pipeline lockfile.

### Fixed

- Fixed a syntax issue in the `motherduck-build-malleable-dive` `RECIPE_GUIDE.md` Python boards example and updated a redirected `agent-chat` documentation link in `skills/catalog.json`.

### Upgrade notes

- **Google Antigravity:** install or update with:

  ```bash
  agy plugin install https://github.com/motherduckdb/agent-skills/tree/main/plugins/motherduck-skills-antigravity
  ```

  Then sign in to the `motherduck` MCP server under **Agent settings → Customizations**.
- **Claude Code:** `/plugin update motherduck-skills@motherduck-skills`
- **GitHub Copilot CLI:** `/plugin update motherduck@motherduck-skills`
- **Codex:** update **MotherDuck Skills** from `/plugins`.
- **Gemini CLI:** `gemini extensions update motherduck-skills`
- **Skills CLI:** `npx -y skills update -g` (or `-p` for project installs).

## 3.2.0

### Highlights

- **The GitHub Copilot plugin is now named `motherduck`.** It has the same name as the MotherDuck MCP server it adds, so the plugin and the server are found under one name.
- **The hosted MotherDuck MCP server has an MCP Registry entry**, `io.github.motherduckdb/motherduck`, so MCP clients and registries that read the official MCP Registry can list it.

### Changed

- **Breaking for GitHub Copilot CLI:** the plugin `motherduck-skills` is renamed to `motherduck`. The skills and the MCP server are unchanged.
- The Claude Code, Codex, and Cursor plugins keep the name `motherduck-skills`. The Gemini CLI extension is unchanged.

### Upgrade notes

- GitHub Copilot CLI users replace the old plugin with the renamed one:

  ```text
  /plugin marketplace update motherduck-skills
  /plugin uninstall motherduck-skills
  /plugin install motherduck@motherduck-skills
  ```

- No action is needed for Claude Code, Codex, Cursor, or Gemini CLI.

## 3.1.0

### Highlights

- **A native GitHub Copilot plugin.** GitHub Copilot CLI now installs a Copilot-format package instead of the Claude-format one. The install commands are unchanged.
- **The MotherDuck MCP server is included for GitHub Copilot.** The plugin registers the remote MotherDuck MCP server, so Copilot can explore schemas, run queries, and work with Dives, Flights, and Guides without separate MCP setup. Sign-in happens in the browser; no token is stored in configuration.

### Added

- `plugins/motherduck-skills-copilot`, an [Agent Plugins 1.0](https://agent-plugins.org) package with the 21 skills and an `mcp.json` that points at `https://api.motherduck.com/mcp`.
- `.github/plugin/marketplace.json`, the marketplace catalog GitHub Copilot CLI reads for this repository.

### Fixed

- The `motherduck-security-governance` skill had a description that strict YAML parsers rejected, so some agents and linters loaded the skill without a name or description. The description is reworded and now parses everywhere.

### Upgrade notes

- GitHub Copilot CLI users: run `/plugin update motherduck-skills@motherduck-skills`. The skills are the same. A `motherduck` MCP server is added, and Copilot asks for a browser sign-in to MotherDuck the first time the server is used. Disable the server from `/mcp` if it is not wanted.
- Claude Code, Codex, Cursor, and Gemini CLI installs are unchanged apart from the description fix.

## 3.0.0

### Highlights

- **Access control, end to end.** Agents can now design and review who reads and writes what in MotherDuck: roles, share grants, table-level security, row-level security, column-level security, and masking. Seven ready-made setups cover a first warehouse, separate dev and prod, a curated BI reader, team roles, row and column rules for internal teams, per-customer isolation for customer-facing apps, and agencies serving several clients, each with its Terraform shape.
- **Dives that are complete on the first save.** New Dives start from a template that resizes from phone width to wide panes, supports light and dark themes, keeps filters when a link is shared, shows loading, empty, and error states per section, shows data freshness, exports to CSV, and can include a button that runs a Flight.
- **Watchable Flights by default.** Every new Flight is instrumented for the Flight Explainer, so each run shows its steps, row counts, timing, and the step that failed.
- **Agents pick the right skill more often.** Rewritten skill descriptions and removed contradictions raised correct skill selection in our evals from 70% to 93% of runs, and fully passing tasks from 55% to 85%.

### Added

- Guidance for the September and October 2026 MotherDuck launches:
  - secure views on shares (row-level security, column-level security, masking)
  - Dive write-back through Flights, and `GRANT RUN ON FLIGHT`
  - Flight sizes F4, F16, and F32
  - the Flight Explainer
  - AI SQL functions (`prompt_jev()` for classification and image detection, `prompt()` with reasoning models, `embedding()`)
  - `connection_timeout` for services that should fail fast
  - Guides managed as files with `motherduck guide`
  - the Admin API user listing (`GET /v1/users`)
  - the official Terraform provider
  - Agent Chat in Dives
  - AWS Marketplace purchasing
  - cross-region DuckLake buckets
- MotherDuck MCP server setup for Claude Code, Claude, Cursor, VS Code with GitHub Copilot, Gemini CLI, ChatGPT, Codex, and Copilot Studio.
- A query performance guide: reading `EXPLAIN ANALYZE`, using query history to find waiting, spilling, or data-transfer problems, and when a larger Duckling is the right fix.
- Coverage for MotherDuck MCP tools that were missing:
  - Flight run grants and the Flight Explainer views
  - focused Dive edits and one-step Dive data sharing
  - Guide visibility
  - macros
  - short-lived tokens
- Exports from Dives, and Guides that document the tables your Flights create.

### Changed

- **Breaking:** `motherduck-design-dive` is now part of `motherduck-create-dive`. One skill covers building, designing, theming, and publishing Dives.
- Dive guidance now follows MotherDuck's live Dive runtime guide instead of repeating it. Designs use the MotherDuck palette and runtime-supported styling, and agents follow the runtime's review step before saving a Dive.
- Customer-facing app guidance now defaults to a database, a reader service account, and a restricted share per tenant, with read-scaling tokens kept in the backend.
- Flight run grants and organization-wide Guides are recommended to you, then applied only after you confirm.
- Read scaling uses `session_name` (the older `session_hint` still works but is deprecated).
- The Gemini `/motherduck:route` command now names the skill to start with instead of a fixed sequence.

### Fixed

- Flight creation used outdated MCP parameter names (`md_token_name`, `md_secret_names`); it now uses `access_token_name` and `flight_secret_names`.
- Rules that disagreed between skills are now worded the same everywhere:
  - when to fully qualify table names
  - when to load the Dive guide
  - when to load Guides before a query
- Older text claimed shares could not enforce row or column rules, and that Flight run limits were undocumented. Both are corrected.
- Agents no longer try to call admin MCP tools that the hosted MotherDuck server does not provide.
- Secure views are always written with explicit column lists, so a new source column never leaks to consumers.
- Pipelines no longer fall back to row-by-row inserts.

### Upgrade notes

- Replace any use of `/motherduck-design-dive` with `/motherduck-create-dive`.
- Reinstall or update the plugin or extension in your agent to pick up the new skills.
- If your code passes `session_hint` in a MotherDuck connection string, switch it to `session_name`.

## 2.6.0

### Highlights

- Two new skills: `motherduck-cli` for working with MotherDuck from a terminal and local files, and `motherduck-manage-guides` for the business definitions and conventions agents should follow.
- Faster, more focused skill loading: skill descriptions are about two thirds shorter, and long examples load only when a task needs them.

### Added

- `motherduck-cli` and `motherduck-manage-guides`, bringing the catalog to 22 skills.
- More guidance for shares granted to roles, table-level filtering, the Dive lifecycle and embedding, and Flight configuration and runs.

### Changed

- Agents reuse an existing connection and schema context instead of rediscovering it, keep your existing design during small edits, and scale validation to the size of the change.
- The README has one installation section and one complete skill list.

### Fixed

- Installation now uses `npx -y skills` with no global installer, and states the Node.js 22.20+ requirement for that route.

## 2.5.0

### Highlights

- A dedicated Dive design workflow: mobile-first layouts, light and dark themes, room for filters, reusable layouts across customers, and a restrained business-analytics style.
- A repeatable review loop with screenshots at phone and desktop sizes before a Dive is handed off.

### Added

- `motherduck-design-dive`, with a responsive design system and a visual review playbook (merged into `motherduck-create-dive` in 3.0.0).

### Changed

- Dashboard and Dive creation guidance routes design work through the new workflow, with modernized responsive examples.

### Fixed

- Live MotherDuck examples pin a supported DuckDB version, so validation never picks an unsupported client.

## 2.4.0

### Highlights

- A leaner skill catalog that tells agents what to discover first and where they need your permission before acting.
- Guidance for administering service accounts, tokens, Ducklings, and embedded Dive sessions through the MotherDuck MCP server.

### Added

- MCP-first administration guidance in `motherduck-rest-api`.

### Changed

- Removed repeated instructions and claims likely to go stale (plan names, versions, browser sizes, runtime limits); agents check live sources instead.

### Fixed

- Pipeline validation queries in the dlt and dbt reference project use fully qualified table names.

## 2.3.0

### Changed

- References to the MotherDuck examples repository now point to the MotherDuck Cookbook.

## 2.2.2

### Fixed

- Security update for the dlt and dbt reference project: updated GitPython, urllib3, and idna to resolve all open Dependabot alerts. The project's direct dependencies are unchanged.

## 2.2.1

### Added

- `motherduck-create-flight`: create, schedule, run, and debug MotherDuck Flights (Python jobs on MotherDuck compute), with ready-to-deploy templates for dlt ingestion, a Postgres mirror, and a scheduled S3 partition refresh.

### Changed

- The README leads with installation and shows the latest release.

## 2.2.0

### Highlights

- First tagged release of MotherDuck Skills, packaged for Claude Code, Codex, Cursor, GitHub Copilot, and Gemini CLI.

### Added

- A three-layer catalog: utility skills (connect, explore, query, DuckDB SQL), workflow skills (load, model, share, Dives, DuckLake, security, pricing), and use-case skills (customer-facing apps, dashboards, data pipelines, migrations, self-serve analytics, partner delivery).
- REST API administration for service accounts, tokens, and Duckling configuration.
- Guidance on choosing a DuckDB runtime when connecting, and a file-based project scaffold for data modeling.
