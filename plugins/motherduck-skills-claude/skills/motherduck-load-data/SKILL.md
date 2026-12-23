---
name: motherduck-load-data
description: Load or refresh MotherDuck tables from files, DuckDB databases, cloud storage, dataframes or external tables. Use to fix incremental loads that miss changed or late rows or create duplicates.
argument-hint: [source-and-target]
license: MIT
---

# Load Data into MotherDuck

## Source Of Truth

- Prefer current MotherDuck loading, cloud-storage, and Postgres-endpoint loading docs first.
- Use `CREATE SECRET` and cloud-storage docs for protected-object-store workflows.
- Use the DuckDB database upload docs when the source is an existing local `.duckdb`, `.ddb`, or attached DuckDB database.
- Keep the loading advice aligned with MotherDuck's documented posture:
  - batch over streaming
  - Parquet over CSV when you control the format
  - dataframe, `COPY`, CTAS, or `INSERT ... SELECT` over row-by-row inserts
  - native MotherDuck storage first unless DuckLake is explicitly required

## Default Posture

- Start by classifying the source: object storage or HTTPS, local file or local DuckDB, in-memory rows, or an external database.
- Use CTAS for first loads. For recurring loads, stage immutable files in parallel, then batch through the database owner’s single read-write Duckling. Reserve plain append for exactly-once inputs. Otherwise deduplicate by a stable key or replace a complete partition in one transaction.
- Stop a multi-statement load at the first error and send `ROLLBACK`. A later `COMMIT` reports no error either way: after a constraint or conversion failure it discards everything, and after a typo or missing table a DuckDB client publishes the part that ran.
- For whole DuckDB databases, use a fresh target with `CREATE DATABASE remote_name FROM CURRENT_DATABASE()`, an attached local database, a local file path from a native client, or a remote `.duckdb` file URL such as S3. File imports physically copy data. Native database clones are zero-copy. For a share with an include pattern or secure views, use plain `COPY FROM DATABASE` to copy only exposed data into a fresh target.
- Prefer Parquet when you control the format. Load a file set in one `read_parquet` scan over a glob or file list. For private S3, verify a scoped storage secret is available to the identity performing the read. Keep credentials out of SQL examples and chat.
- For evolving events on native storage, parse JSON text through `::JSON::VARIANT` with a supported DuckDB 2.0.1+ client. Check the scan projections in `EXPLAIN` for shredded field paths. DuckLake reads the full column. See `motherduck-duckdb-sql` for field and trigger semantics.
- Before local-file import, export or `COPY FROM DATABASE`, capture trigger definitions from the source with `SELECT database_name, schema_name, table_name, trigger_name, sql FROM duckdb_triggers()`. These paths omit triggers. Recreate intended ones and test their effects with compatible writers before resuming writes.
- When source rows change after creation (order status, refunds, CRM fields), load by an `updated_at` watermark with an overlap window and merge on the key. A creation-date or `max(id)` watermark silently misses updates and late rows. See the reference's Changing Source Rows section.
- Aim for Parquet files of 10-256 MB. Many files under 1 MB are slow to list and open, so buffer or compact upstream. For Kafka and near-real-time feeds, batch before MotherDuck. For Excel and XML see Other Sources in the reference.
- Treat the Postgres endpoint as a thin-client path for server-side remote reads, not for local-file or extension-driven ingestion.
- Bootstrap the target MotherDuck database first when the ingestion tool does not create it automatically.
- Verify the owner and destination before creating anything. An unexpected missing database can mean the wrong account. Hosted MCP cannot read local paths. For remote SQL writes follow the active `query_rw` approval rules.
- Keep raw landing minimally transformed; do typing, deduplication, and business logic in staging or modeling steps.
- Keep source storage close to the MotherDuck region when you control placement: S3 for AWS organizations, Azure Blob Storage or ADLS for Azure organizations (`eastus`, `uksouth`).
- For an Iceberg REST catalog (including Microsoft Fabric OneLake), attach it as a database with `CREATE DATABASE ... (TYPE ICEBERG, ...)` and copy tables in with CTAS; read loose Iceberg or Delta folders with `iceberg_scan` or `delta_scan`. See the reference's Iceberg section.

## Workflow

1. Identify where the source data actually lives.
2. Choose the loading path:
   - object storage or HTTPS: remote read into MotherDuck
   - local file or local DuckDB: use a DuckDB client path
   - remote DuckDB database file: use `CREATE DATABASE ... FROM '<cloud-url>'` with the required cloud secret
   - in-memory rows: Arrow or dataframe bulk load first, batched inserts only as a fallback
   - external database: use the appropriate scan or replication path from a DuckDB-capable environment
3. Land the data into a raw or staging table with minimal transformation.
4. Validate row counts, types, and a few business aggregates immediately after the load.
5. Promote into modeled tables only when the request includes transformation; a load request is complete after its destination data is validated.

For answer, review, or planning requests, recommend the loading path without mutating data. For load or implementation requests, perform the requested in-scope write and validation; ask before destructive replacement or a broader external write.

## References

Read only the reference sections needed for the current task.

- Read `references/INGESTION_PATTERNS.md` for format-specific options, cloud-storage secrets, Postgres-endpoint loading tradeoffs, Python dataframe paths, and advanced ingestion patterns.

## Related Skills

Load related skills only for missing capabilities; reuse established context.

- `motherduck-connect` for choosing between the Postgres endpoint and a DuckDB client path
- `motherduck-explore` for inspecting destination databases and validating landed tables
- `motherduck-query` for writing CTAS, append, and validation SQL
- `motherduck-model-data` for promoting landed data into staging and analytics tables
- `motherduck-ducklake` only when object-storage-backed lakehouse storage is an explicit requirement
- `motherduck-cli` when a shell-based load should stream structured output to files
