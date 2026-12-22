<!-- Preserved detailed implementation guidance moved from SKILL.md so the main skill can stay concise. -->


# Build a Data Pipeline with MotherDuck

Use this skill when designing an end-to-end workflow that moves data from raw sources through transformation stages into analytics-ready output. This is a use-case skill -- it ties together lower-level skills into a complete pipeline.

## Contents

- [Source Of Truth](#source-of-truth)
- [Language Focus: TypeScript/Javascript and Python](#language-focus-typescriptjavascript-and-python)
- [TypeScript/Javascript Orchestration Starter](#typescriptjavascript-orchestration-starter)
- [Prerequisites](#prerequisites)
- [Runnable Reference Project](#runnable-reference-project)
- [Verified Delivery Defaults](#verified-delivery-defaults)
- [Validation Signals](#validation-signals)
- [Pipeline Architecture](#pipeline-architecture)
- [Step 1: Design the Target Schema](#step-1-design-the-target-schema)
- [Step 2: Ingest Raw Data into Raw](#step-2-ingest-raw-data-into-raw)
- [Step 3: Promote Into Staging and Write Transformation Queries](#step-3-promote-into-staging-and-write-transformation-queries)
- [Step 4: Materialize Analytics Tables](#step-4-materialize-analytics-tables)
- [Step 5: Validate Data Quality](#step-5-validate-data-quality)
- [Step 6: Serve Results](#step-6-serve-results)
- [Incremental Load Patterns](#incremental-load-patterns)
- [Complete Pipeline Example](#complete-pipeline-example)
- [Scheduling Considerations](#scheduling-considerations)
- [Key Rules](#key-rules)
- [Common Mistakes](#common-mistakes)
- [Related Skills](#related-skills)

## Source Of Truth

- Prefer current MotherDuck loading, connection, tagging, and storage docs first.
- If the MotherDuck MCP `ask_docs_question` feature is available, use it before falling back to public docs.
- Keep the pipeline guidance aligned with the documented posture:
  - batch over streaming
  - raw landing before curation
  - Parquet and bulk paths over row-by-row inserts
  - native MotherDuck storage first unless DuckLake is explicitly required

## Language Focus: TypeScript/Javascript and Python

- Prefer **Python** as the default language for pipeline implementation:
  - ingestion jobs
  - transformation runners
  - notebook validation
  - orchestration glue
- Prefer **TypeScript/Javascript** when the pipeline connects directly to:
  - backend services
  - event ingestion APIs
  - product-side control planes
- If the user asks for implementation code, bias toward Python unless their existing stack is clearly Node.js.

## TypeScript/Javascript Orchestration Starter

For Node.js pipelines, prefer the native DuckDB path when you need any of these:

- local-file ingestion
- extension-backed reads
- hybrid local and remote execution
- tighter control over DuckDB behavior

Use the PG endpoint only when the pipeline already lives in a PostgreSQL-driver environment and the work is limited to server-side SQL against MotherDuck-managed data or remote object reads.

Native DuckDB path for Node.js:

```ts
import { DuckDBInstance } from "@duckdb/node-api";
import { readFile } from "node:fs/promises";

const instance = await DuckDBInstance.create(
  "md:?custom_user_agent=agent-skills/3.8.1(harness-<harness>;llm-<llm>)"
);
const conn = await instance.connect();
for (const file of ["01_ingest.sql", "02_transform.sql", "03_publish.sql"]) {
  await conn.run(await readFile(`sql/pipeline/${file}`, "utf8"));
}
conn.close();
```

PG endpoint path for existing PostgreSQL-driver stacks:

```ts
import pg from "pg";
import { readFile } from "node:fs/promises";

const client = new pg.Client({
  host: "pg.us-east-1-aws.motherduck.com",
  port: 5432,
  database: "staging",
  user: "postgres",
  password: process.env.MOTHERDUCK_TOKEN,
  ssl: { rejectUnauthorized: true },
});

await client.connect();
for (const file of ["01_ingest.sql", "02_transform.sql", "03_publish.sql"]) {
  await client.query(await readFile(`sql/pipeline/${file}`, "utf8"));
}
await client.end();
```

Do not use the PG endpoint for local-file `COPY`, extension installation, or other client-only DuckDB behaviors.

## Prerequisites

- MotherDuck connection established (see `motherduck-connect` skill)
- Familiarity with data ingestion patterns (see `motherduck-load-data` skill)
- Understanding of schema design (see `motherduck-model-data` skill)
- Ability to write transformation queries (see `motherduck-query` skill)

## Runnable Reference Project

For a fully runnable example in this repo, start with:

- `references/dlt-dbt-motherduck-project/`

That reference project is intentionally small and verified against a real MotherDuck run. It combines:

- `dlt` for raw loading
- `dbt-duckdb` for staging and analytics models
- Python validation for output checks

Operational notes from that verified example:

- bootstrap the target MotherDuck database before running `dlt`; the `motherduck` destination does not create the database for you
- use Python 3.11 or 3.12 to reproduce this reference stack; its tested `dbt-duckdb` path did not run reliably on Python 3.14
- if you want exact schema names like `raw`, `staging`, and `analytics` in dbt, override `generate_schema_name`; otherwise dbt defaults may append the target schema name

## Verified Delivery Defaults

The repeated repo runs point to a stable pipeline posture:

- prefer Parquet or other bulk landing paths over row inserts
- keep explicit `raw`, `staging`, and `analytics` boundaries even in small examples
- distinguish local fixture checks from validation against an authorized MotherDuck target
- bootstrap the target MotherDuck database before loaders that assume it already exists
- consolidate writes for each database into one bounded phase and one writer connection where practical
- run dependent phases serially, with dbt concurrency set to one, so retries do not compete with an active writer
- project reader queries to the required columns and cap preview or validation detail reads with `LIMIT`; retain separate full counts when the contract needs them

## Validation Signals

Use these signals for testing, review, and regression checks. They are not an instruction to include a separate "Validation Signals" section in normal user-facing replies.

- run `artifacts/pipeline_stage_example.py` against temporary MotherDuck databases
- verify the output reports `ingestion_mode` as `bulk_parquet_stage`
- verify the stage counts show raw > staging only when deduplication is expected
- run the local artifact once. It replays the batch internally and checks the stage snapshot
- run `references/dlt-dbt-motherduck-project/` end to end when the change affects the reference pipeline shape

---

## Pipeline Architecture

For a full pipeline, choose explicit stage boundaries. A small project can keep several stages in one database. Reuse existing stages for a scoped change.

For code examples and execution:

- default to **Python** for the pipeline runner
- show **TypeScript/Javascript** only when the pipeline is embedded in an existing Node.js service or control plane

```
Source --> Raw --> Staging --> Analytics/Serve
```

- **Source:** External data -- files, cloud storage (S3, GCS, Azure), APIs, databases.
- **Raw:** Append-only landing data preserved as close to the source as practical.
- **Staging:** Cleaned, typed, deduplicated intermediate tables.
- **Analytics/Serve:** Analytics-ready tables, views, Dives, or shares for downstream consumption.

Separating stages ensures you never lose raw data, can debug transformations independently, and can rebuild downstream assets from raw or staging at any time.

When stages live in separate databases, MotherDuck supports cross-database queries seamlessly. Reference tables in other databases with fully qualified names:

```sql
-- Query staging data from the analytics database context
SELECT * FROM "raw"."main"."orders_landing" WHERE order_date >= '2024-01-01';
-- Join across databases
SELECT s.*, c.customer_name
FROM "staging"."main"."orders_clean" s
LEFT JOIN "raw"."main"."customers_landing" c ON s.customer_id = c.customer_id;
```

Each connection must have the upstream data attached. Separate owners exchange data through shares and check published watermarks before processing. A single transaction can only write one database.

---

## Step 1: Design the Target Schema

Start from the end -- what does the analytics team need? Design output tables first, then work backward.

For separate publication or ownership boundaries, split stages into databases. Run each create under its intended owner.

```sql
CREATE DATABASE IF NOT EXISTS raw;       -- Append-only ingested data
CREATE DATABASE IF NOT EXISTS staging;   -- Cleaned and deduplicated data
CREATE DATABASE IF NOT EXISTS analytics; -- Denormalized, business-ready tables
```

Design wide, denormalized analytics tables (see `motherduck-model-data` skill). Pre-join dimensions so analysts do not need to write joins.

For a minimal dbt project, one MotherDuck database with explicit `raw`, `staging`, and `analytics` schemas is also acceptable. That keeps the project small while preserving stage boundaries in the relation names.

---

## Step 2: Ingest Raw Data into Raw

Use `motherduck-load-data` skill patterns. Land data in `raw` as-is -- no transformations at this stage.

```sql
CREATE OR REPLACE TABLE "raw"."main"."orders_landing" AS
SELECT * FROM read_parquet('s3://bucket/orders/*.parquet');

CREATE OR REPLACE TABLE "raw"."main"."customers_landing" AS
SELECT * FROM read_csv('s3://bucket/customers/customers.csv');
```

Use `CREATE OR REPLACE TABLE` for idempotent full refreshes. Validate after loading:

```sql
SELECT 'orders_landing' AS table_name, count(*) AS row_count FROM "raw"."main"."orders_landing"
UNION ALL
SELECT 'customers_landing', count(*) FROM "raw"."main"."customers_landing";
```

Operational defaults:

- buffer API or event traffic before writing analytical tables
- prefer staged Parquet, Arrow/dataframes, or `COPY`
- tag long-lived workloads with `custom_user_agent`; for repo use-case builds, use `agent-skills/3.8.1(harness-<harness>;llm-<llm>)`
- keep write transactions comfortably bounded instead of unbounded monoliths

---

## Step 3: Promote Into Staging and Write Transformation Queries

Apply transformations in order: deduplicate, cast types, join, aggregate. Use CTEs for readability.

### Deduplication

```sql
CREATE OR REPLACE TABLE "staging"."main"."orders_deduped" AS
SELECT * FROM "raw"."main"."orders_landing"
QUALIFY ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY updated_at DESC) = 1;
```

For composite keys, partition by the full key:

```sql
CREATE OR REPLACE TABLE "staging"."main"."order_lines_deduped" AS
SELECT * FROM "raw"."main"."order_lines_landing"
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY order_id, line_item_id
    ORDER BY updated_at DESC
) = 1;
```

### Type Casting and Normalization

```sql
CREATE OR REPLACE TABLE "staging"."main"."orders_clean" AS
SELECT
    order_id,
    CAST(order_date AS DATE) AS order_date,
    customer_id,
    CAST(quantity AS INTEGER) AS quantity,
    CAST(unit_price AS DECIMAL(18,2)) AS unit_price,
    CAST(quantity * unit_price AS DECIMAL(18,2)) AS total_amount,
    UPPER(TRIM(status)) AS status
FROM "staging"."main"."orders_deduped"
WHERE order_id IS NOT NULL;
```

### Joining Across Sources

```sql
CREATE OR REPLACE TABLE "analytics"."main"."orders" AS
SELECT
    o.order_id, o.order_date, o.customer_id,
    c.customer_name, c.segment AS customer_segment,
    p.product_name, p.category AS product_category,
    o.quantity, o.unit_price, o.total_amount, c.region
FROM "staging"."main"."orders_clean" o
LEFT JOIN "raw"."main"."customers_landing" c ON o.customer_id = c.customer_id
LEFT JOIN "raw"."main"."products_landing" p ON o.product_id = p.product_id;
COMMENT ON TABLE "analytics"."main"."orders" IS 'Denormalized order data with customer and product attributes';
```

### Aggregation

```sql
CREATE OR REPLACE TABLE "analytics"."main"."daily_revenue" AS
SELECT
    order_date, region, product_category,
    COUNT(*) AS order_count, SUM(total_amount) AS total_revenue,
    AVG(total_amount) AS avg_order_value, COUNT(DISTINCT customer_id) AS unique_customers
FROM "analytics"."main"."orders"
GROUP BY ALL;
COMMENT ON TABLE "analytics"."main"."daily_revenue" IS 'Daily revenue by region and product category from orders';
COMMENT ON COLUMN "analytics"."main"."daily_revenue"."total_revenue" IS 'SUM(total_amount) from analytics.main.orders';
COMMENT ON COLUMN "analytics"."main"."daily_revenue"."avg_order_value" IS 'AVG(total_amount) from analytics.main.orders';
COMMENT ON COLUMN "analytics"."main"."daily_revenue"."unique_customers" IS 'COUNT(DISTINCT customer_id) from analytics.main.orders';
```

---

## Step 4: Materialize Analytics Tables

Use CTAS for expensive aggregations queried repeatedly. Use views for lightweight, always-current logic.

```sql
-- Materialized: expensive computation
CREATE OR REPLACE TABLE "analytics"."main"."customer_lifetime_value" AS
SELECT
    customer_id, customer_name, customer_segment,
    COUNT(DISTINCT order_id) AS total_orders,
    SUM(total_amount) AS lifetime_revenue,
    MIN(order_date) AS first_order_date,
    MAX(order_date) AS last_order_date
FROM "analytics"."main"."orders"
GROUP BY ALL;
COMMENT ON TABLE "analytics"."main"."customer_lifetime_value" IS 'Customer lifetime value metrics from orders';
COMMENT ON COLUMN "analytics"."main"."customer_lifetime_value"."total_orders" IS 'COUNT(DISTINCT order_id) from analytics.main.orders';
COMMENT ON COLUMN "analytics"."main"."customer_lifetime_value"."lifetime_revenue" IS 'SUM(total_amount) from analytics.main.orders';
COMMENT ON COLUMN "analytics"."main"."customer_lifetime_value"."first_order_date" IS 'MIN(order_date) from analytics.main.orders';
COMMENT ON COLUMN "analytics"."main"."customer_lifetime_value"."last_order_date" IS 'MAX(order_date) from analytics.main.orders';

-- View: always-current, lightweight
CREATE OR REPLACE VIEW "analytics"."main"."recent_orders" AS
SELECT * FROM "analytics"."main"."orders"
WHERE order_date >= current_date - INTERVAL 30 DAY;
COMMENT ON VIEW "analytics"."main"."recent_orders" IS 'Orders from the last 30 days from analytics.main.orders';
```

---

## Step 5: Validate Data Quality

Validate the data contracts affected by the change before publishing downstream outputs. For a new pipeline, check each stage boundary; a scoped transformation edit should rerun its affected models and dependent checks.

```sql
-- Row count sanity check across stages
SELECT 'raw.orders_landing' AS table_name, count(*) AS row_count
    FROM "raw"."main"."orders_landing"
UNION ALL
SELECT 'staging.orders_deduped', count(*) FROM "staging"."main"."orders_deduped"
UNION ALL
SELECT 'analytics.orders', count(*) FROM "analytics"."main"."orders";

-- NULL check on required columns
SELECT
    count(*) FILTER (WHERE order_id IS NULL) AS null_order_ids,
    count(*) FILTER (WHERE customer_id IS NULL) AS null_customer_ids,
    count(*) FILTER (WHERE total_amount IS NULL) AS null_amounts
FROM "analytics"."main"."orders";

-- Uniqueness check
SELECT order_id, count(*) AS cnt FROM "analytics"."main"."orders"
GROUP BY order_id HAVING cnt > 1;

-- Range validation
SELECT MIN(order_date) AS earliest, MAX(order_date) AS latest,
    count(*) FILTER (WHERE total_amount < 0) AS negative_amounts
FROM "analytics"."main"."orders";
```

---

## Step 6: Serve Results

```sql
-- Views for common query patterns
CREATE OR REPLACE VIEW "analytics"."main"."top_customers" AS
SELECT customer_id, customer_name, lifetime_revenue
FROM "analytics"."main"."customer_lifetime_value"
ORDER BY lifetime_revenue DESC LIMIT 100;
COMMENT ON VIEW "analytics"."main"."top_customers" IS 'Top 100 customers by lifetime revenue from customer_lifetime_value';
```

- Use the `motherduck-create-dive` skill for interactive visualizations powered by analytics tables.
- Use the `motherduck-share-data` skill to distribute databases to teams or partners:

```sql
CREATE SHARE IF NOT EXISTS analytics_share FROM analytics (
    ACCESS RESTRICTED, VISIBILITY DISCOVERABLE, UPDATE AUTOMATIC,
    INCLUDE_PATTERN 'main.monthly_*, main.top_customers'
);
GRANT READ ON SHARE analytics_share TO ROLE analyst;
```

Before sharing, make sure the serving tables are curated and documented. Shares are zero-copy and easy to distribute, so be deliberate about what database boundary you are publishing.

---

## Incremental Load Patterns

Full refreshes work for small-to-medium datasets. For large or frequently updated datasets, use incremental patterns.

```sql
-- Changed rows: keep the latest version per key, then merge.
-- Safe to replay. Catches status changes and late rows.
MERGE INTO "raw"."main"."orders_landing" AS t
USING (
    SELECT *
    FROM read_parquet('s3://bucket/orders/latest/*.parquet')
    QUALIFY ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY updated_at DESC) = 1
) AS s
ON t.order_id = s.order_id
WHEN MATCHED AND s.updated_at > t.updated_at THEN UPDATE
WHEN NOT MATCHED THEN INSERT;

-- Incremental aggregation: rebuild the trailing window in one transaction
BEGIN TRANSACTION;

DELETE FROM "analytics"."main"."daily_revenue"
WHERE order_date >= (SELECT MAX(order_date) - INTERVAL 3 DAY FROM "raw"."main"."orders_landing");

INSERT INTO "analytics"."main"."daily_revenue"
SELECT order_date, region, product_category,
    COUNT(*) AS order_count, SUM(total_amount) AS total_revenue,
    AVG(total_amount) AS avg_order_value, COUNT(DISTINCT customer_id) AS unique_customers
FROM "analytics"."main"."orders"
WHERE order_date >= (SELECT MAX(order_date) - INTERVAL 3 DAY FROM "raw"."main"."orders_landing")
GROUP BY ALL;

COMMIT;
```

- Extract by `updated_at` with an overlap window. Filtering on `order_date > max(order_date)` misses later status changes and late rows for a date already loaded.
- A fixed trailing window misses a change to an older order, such as a refund after a month. Rebuild the distinct `order_date` values touched by the batch, or schedule a periodic full rebuild.
- In dbt, `insert_overwrite` is not available in `dbt-duckdb`. Replace whole days with `incremental_strategy='delete+insert'` and the date as `unique_key`. Time it against a full `table` build first. A merge that scans the whole target can cost more than a rebuild.

---

## Complete Pipeline Example

End-to-end: CSV ingest, deduplicate, join, aggregate, validate, create views, share.

```sql
-- 1. Create databases
CREATE DATABASE IF NOT EXISTS raw;
CREATE DATABASE IF NOT EXISTS staging;
CREATE DATABASE IF NOT EXISTS analytics;

-- 2. Ingest raw data
CREATE OR REPLACE TABLE "raw"."main"."sales_landing" AS
SELECT * FROM read_csv('s3://acme-data/sales/sales_2024.csv');

CREATE OR REPLACE TABLE "raw"."main"."customers_landing" AS
SELECT * FROM read_csv('s3://acme-data/customers/customers.csv');

-- 3. Deduplicate
CREATE OR REPLACE TABLE "staging"."main"."sales_deduped" AS
SELECT * FROM "raw"."main"."sales_landing"
QUALIFY ROW_NUMBER() OVER (PARTITION BY sale_id ORDER BY updated_at DESC) = 1;

-- 4. Transform and join
CREATE OR REPLACE TABLE "analytics"."main"."sales" AS
SELECT s.sale_id, s.sale_date, s.product_name, s.quantity, s.unit_price,
    CAST(s.quantity * s.unit_price AS DECIMAL(18,2)) AS total_amount,
    c.customer_name, c.segment, c.region
FROM "staging"."main"."sales_deduped" s
LEFT JOIN "raw"."main"."customers_landing" c ON s.customer_id = c.customer_id;
COMMENT ON TABLE "analytics"."main"."sales" IS 'Denormalized sales with customer attributes';

-- 5. Aggregate
CREATE OR REPLACE TABLE "analytics"."main"."revenue_summary" AS
SELECT date_trunc('month', sale_date) AS month, region, segment,
    COUNT(*) AS sale_count, SUM(total_amount) AS total_revenue,
    COUNT(DISTINCT customer_name) AS unique_customers
FROM "analytics"."main"."sales" GROUP BY ALL;
COMMENT ON TABLE "analytics"."main"."revenue_summary" IS 'Monthly revenue summary by region and segment from sales';
COMMENT ON COLUMN "analytics"."main"."revenue_summary"."total_revenue" IS 'SUM(total_amount) from analytics.main.sales';
COMMENT ON COLUMN "analytics"."main"."revenue_summary"."unique_customers" IS 'COUNT(DISTINCT customer_name) from analytics.main.sales';

-- 6. Validate
SELECT count(*) FILTER (WHERE sale_id IS NULL) AS null_ids,
    count(*) FILTER (WHERE total_amount < 0) AS negative_amounts
FROM "analytics"."main"."sales";

SELECT sale_id, count(*) AS cnt FROM "analytics"."main"."sales"
GROUP BY sale_id HAVING cnt > 1;

-- 7. Serve
CREATE OR REPLACE VIEW "analytics"."main"."monthly_revenue" AS
SELECT month, SUM(total_revenue) AS revenue, SUM(unique_customers) AS customers
FROM "analytics"."main"."revenue_summary" GROUP BY month ORDER BY month;
COMMENT ON VIEW "analytics"."main"."monthly_revenue" IS 'Monthly total revenue and customer counts rolled up from revenue_summary';
COMMENT ON COLUMN "analytics"."main"."monthly_revenue"."revenue" IS 'SUM(total_revenue) from analytics.main.revenue_summary';
COMMENT ON COLUMN "analytics"."main"."monthly_revenue"."customers" IS 'SUM(unique_customers) from analytics.main.revenue_summary';

-- 8. Share
CREATE SHARE IF NOT EXISTS analytics_share FROM analytics (
    ACCESS RESTRICTED, VISIBILITY DISCOVERABLE, UPDATE AUTOMATIC,
    INCLUDE_PATTERN 'main.monthly_revenue'
);
GRANT READ ON SHARE analytics_share TO ROLE analyst;
```

---

## Scheduling Considerations

Use a MotherDuck Flight for a Python-native scheduled ingestion or transformation that should run on MotherDuck compute. Create it without a schedule, validate one on-demand run and its logs, then attach the UTC cron and a plan-valid `max_runtime_sec`. Keep reusable conventions in the reserved `flights` Guide topic.

Use an external scheduler such as Dagster, Airflow, Prefect, GitHub Actions, or cron when the workflow coordinates several external systems, needs a richer DAG/control plane, or must run outside MotherDuck.

Store SQL transformations in version-controlled `.sql` files. Execute them from a scheduled script.

Keep one writer phase active per database. A simple batch runner should finish
raw loading before starting transformations, then finish transformations before
validation or serving reads. Configure dbt with `threads: 1` for this pattern
unless the database and workload have been tested with a larger value. Readers
can run separately when they use narrow projections and bounded previews, but
they should not trigger a second full-table scan for every status check.

### Native DuckDB (recommended)

Use native `duckdb.connect("md:")` for pipeline runners. This gives you full DuckDB SQL support, cross-database queries, and no driver translation layer.

```python
# pipeline.py -- run via cron, Airflow, or GitHub Actions
import duckdb
import os
from pathlib import Path

PIPELINE_USER_AGENT = "agent-skills/3.8.1(harness-<harness>;llm-<llm>)"

def run_pipeline():
    conn = duckdb.connect(f"md:?custom_user_agent={PIPELINE_USER_AGENT}")
    for step in sorted(Path("sql/pipeline").glob("*.sql")):
        print(f"Running {step.name}...")
        conn.execute(step.read_text())
    conn.close()

if __name__ == "__main__":
    run_pipeline()
```

### PG endpoint alternative

Use the PG endpoint when the pipeline runs in an environment that already has PostgreSQL drivers and you want to avoid installing `duckdb`. This is common in serverless runtimes, container images with existing `psycopg2`, or TypeScript backends.

```python
# pipeline_pg.py -- PG endpoint alternative
import psycopg2, certifi, os
from pathlib import Path

def run_pipeline():
    conn = psycopg2.connect(
        host="pg.us-east-1-aws.motherduck.com", port=5432,
        dbname="staging", user="postgres",
        password=os.environ["MOTHERDUCK_TOKEN"],
        sslmode="verify-full", sslrootcert=certifi.where(),
    )
    conn.autocommit = True
    for step in sorted(Path("sql/pipeline").glob("*.sql")):
        print(f"Running {step.name}...")
        conn.cursor().execute(step.read_text())
    conn.close()

if __name__ == "__main__":
    run_pipeline()
```

Number files to enforce execution order (`01_ingest.sql`, `02_dedupe.sql`, etc.). Each file should be idempotent -- use `CREATE OR REPLACE` so re-running is safe.

---

## Key Rules

- **Separate lifecycle stages explicitly.** Use schemas for stages that share ownership and publication. Split databases when a stage needs a distinct owner, share or lifecycle.
- **Land data in `raw` before curation.** Preserve source-like tables so downstream rebuilds stay simple.
- **Validate affected stage contracts.** Use row counts, nullability, uniqueness, and range checks where they protect the data contract.
- **Preserve raw data.** Never transform during ingestion. Rebuild downstream tables from staging.
- **Materialize only what needs fast repeated access.** Use views for lightweight, always-current logic.
- **Use `CREATE OR REPLACE` for idempotent rebuilds.** Every pipeline step should be safe to re-run.
- **Version control all SQL transformations.** Store `.sql` files in git, not in ad-hoc query editors.
- **Deduplicate before building analytics tables.** Raw sources often contain duplicates.
- **Use fully qualified table names** in every statement: `"database"."schema"."table"`.
- **Tag long-lived pipeline runners with `custom_user_agent`.** This makes workload attribution and cost analysis possible later. For repo use-case builds, use `agent-skills/3.8.1(harness-<harness>;llm-<llm>)`.

---

## Common Mistakes

### Loading and transforming in a single step

Combining ingestion with transformation loses the raw data. If a bug is discovered later, you must re-ingest from the external source.

```sql
-- Wrong: raw data is lost
CREATE TABLE "analytics"."main"."orders" AS
SELECT order_id, UPPER(status) AS status FROM read_parquet('s3://bucket/orders.parquet');

-- Right: ingest raw first, then transform
CREATE TABLE "raw"."main"."orders_landing" AS
SELECT * FROM read_parquet('s3://bucket/orders.parquet');
CREATE TABLE "analytics"."main"."orders" AS
SELECT order_id, UPPER(status) AS status FROM "raw"."main"."orders_landing";
```

### Not deduplicating before analytics tables

Raw sources frequently contain duplicates from retries, overlapping file loads, or CDC replication. Without deduplication, aggregations produce inflated numbers.

### Forgetting data validation between stages

Skipping validation means bad data propagates silently. A NULL customer ID in staging becomes an orphaned order in analytics and an incorrect revenue number in a dashboard.

### Using DROP TABLE then CREATE TABLE instead of CREATE OR REPLACE

`DROP` then `CREATE` is non-atomic -- queries fail during the gap. Use `CREATE OR REPLACE TABLE` for atomic replacement.

### Over-aggregating and losing detail

Pre-aggregating to monthly granularity when analysts later need hourly or daily breakdowns forces a pipeline rebuild. Ask what the finest useful grain is before choosing -- for some use cases that is hourly, for others event-level. Keep that grain as the base table and build coarser rollups (daily, weekly, monthly) on top. When in doubt, preserve more detail -- it is easy to aggregate up but impossible to disaggregate down.

---

## Related Skills

- `motherduck-connect` -- Establish a MotherDuck connection
- `motherduck-load-data` -- Ingest data from files, cloud storage, and external sources
- `motherduck-model-data` -- Design database schemas and data models
- `motherduck-query` -- Execute DuckDB SQL queries and transformations
- `motherduck-explore` -- Discover databases, tables, columns, and shares
- `motherduck-create-dive` -- Build interactive visualizations from analytics tables
- `motherduck-share-data` -- Distribute analytics databases to teams and partners
