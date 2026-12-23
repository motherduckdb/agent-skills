# CFA Architecture Reference

Detailed architecture patterns, complete code examples, and scaling playbook for building customer-facing analytics applications on MotherDuck.

## Contents

- [Choose the Connection Posture First](#choose-the-connection-posture-first)
- [3-Tier Architecture Diagram](#3-tier-architecture-diagram)
- [Complete Python Backend Example (FastAPI + psycopg2)](#complete-python-backend-example-fastapi--psycopg2)
- [Node.js Backend Example (Express + pg)](#nodejs-backend-example-express--pg)
- [1.5-Tier Architecture with DuckDB-Wasm](#15-tier-architecture-with-duckdb-wasm)
- [Service Account Management](#service-account-management)
- [Scaling Playbook](#scaling-playbook)
- [Multi-Tenant Data Loading Patterns](#multi-tenant-data-loading-patterns)
- [Connection Pooling](#connection-pooling)
- [Monitoring and Observability](#monitoring-and-observability)
- [Troubleshooting](#troubleshooting)

---

## Choose the Connection Posture First

There are two valid backend shapes for customer-facing analytics on MotherDuck:

- **Thin-client / backend API**: the browser talks to your backend, and the backend talks to MotherDuck through the PG endpoint. This is the practical default for most product teams because it fits existing API stacks, auth middleware, and connection-pooling patterns.
- **Native DuckDB backend**: the backend already runs on `duckdb` or `@duckdb/node-api`, and uses MotherDuck through the native API. Use this when the service also needs local files, hybrid local/cloud execution, or direct DuckDB control.

This reference leads with the thin-client 3-tier pattern because it is the most common multi-tenant production shape. Keep the native backend path in play when the application is already DuckDB-native.

---

## 3-Tier Architecture Diagram

```text
Browser -> Authenticated API -> Tenant A reader -> restricted share A
                             -> Tenant B reader -> restricted share B
Ingestion -> Owner's read-write Duckling -> databases A and B
```

The API maps a verified identity to a reader that can only see its own data. A single writer can load both databases. A database boundary by itself cannot prevent the API from selecting the wrong credential.

---

## Complete Python Backend Example (FastAPI + psycopg2)

This example uses an existing signed tenant claim and a server-owned query. Configure your regional PG host, JWT issuer, audience and secrets through the backend environment. The two database names are aliases for shares already attached by the respective reader accounts. Use your product's verified identity middleware and authorization policy in production.

```python
"""
CFA Backend -- FastAPI + psycopg2
Routes authenticated customer requests to per-customer MotherDuck databases.

Install: pip install fastapi uvicorn psycopg2-binary certifi pyjwt
Run:     uvicorn cfa_backend:app --host 0.0.0.0 --port 8000
"""

import os
from contextlib import contextmanager
from typing import Any

import certifi
import psycopg2
from fastapi import FastAPI, HTTPException, Depends, Header
from pydantic import BaseModel
import jwt

app = FastAPI(title="CFA Analytics API")

# --- Configuration ---

# Customer registry: maps customer_id to database and Read Scaling token.
# In production, load this from a secrets manager (AWS Secrets Manager, Vault).
CUSTOMER_REGISTRY: dict[str, dict[str, str]] = {
    "acme": {
        "database": "customer_acme",
        "read_token": os.environ["ACME_READ_TOKEN"],
    },
    "globex": {
        "database": "customer_globex",
        "read_token": os.environ["GLOBEX_READ_TOKEN"],
    },
}

JWT_SECRET = os.environ["JWT_SECRET"]
JWT_ISSUER = os.environ["JWT_ISSUER"]
JWT_AUDIENCE = os.environ["JWT_AUDIENCE"]
MD_HOST = os.environ["MOTHERDUCK_PG_HOST"]
MD_PORT = 5432
EVENTS_SQL = """
    SELECT event_type, count(*) AS events
    FROM "main"."analytics_events"
    WHERE event_timestamp >= current_timestamp - INTERVAL 30 DAY
    GROUP BY event_type ORDER BY events DESC, event_type LIMIT %s
"""


def get_customer_id(authorization: str = Header(...)) -> str:
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(status_code=401, detail="Invalid token")
    try:
        payload = jwt.decode(
            token, JWT_SECRET, algorithms=["HS256"], issuer=JWT_ISSUER,
            audience=JWT_AUDIENCE, options={"require": ["exp", "customer_id"]},
        )
        customer_id = payload["customer_id"]
        if not isinstance(customer_id, str):
            raise HTTPException(status_code=403, detail="Invalid customer")
        if customer_id not in CUSTOMER_REGISTRY:
            raise HTTPException(status_code=403, detail="Unknown customer")
        return customer_id
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")


# --- Database ---

@contextmanager
def get_connection(customer_id: str):
    """Get a psycopg2 connection to the customer's MotherDuck database."""
    customer = CUSTOMER_REGISTRY[customer_id]
    token = customer["read_token"]
    conn = psycopg2.connect(
        host=MD_HOST,
        port=MD_PORT,
        dbname=customer["database"],
        user="postgres",
        password=token,
        connect_timeout=10,
        sslmode="verify-full",
        sslrootcert=certifi.where(),
    )
    try:
        yield conn
    finally:
        conn.close()


class QueryRequest(BaseModel):
    model_config = {"extra": "forbid"}
    limit: int = 20


class QueryResponse(BaseModel):
    columns: list[str]
    rows: list[list[Any]]
    row_count: int


@app.post("/query", response_model=QueryResponse)
def run_query(
    request: QueryRequest,
    customer_id: str = Depends(get_customer_id),
):
    """Execute a read-only query against the customer's MotherDuck database."""
    if not 1 <= request.limit <= 100:
        raise HTTPException(status_code=400, detail="Limit must be 1 to 100")
    try:
        with get_connection(customer_id) as conn, conn.cursor() as cur:
            cur.execute(EVENTS_SQL, (request.limit,))
            columns = [desc[0] for desc in cur.description]
            rows = [list(row) for row in cur.fetchall()]
            return QueryResponse(columns=columns, rows=rows, row_count=len(rows))
    except psycopg2.Error:
        raise HTTPException(status_code=503, detail="Analytics unavailable") from None


@app.get("/health")
def health():
    return {"status": "ok"}
```

### Key design decisions in this example:

- **Read Scaling tokens** are used for the `/query` endpoint. Write tokens are reserved for data ingestion and data transformation.
- **Query selection** stays on the server. Clients can supply only a bounded result limit. SQL prefix checks cannot enforce access or bound compute.
- **Connections are not pooled.** For higher throughput, add connection pooling with `psycopg2.pool.ThreadedConnectionPool` or switch to `psycopg` (v3) with async support.
- **JWT authentication** maps each request to a `customer_id`. Replace with your product's auth system.

---

## Node.js Backend Example (Express + pg)

The same pattern as the Python example, implemented in Node.js. Install: `npm install express pg jsonwebtoken`

```javascript
import express from "express";
import pg from "pg";
import jwt from "jsonwebtoken";

const app = express();
app.use(express.json());

function required(name) {
  const value = process.env[name];
  if (!value) throw new Error("Missing " + name);
  return value;
}
const JWT_SECRET = required("JWT_SECRET");
const JWT_ISSUER = required("JWT_ISSUER");
const JWT_AUDIENCE = required("JWT_AUDIENCE");
const MD_HOST = required("MOTHERDUCK_PG_HOST");
const CUSTOMER_REGISTRY = {
  acme: {
    database: "customer_acme",
    readToken: required("ACME_READ_TOKEN"),
  },
  globex: {
    database: "customer_globex",
    readToken: required("GLOBEX_READ_TOKEN"),
  },
};

function authenticate(req, res, next) {
  try {
    const match = /^Bearer ([^ ]+)$/i.exec(req.headers.authorization || "");
    if (!match) return res.sendStatus(401);
    const payload = jwt.verify(match[1], JWT_SECRET, {
      algorithms: ["HS256"], issuer: JWT_ISSUER, audience: JWT_AUDIENCE,
    });
    if (typeof payload.exp !== "number") return res.sendStatus(401);
    if (typeof payload.customer_id !== "string" || !Object.hasOwn(CUSTOMER_REGISTRY, payload.customer_id))
      return res.status(403).json({ error: "Unknown customer" });
    req.customerId = payload.customer_id;
    next();
  } catch {
    return res.status(401).json({ error: "Invalid token" });
  }
}

app.post("/query", authenticate, async (req, res) => {
  if (!req.body || Array.isArray(req.body) || Object.keys(req.body).some(k => k !== "limit"))
    return res.status(400).json({ error: "Expected only a limit" });
  const limit = req.body.limit ?? 20;
  if (!Number.isInteger(limit) || limit < 1 || limit > 100)
    return res.status(400).json({ error: "Limit must be 1 to 100" });

  const customer = CUSTOMER_REGISTRY[req.customerId];
  const client = new pg.Client({
    host: MD_HOST,
    connectionTimeoutMillis: 10000,
    port: 5432,
    user: "postgres",
    password: customer.readToken,
    database: customer.database,
    ssl: { rejectUnauthorized: true },
  });

  try {
    await client.connect();
    const result = await client.query(`
      SELECT event_type, count(*) AS events
      FROM "main"."analytics_events"
      WHERE event_timestamp >= current_timestamp - INTERVAL 30 DAY
      GROUP BY event_type ORDER BY events DESC, event_type LIMIT $1
    `, [limit]);
    res.json({
      columns: result.fields.map((f) => f.name),
      rows: result.rows,
      row_count: result.rowCount,
    });
  } catch (err) {
    res.status(503).json({ error: "Analytics unavailable" });
  } finally {
    await client.end();
  }
});

app.listen(process.env.PORT || 8000);
```

For production, replace `new pg.Client()` with a per-customer `pg.Pool` for connection reuse.

---

## 1.5-Tier Architecture with DuckDB-Wasm

### When to Use

Use the 1.5-tier pattern only when ALL of these conditions are true:

- The dataset, transfer size, and memory use pass tests on representative target devices.
- The use case is a read-only dashboard (no writes from the browser).
- You do not need strict, server-enforced data isolation.
- You accept that the token is visible in the browser (lower security).

### How It Works

```
┌──────────────────────────────────────────────────┐
│                 BROWSER                           │
│                                                   │
│  ┌─────────────┐    ┌─────────────────────────┐  │
│  │ DuckDB-Wasm │───>│ MotherDuck (via md:)     │  │
│  │ (in-browser) │<───│ per-customer database    │  │
│  └─────────────┘    └─────────────────────────┘  │
│                                                   │
│  - Queries execute locally in the browser         │
│  - Data syncs from MotherDuck to Wasm instance    │
│  - Sub-millisecond latency for cached data        │
│  - No backend server needed                       │
└──────────────────────────────────────────────────┘
```

### Limitations and Tradeoffs

| Aspect | 1.5-Tier | 3-Tier |
|---|---|---|
| Latency | Ultra-low (local execution) | Low (network round-trip) |
| Data size per user | Device-tested browser bound | Backend-managed; still validate serving-query limits |
| Token security | Token visible in browser | Token stays on server |
| Data isolation | Relies on per-user tokens | Per-database structural isolation |
| Write support | Limited | Full |
| Backend required | No | Yes |
| Concurrency scaling | N/A (client-side) | Read Scaling replicas |

**Do not use 1.5-tier for production CFA with sensitive data.** The token is visible in the browser, and there is no server-side query validation layer.

---

## Service Account Management

### Creating Service Accounts

1. Go to **MotherDuck UI > Settings > Service Accounts**.
2. Click **Create Service Account**.
3. Name the account descriptively: `svc_<customer_slug>` (e.g., `svc_acme`).
4. Grant the reader a restricted share of that customer’s database and attach it once as the reader using a temporary read-write credential.
5. Inject the reader’s read-scaling token into the backend.

### Token Types and When to Use Each

| Token Type | Purpose | Use In CFA |
|---|---|---|
| **Read Scaling** | Distribute read queries across replicas | CFA query endpoint (primary use) |
| **Read/Write** | Full read and write access to the database | Backend data ingestion only |

**Rule: use Read Scaling tokens for CFA query endpoints when the workload is concurrent and read-heavy.** Read/Write tokens are for data pipelines that load data into customer databases and for other writer workflows.

### Token Rotation Strategy

Set an organization-defined expiration on every token. Generate and store the replacement before expiry, verify the application has switched, then revoke the old token. Automate this with the secrets manager's rotation feature. Revoke compromised tokens immediately rather than waiting for scheduled expiry.

---

## Scaling Playbook

Size by workload. Tenant count alone says little about simultaneous queries, memory or cost.

| Signal | First action | Evidence before scaling |
| --- | --- | --- |
| One slow query even at low traffic | Inspect its plan, bytes scanned and spills. Pre-aggregate repeated work. | Compare latency and cost on the same input before increasing size. |
| Queue time grows only under load | Bound requests, coalesce duplicates inside a tenant, then test one more reader replica. | Compare p95, throughput and billed usage at the same concurrency. |
| Pools exhaust across workers | Check leaks, waiting time, idle tenants and the sum of pool caps. | Limit total in-flight work and apply backpressure before opening connections. |
| A reader lacks the new batch | Compare writer and reader watermarks. Check share publication mode. | Wait for replication or publish the manual share. More replicas cannot fix stale data. |
| Heavy ingestion affects other tenants | Stagger jobs through the common writer and batch by target. | If saturation persists, size up or split selected databases under different writer accounts. |

---

## Multi-Tenant Data Loading Patterns

### Loading Data Per Customer

Use a separate ingestion process with the owner's credential. Keep the approved source and target together in a server-side registry. Run each complete refresh through one writer connection. Use a separate queue for independent owners.

```python
# The scheduler supplies a writer connection and trusted, complete extracts.
def refresh_customers(conn):
    targets = {
        "customer_acme": "s3://data-lake/acme/validated/*.parquet",
        "customer_globex": "s3://data-lake/globex/validated/*.parquet",
    }
    for database, source in targets.items():
        conn.execute(
            f'CREATE OR REPLACE TABLE "{database}"."main"."analytics_events" AS '
            'SELECT event_id, event_type, event_timestamp, user_id, properties, created_at '
            'FROM read_parquet(?)',
            [source],
        )
```

Record completion per target. Retry the failed batch using the same immutable input. Coordinate the scheduler with manual backfills to prevent an old run overwriting newer output.

### Handling Schema Evolution Across Customers

When the analytics schema changes, apply the change to every customer database. Use idempotent DDL patterns.

```sql
-- Add a new column to every customer's analytics_events table.
-- Run this against each customer database.

ALTER TABLE "main"."analytics_events"
    ADD COLUMN IF NOT EXISTS session_id VARCHAR;

-- If the column requires backfilling:
UPDATE "main"."analytics_events"
    SET session_id = 'unknown'
    WHERE session_id IS NULL;
```

Automate schema migrations by iterating over all customer databases, connecting as each database's owner, and executing the migration SQL. Wrap each customer's migration in a try/except to continue on failure and log which customers succeeded or failed.

### Data Loading Best Practices

- **Use `CREATE OR REPLACE TABLE ... AS SELECT` for full refreshes.** This is idempotent and atomic.
- **Use Parquet format for source data.** Parquet is columnar, compressed, and loads significantly faster than CSV.
- **Load only needed columns.** Select specific columns during load to reduce transfer and storage.
- **Verify freshness.** Compare a known batch marker on the owner and reader. Avoid issuing a snapshot after every load, because new writes can wait for it.
- **Pre-aggregate during load.** Measure latency and spend on the actual serving query.
- **Use the `motherduck-load-data` skill patterns** for format-specific options (CSV, JSON, Parquet, Delta Lake, Iceberg).

---

## Connection Pooling

Create reader pools lazily and evict idle entries. Key pools and caches by trusted tenant, identity, authorization context and credential generation. Never share sessions across different token contexts. Invalidate pools and caches after revocation or rotation.

Use `psycopg2.pool.ThreadedConnectionPool` or `pg.Pool` with a measured per-pool cap. Return checked-out connections in a `finally` block. Bound total in-flight queries across all application workers as well. A small per-tenant setting multiplied by many active tenants and processes can exceed the account budget.

---

## Monitoring and Observability

### Key Metrics

These illustrative thresholds need tuning against the product’s latency and cost targets.

| Metric | Target | Alert Threshold |
|---|---|---|
| Query latency p50 | <200ms | >500ms |
| Query latency p95 | <1s | >2s |
| Query latency p99 | <2s | >5s |
| Error rate | <0.1% | >1% |
| Connection pool utilization | <70% | >90% |

Log every CFA query with `customer_id`, `duration_ms`, `row_count`, and error details. Use structured logging (JSON) so metrics can be aggregated per customer.

---

## Troubleshooting

### Connection refused or timeout

- Verify the PG host and port for the organization’s region.
- Confirm SSL is enabled (`sslmode=verify-full`).
- Check that the token is valid and not expired.
- Verify the database name is correct and the service account has access.

### Query returns stale data after a write

- Read Scaling tokens route to replicas, which are eventually consistent.
- Check the published watermark first. For an urgent refresh, run `CREATE SNAPSHOT OF <db_name>` on the native writer after the load finishes.
- Run `REFRESH DATABASE <db_name>` on the reader connection to force a sync.

### High query latency

- Check if the customer's data needs pre-aggregation. Build summary tables during data loading.
- Verify the query uses column selection (not `SELECT *`).
- Test a higher replica cap only for measured contention and compare spend per successful query.
- Use `EXPLAIN` to inspect the query plan and identify bottlenecks.

### Connection pool exhaustion

- Check connection leaks and request queues before changing the pool limit.
- Reduce query execution time by pre-aggregating data.
- Add per-customer rate limiting to prevent runaway query volume.
- Account for the total connection and query budget across all backend instances.
