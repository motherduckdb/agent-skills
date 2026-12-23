# DuckLake Playbook

Use this reference when the question is no longer "what is DuckLake?" but "should we use it here, and if so, how?"

## Contents

| Section | Covers |
|---|---|
| MotherDuck-first position | When native storage stays the default |
| Choose the mode deliberately | Fully managed vs BYOB vs own compute |
| Default decision rules | Native-vs-DuckLake heuristics |
| SQL patterns | CREATE DATABASE options, BYOB, metadata attach |
| Data inlining posture | When inlining helps and how to flush |
| Maintenance is explicit | Compaction, CHECKPOINT, ownership of upkeep |
| Sharing and write constraints | Share limits and single-writer realities |
| Gotchas | Common DuckLake mistakes |
| Escalate to higher-level skills | When another skill owns the question |

MotherDuck's current DuckLake docs define the supported specification versions, lifecycle status, and compatibility matrix. Verify those live rather than carrying a version or status forward from this reference. Treat DuckLake as an opt-in open-table-format path, not as the default storage posture for every analytical workload.

## MotherDuck-first position

Start with native MotherDuck storage unless there is a concrete requirement for:

- open-table-format posture
- object storage as the source of truth
- bring-your-own-bucket ownership
- own-compute writes against a MotherDuck-backed DuckLake catalog
- file-aware maintenance and explicit compaction behavior

Do not move a workload to DuckLake just because it is large. MotherDuck's public docs explicitly note that native MotherDuck storage is often 2x-10x faster for reads than DuckLake.

## Choose the mode deliberately

| Need | Recommended mode |
| --- | --- |
| Fastest evaluation, fewest moving parts | Fully managed DuckLake |
| Customer-owned S3 bucket, MotherDuck does the querying | BYOB with MotherDuck compute |
| Customer-owned S3 bucket and customer-controlled compute | BYOB with own compute |

Use own compute only when the compute boundary matters operationally. It adds credential handling, metadata attach steps, and a clearer maintenance burden.

## Default decision rules

Choose native MotherDuck when:

- the workload is mostly BI, dashboards, ad hoc analytics, or serving tables
- the team wants the simplest operating model
- read performance matters more than open-format posture
- no one actually needs bucket ownership or file-level operations

Choose DuckLake when:

- object storage must remain the durable data boundary
- you need open-table-format semantics
- you want to register or keep operating on Parquet-backed lake data
- you are prepared to own explicit maintenance
- the architecture benefits from a MotherDuck catalog plus lake storage split

## SQL patterns you should actually use

### Fully managed DuckLake

```sql
CREATE DATABASE my_ducklake (TYPE DUCKLAKE);
```

Use this to evaluate DuckLake with the fewest decisions. Treat it as the default first step when the user wants to try DuckLake but does not yet require a customer-owned bucket.

### Fully managed DuckLake with custom inlining

```sql
CREATE DATABASE my_ducklake (
    TYPE DUCKLAKE,
    DATA_INLINING_ROW_LIMIT 100
);
```

Use custom inlining only when the ingest pattern justifies it. Small, frequent writes are the main reason to tune this.

### BYOB DuckLake

```sql
CREATE DATABASE my_ducklake (
    TYPE DUCKLAKE,
    DATA_PATH 's3://my-bucket/my-prefix/'
);
```

BYOB storage can be Amazon S3, Cloudflare R2, Azure Blob Storage, Google Cloud Storage, or another S3-compatible store, in any region or cloud. Keep it in the organization's cloud and region for performance: S3 for AWS organizations, Azure Blob Storage or ADLS for Azure organizations. Cross-region or cross-cloud storage adds latency and provider transfer charges.

For Azure, use a connection-string secret stored in MotherDuck (a local Azure CLI sign-in isn't available on MotherDuck compute):

```sql
CREATE SECRET ducklake_azure IN MOTHERDUCK (
    TYPE AZURE,
    CONNECTION_STRING '<azure_storage_connection_string>',
    SCOPE 'azure://<container_name>/<ducklake_prefix>/'
);

CREATE DATABASE my_ducklake (
    TYPE DUCKLAKE,
    DATA_PATH 'azure://<container_name>/<ducklake_prefix>/'
);
```

Additional options to verify against current docs before using:

- `DATA_INLINING_ROW_LIMIT`
- `SNAPSHOT_RETENTION_DAYS`
- encryption-related options

DuckLake databases should not be presented as transient databases unless current docs explicitly add that support.

### Attach the metadata database for own-compute access

```sql
ATTACH 'ducklake:md:__ducklake_metadata_<database_name>' AS my_ducklake;
```

Important:

- the metadata database attach is an own-compute pattern, not the default MotherDuck operating surface
- only the database owner can attach the metadata database
- verify the DuckDB and DuckLake version matrix before direct metadata-catalog access; newer DuckLake spec versions can require newer DuckDB clients
- do not recommend this path unless the user actually needs their own DuckDB client to read and write the lake directly

## Data inlining posture

Data inlining is on by default on MotherDuck, with a limit of 10 rows per insert. Inserts up to the limit go into the metadata catalog instead of Parquet files. Change the threshold with `DATA_INLINING_ROW_LIMIT`, or set it to 0 to turn inlining off.

With a customer-owned bucket, inlined rows sit in the MotherDuck-managed catalog until they are flushed. If table rows must be stored in the customer's bucket, set `DATA_INLINING_ROW_LIMIT` to 0 before writing data. That does not move rows that are already inlined.

Raise the limit when:

- inserts arrive in very small batches
- the workload is append-heavy and frequent
- the cost of creating many tiny Parquet files would dominate the write path

Do not lead with inlining as a universal optimization. It is a write-shape optimization, not the main reason to choose DuckLake.

MotherDuck does not flush inlined data automatically. Flush it explicitly:

```sql
CALL ducklake_flush_inlined_data('my_ducklake');
CALL ducklake_flush_inlined_data('my_ducklake', schema_name => 'my_schema');
CALL ducklake_flush_inlined_data('my_ducklake', schema_name => 'my_schema', table_name => 'my_table');
```

## Maintenance is explicit

MotherDuck docs explicitly say DuckLake maintenance is not automatic.

That means you should define:

- who runs maintenance
- from which compute surface
- how often compaction or cleanup runs
- what freshness or file-count thresholds trigger it

If the design has no answer for maintenance, it is not ready for DuckLake.

Use `CHECKPOINT` as the current high-level maintenance wrapper when current docs recommend it for the DuckLake operation in question. Keep lower-level maintenance functions as targeted tools for cases where the docs call for them directly.

For file compaction, upstream DuckLake documents `ducklake_merge_adjacent_files(...)` and related auto-compaction options. DuckLake v1.0 also adds features such as sorted tables, bucket partitioning, data inlining, and deletion vectors. Treat those as explicit design and maintenance choices, not background behavior, and verify MotherDuck support plus schema-evolution/time-travel constraints before recommending a policy.

## Sharing and write constraints

Current MotherDuck docs call out a few important limits:

- sharing is limited compared with native databases and is tied to existing share functionality
- only auto-update shares are supported for DuckLake read-only sharing
- write permissions are effectively single-account at the database level today
- concurrent append-only writes can work, but concurrent updates, deletes, or DDL are much more constrained

Do not promise a broad multi-writer lakehouse collaboration model unless the current docs explicitly confirm it.

## Gotchas

- Upstream DuckLake v1.0 features such as sorted tables, bucket partitioning, deletion vectors, and default inlining may not map one-for-one to the current MotherDuck DuckLake surface. Verify MotherDuck docs before relying on new extension features.
- Keep the MotherDuck product surface separate from raw DuckLake extension assumptions. The extension can expose behaviors that MotherDuck does not expose the same way.
- BYOB region restrictions apply to DuckLake storage, not to ordinary remote reads from S3-compatible storage.
- Do not use DuckLake as a generic "big data" answer when native MotherDuck would be simpler and faster.
- Do not hide maintenance costs. File-aware storage shifts operational responsibility upward.
- If the user only needs ingestion from object storage, `motherduck-load-data` may be the real skill they need, not `motherduck-ducklake`.

## Escalate to higher-level skills when needed

- Use `motherduck-build-data-pipeline` when DuckLake is only one layer of a broader ingestion-to-serving design.
- Use `motherduck-security-governance` when BYOB, ownership, or regional placement decisions are driving the storage choice.
- Use `motherduck-pricing-roi` when the real question is whether the operational overhead of DuckLake is worth it.
