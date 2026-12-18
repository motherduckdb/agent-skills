---
name: motherduck-connect
description: Configure MotherDuck clients, MCP and authentication. Troubleshoot attach modes, timeouts, writer concurrency, read scaling and pools.
argument-hint: [app-or-runtime]
license: MIT
---

# Connect to MotherDuck

## Source Of Truth

- Prefer current MotherDuck connection, attach-mode, read-scaling, and multithreading docs.
- If the MotherDuck MCP `ask_docs_question` tool is available, use it first for current connection behavior.
- When it is unavailable, verify guidance against the public docs before making firm claims about connection strings, token types, or read-scaling behavior.

## Default Posture

- Start with the Postgres endpoint for backend applications, BI tools and serverless runtimes that want PostgreSQL wire compatibility. Use `pg.<region>-aws.motherduck.com` or `pg.<region>-azure.motherduck.com`, port `5432`, user `postgres` and `sslmode=verify-full`. Keep the access token in managed secrets.
- For BI tools, treat the PG endpoint as the compatibility path for Power BI, Tableau Cloud, and Sigma (public beta, read-only, with a read-scaling token) when current docs list them as supported. For spreadsheet users, the MotherDuck for Excel add-in (preview) loads tables and PivotTables and can write ranges back without a driver.
- Use the native DuckDB API when you need local files, hybrid local/cloud execution, or direct DuckDB control.
- Use `md:` for multi-database exploration, bootstrap and temporary validation. Opening `md:<db>` directly selects the active database but still loads the saved workspace. Attachments and detachments sync across that user's workspace connections, including the UI.
- For an isolated job start a fresh `md:<db>?attach_mode=single` session. Attach other permitted databases or shares there as needed. These changes last only for that session. Never prune the user's workspace to speed up a job.
- Reuse the authorized connection. On hosted MCP, check `get_connection_info` when the account or organization is unclear or expected objects are missing. Match identity again before moving to CLI, native SQL or CI. A connected tool does not authorize exporting credentials. See `references/MCP_SETUP.md` for tool discovery and handoff.
- One read-write Duckling per owner writes all its databases. More connections share that compute. Batch writes and serialize overlapping refreshes. Isolate readers with restricted shares or a bounded read-scaling pool. See `references/CONNECTION_GUIDE.md` for sizing and freshness checks.
- For services that should fail over instead of blocking while a Duckling starts, bound native `md:` connects with `connection_timeout` (`md:my_db?connection_timeout=30s`, `MOTHERDUCK_CONNECTION_TIMEOUT`, or `SET motherduck_connection_timeout = '30s'` before the first `ATTACH 'md:'`). It applies to DuckDB clients with the MotherDuck extension, not the PG endpoint or Wasm. Without it, only network retries are bounded.
- For Claude, ChatGPT, Codex, Gemini, Microsoft 365 Copilot or Copilot Studio, read `references/MCP_SETUP.md` for the official connection or OAuth dynamic client registration (DCR). Hosted MCP at `https://api.motherduck.com/mcp` needs an attached database the identity owns. If tools fail after a drop, check `SHOW ALL DATABASES` in the UI and consider recovery before creating anything.
- When the user requests raw JSON configuration, return only the requested object with the specified field types. Omit Markdown fences and commentary.
- Use native DuckDB `custom_user_agent` where supported; for PG endpoint clients, prefer the client's `application_name` setting when available. The tag shows per query in the Duckling Overview, which makes it the quickest way to see which workload is using a Duckling.

## Runtime Selection

Pick the connection method (above) and the runtime separately. The runtime is what actually executes queries: MotherDuck MCP, the MotherDuck CLI, a Python or Node process, or the DuckDB CLI.

For answer, review, or planning requests, inspect the available runtimes and recommend a path without installing anything. Install or configure a runtime only when the user asks to connect, build, or change the application.

Reuse the project’s language, dependencies, and working connection. Prefer MCP for chat-only exploration and the MotherDuck CLI for file-shaped Dive/Flight work or large output. For application code, use its existing runtime; choose a new runtime only when none is established.

Before installing a DuckDB client, check `https://motherduck.com/docs/duckdb-versions.json` and pin a MotherDuck-supported version. Keep an existing compatible pin unless the task requires an upgrade. See the runtime reference for installation examples.

As of December 2026 MotherDuck accepts DuckDB 1.4.x through 2.0.1 (the exact minimum varies by region), and new installs should take 2.0.1 for the current optimizations. DuckDB 2.0.0 cannot connect, and 1.3.x is no longer supported. The MotherDuck CLI needs 1.5.5 or later. The ranges move with each release, so read the live JSON rather than trusting these numbers.

## Workflow

1. Choose the connection path for the workload; keep ingestion and serving paths distinct when their needs differ.
2. Put the MotherDuck token in environment-managed secrets, not in source code.
3. Establish the connection with explicit SSL settings where required.
4. Verify the connection with `SELECT 1 AS connected` and then list reachable tables.
5. For concurrent reads, cap in-flight queries and measure queue time, latency, freshness and cost before increasing the replica limit. Use stable session affinity for personalized reads.

## References

- Read `references/MCP_SETUP.md` to add the MotherDuck MCP server to an AI client.

Read only the reference sections needed for the current task.

- Read `references/CONNECTION_GUIDE.md` for connection-method selection, PG endpoint and native DuckDB examples, token handling, read scaling, attach modes, and common failure modes
- Read `references/RUNTIME_SELECTION.md` for the MCP-vs-Python-vs-Node-vs-CLI decision tree, detection commands, install snippets, and the DuckDB version-pinning workflow

## Related Skills

Load related skills only for missing capabilities; reuse established context.

- `motherduck-explore` for discovering databases, tables, columns, and shares after the connection is established
- `motherduck-query` for executing DuckDB SQL against the connected databases
- `motherduck-duckdb-sql` for DuckDB syntax and function lookup support
- `motherduck-rest-api` for control-plane admin operations; those use `MOTHERDUCK_ADMIN_TOKEN`, which is never used for database connections
- `motherduck-cli` for terminal queries and file-oriented Dive/Flight authoring
