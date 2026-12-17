# Pricing and ROI Playbook

Reference for framing MotherDuck pricing, workload cost drivers, and ROI discussions without overpromising or hardcoding stale commercial details.

## Contents

| Section | Covers |
|---|---|
| SQL-First Cost Attribution Posture | custom_user_agent tagging, service accounts, QUERY_HISTORY |
| How To Answer / Cost Framing Checklist | Workload shape, comparison baseline, real concern |
| Best Practice for Compute Attribution | Tagging convention plus inspection SQL |
| Service Accounts as Billing Boundaries | Duckling boundaries, per-customer attribution SQL |
| Billed Usage Views | COMPUTE_USAGE, AGENT_USAGE, FLIGHT_USAGE, Usage page |
| Internal Chargeback and Customer Billing | Workload vs tenant chargeback models |
| Storage and Lifecycle Visibility | STORAGE_INFO and retention-driven cost |
| Public Pricing Structure / Compute Realities | Plans, instance types, cooldown, SHUTDOWN |
| Flights, AI Functions, and Procurement | Flight sizes, AI Units, AWS Marketplace |
| Workload-to-Cost Mapping | Instance-type heuristics |
| ROI Questions and Guidance | What MotherDuck replaces or simplifies |
| Plan-Aware Talking Points | Publicly positioned plan differences |
| What Not To Do | Promises and numbers to avoid |

## When To Use

- The user asks about pricing, spend, invoices, budget caps, or plan fit.
- The user is comparing MotherDuck with another warehouse or lakehouse from a cost perspective.
- The user wants a pilot or rollout framed in ROI terms.

## SQL-First Cost Attribution Posture

- Connect pricing to workload shape, isolation boundaries, and compute ownership, not to programming language.
- Use `custom_user_agent` to tag the workload, pipeline, tenant, or internal service that issued the queries.
- Use service accounts deliberately when you need a stable billing and attribution boundary.
- Use SQL over `MD_INFORMATION_SCHEMA.QUERY_HISTORY` and storage views for internal reporting or chargeback.

## How To Answer

Work through these questions in order:

1. What workload shape is being priced?
2. What team size or consumption pattern matters?
3. What alternative is the user comparing against?
4. Is the real concern raw cost, procurement risk, or operational overhead?

## Cost Framing Checklist

- Separate storage, compute, and operational complexity.
- Identify whether the workload is exploratory, BI-style, app-serving, or pipeline-heavy.
- Call out architecture choices that change cost shape:
  - PG endpoint vs native DuckDB API
  - single shared database vs per-customer isolation
  - Dive/dashboard serving vs exported results
  - native MotherDuck storage vs DuckLake
- Explain what the user can validate with a small pilot before making a larger commitment.

## Best Practice for Compute Attribution

MotherDuck's public docs explicitly support tagging workloads with `custom_user_agent` and then grouping query activity in `MD_INFORMATION_SCHEMA.QUERY_HISTORY`.

Use this when the team needs to answer:

- which workflow caused this spend
- which pipeline or integration is responsible for the bill
- which tenant or customer should receive internal chargeback
- whether a cost spike came from BI, ingestion, app-serving, or one-off analyst work

Important:

- verify `QUERY_HISTORY` availability, required role, and lifecycle status against current docs before relying on it
- this is an internal accounting pattern, not a native MotherDuck chargeback feature

### Tagging convention

MotherDuck docs recommend a convention like:

- `integration`
- `integration/version`
- `integration/version(workload,team)`
- `customerportal/version(tenant42,eucentral1)`

Keep the first metadata slot stable if you want to roll usage up by one workload or tenant label later.

### SQL to inspect tagged workload activity

```sql
WITH tagged_queries AS (
  SELECT
    start_time,
    end_time,
    user_name,
    instance_type,
    user_agent,
    regexp_extract(user_agent, '^(?:[^ ]+ ){2}(.+)$', 1) AS custom_tag
  FROM MD_INFORMATION_SCHEMA.QUERY_HISTORY
  WHERE regexp_matches(user_agent, '^(?:[^ ]+ ){2}.+$')
),
parsed AS (
  SELECT
    start_time,
    end_time,
    user_name,
    instance_type,
    custom_tag,
    regexp_extract(custom_tag, '^([^/( ]+)', 1) AS integration_name,
    nullif(split_part(regexp_extract(custom_tag, '\\(([^)]*)\\)', 1), ',', 1), '') AS workload_name
  FROM tagged_queries
)
SELECT
  integration_name,
  coalesce(workload_name, 'unlabeled') AS workload_name,
  user_name,
  instance_type,
  count(*) AS queries,
  sum(date_diff('second', start_time, end_time)) AS total_elapsed_seconds
FROM parsed
GROUP BY ALL
ORDER BY total_elapsed_seconds DESC;
```

Use this when the goal is to distinguish app-serving workloads from pipelines, dashboards, internal notebooks, or one specific tenant-facing integration.

## Service Accounts as Billing Boundaries

Service accounts matter for pricing and ROI because they are not just auth objects. In MotherDuck's hypertenancy model, each user or service account gets its own Duckling boundary. That makes service accounts a practical way to separate:

- production vs staging
- ingestion vs serving
- one customer vs another customer
- one internal team or workload class vs another

When a workload is run through a dedicated service account, that service account shows up as `QUERY_HISTORY.USER_NAME`. This gives the team a straightforward SQL handle for grouping usage by owner boundary.

This is also the cleanest pattern when the downstream application wants to map MotherDuck usage back to end customers. A per-customer or per-environment service account gives you a stable unit that can be joined to your own billing or account model outside MotherDuck.

### SQL to roll up usage by service account

```sql
SELECT
  user_name,
  instance_type,
  count(*) AS queries,
  sum(date_diff('second', start_time, end_time)) AS tracked_elapsed_seconds
FROM MD_INFORMATION_SCHEMA.QUERY_HISTORY
WHERE start_time >= date_trunc('month', now())
GROUP BY ALL
ORDER BY tracked_elapsed_seconds DESC;
```

This is the simplest starting point for understanding whether:

- one service account is driving most of the spend
- a specific environment needs a different Duckling size
- a customer-facing workload should be split into more isolated service accounts

## Billed Usage Views

Compare the same reader workload, region and duration at each pool cap. Record peak in-flight queries, p95 latency, errors, successful requests and freshness. Sum observed replica uptime including cooldown before applying size multipliers. For example, two Standard replicas active for 15 minutes each consume 30 replica-minutes. A configured cap of four alone tells you nothing about actual minutes. For Pulse use per-query billing. Divide spend by successful requests, including failed attempts in measured spend.

When joining usage to query history, aggregate first by Duckling and matching UTC hour. Joining one hourly uptime row to every query multiplies spend. Keep a separate bucket for idle hours without queries.

`QUERY_HISTORY` explains which queries ran; `COMPUTE_USAGE` explains what was billed. It has one row per Duckling per UTC hour, attributed to the user or service account that owns the Duckling, and joins to `QUERY_HISTORY` on `DUCKLING_ID`.

```sql
SELECT
  user_name,
  duckling_size,
  is_read_scaling,
  round(sum(uptime_seconds * duckling_size_multiplier) / 3600, 2) AS approx_billed_hours,
  sum(queries) AS queries
FROM MD_INFORMATION_SCHEMA.COMPUTE_USAGE
WHERE start_time >= now() - INTERVAL 30 DAY
  AND duckling_size <> 'Pulse'
GROUP BY ALL
ORDER BY approx_billed_hours DESC;
```

- The hours formula holds for Standard, Jumbo, Mega, and Giga, which bill on wall-clock uptime including cooldown. Pulse bills per query, so the query leaves Pulse rows out.
- Expect small differences from the invoice; uptime is capped at 3,600 seconds per row.
- Usage is per user or service account, not per database. Per-customer chargeback still needs a service account per customer.
- `MD_INFORMATION_SCHEMA.AGENT_USAGE` has one row per run keyed by `session_id` and `run_seq`, with `ai_units` and `user_name`; filter `surface = 'chat'`.
- Both views are on the Business plan (including trials) for users who can read query history. The **Settings → Usage** page charts compute usage by Duckling size and Duckling with CSV export, and the Duckling Overview adds last-hour, last-6-hours, and custom ranges.

For a spend alert, monitor Duckling compute, Flight runtime and AI usage separately. MotherDuck does not enforce a general spend cap. Use a scheduled check and your approved notification channel, with credentials in Flight secrets. See [monitoring and alerts](https://motherduck.com/docs/about-motherduck/billing/monitor-ducklings-and-set-up-alerts/).

### Flight runner hours

Check `DESCRIBE MD_INFORMATION_SCHEMA.FLIGHT_USAGE` for `run_id`, `start_time`, `end_time` and `flight_hours`. Schema discovery can succeed even when a read is denied. Verify query-history permission and data coverage. If unavailable, use billing records or label a run-history estimate. An empty view alone cannot confirm zero usage.

For the per-run schema, group completed runs by start time in the reporting time zone. This example uses the session month and assigns each run's entire usage to its start month.

```sql
SELECT flight_id, flight_size, count(*) AS runs, sum(flight_hours) AS runner_hours
FROM MD_INFORMATION_SCHEMA.FLIGHT_USAGE
WHERE start_time >= date_trunc('month', now())
  AND start_time < now() AND end_time IS NOT NULL
GROUP BY flight_id, flight_size
ORDER BY runner_hours DESC;
```

Use the size and region rate for runner hours. SQL sent to a Duckling consumes separate compute. To add query diagnostics, first group query history by the run UUID in its Flight client tag, then join one row per `run_id` to the usage rows. Keep runs without queries. Leave queries whose tag lacks a run UUID unassigned at run level. A raw join repeats runner hours once per query.

## Internal Chargeback and Customer Billing

The public docs support two useful patterns:

1. Tag workloads with `custom_user_agent` to distinguish pipelines, dashboards, internal tools, or individual tenants.
2. Use service accounts to create a stronger compute and ownership boundary when you need clearer attribution.

That leads to two common internal models:

- **Workload chargeback**: allocate cost across pipelines, BI, dashboards, and application-serving surfaces
- **Tenant or customer chargeback**: allocate cost to a customer-facing service account or a tagged tenant workload

### SQL to estimate tracked usage share by workload

```sql
WITH tagged_queries AS (
  SELECT
    start_time,
    end_time,
    regexp_extract(user_agent, '^(?:[^ ]+ ){2}(.+)$', 1) AS custom_tag
  FROM MD_INFORMATION_SCHEMA.QUERY_HISTORY
  WHERE start_time >= date_trunc('month', now())
    AND regexp_matches(user_agent, '^(?:[^ ]+ ){2}.+$')
),
workload_usage AS (
  SELECT
    coalesce(
      nullif(split_part(regexp_extract(custom_tag, '\\(([^)]*)\\)', 1), ',', 1), ''),
      regexp_extract(custom_tag, '^([^/( ]+)', 1)
    ) AS workload_name,
    sum(date_diff('second', start_time, end_time)) AS elapsed_seconds
  FROM tagged_queries
  GROUP BY 1
),
totals AS (
  SELECT sum(elapsed_seconds) AS total_elapsed_seconds
  FROM workload_usage
)
SELECT
  workload_name,
  elapsed_seconds,
  elapsed_seconds::double / nullif(total_elapsed_seconds, 0) AS tracked_usage_share
FROM workload_usage, totals
ORDER BY tracked_usage_share DESC;
```

Apply the resulting share to an external invoice only as an internal accounting convention. Do not present this as MotherDuck's official billing breakdown.

## Storage and Lifecycle Visibility

For storage-driven pricing discussions, use the storage lifecycle views rather than only looking at current visible table size.

```sql
SELECT
  user_name,
  database_name,
  active_bytes,
  historical_bytes,
  retained_for_clone_bytes,
  failsafe_bytes
FROM MD_INFORMATION_SCHEMA.STORAGE_INFO
ORDER BY active_bytes DESC;
```

This is especially important when the user is confused by:

- historical retention costs
- clone- or share-related retained bytes
- why deleted data is not immediately absent from billing

## Public Pricing Structure To Reference

Use the live pricing page to identify the current plan names, instance classes, read-scaling options, retention, query-history access, and commercial features. Do not carry labels, entitlements, or numbers forward from this reference; quote them only after verification in the current turn.

## Compute and Storage Realities To Call Out

- Map the current entry-level and capacity options to the workload shape only after verifying their billing model and limits.
- Standard, Jumbo, Mega, and Giga are wall-clock metered instance types with cooldown behavior. Their cooldown periods are configurable from 1 minute to 24 hours; Pulse does not accept `cooldown_seconds`.
- For batch or CI/CD workloads, `SHUTDOWN` can skip idle cooldown after work completes, while `SHUTDOWN TERMINATE` force-stops running work. Both still have the documented minimum billing period.
- Storage billing is for compressed MotherDuck-managed storage plus retained recoverability windows, not just the current visible table size.
- Shares are zero-copy and do not add storage cost by themselves.
- Data kept in the customer's own object store for DuckLake or BYOB-style patterns is not billed as MotherDuck-managed storage.

## Flights, AI Functions, and Procurement

- **Flights:** billed per hour of run time at a rate set by size and region tier. Size names track memory (`F4` 4 GB, `F16` 16 GB, `F32` 32 GB); each plan has its own default size and set of allowed sizes, so check them in `get_flight_guide` or the pricing page. Lite orgs get a small free daily Flight allowance; on paid Lite, Flight usage draws from the same monthly compute allowance as Ducklings. The SQL a Flight sends over `md:` runs on a Duckling and belongs in the Duckling estimate, so a Flight that mostly orchestrates SQL should be sized `F4`.
- **AI functions:** `prompt()`, `embedding()`, and `prompt_jev()` share one AI Unit meter and the AI session cap that Admins set. `prompt_jev()` bills input tokens only (output is free) and batches text rows; `multiple_choice` and `batch_size := 1` cost several times more per row. `prompt()` cost varies widely by model, and raising `reasoning_effort` above `'none'` adds reasoning tokens. Estimate from a `LIMIT` sample and the current rows-per-AI-Unit figures in the pricing docs, and plan to materialize results so they are paid for once.
- **Attribution:** the Duckling Overview shows the client and `custom_user_agent` per query, which makes tagging visible to admins without SQL. Look for `md-flights(<flight_id>,run_id=<run uuid>)` in the `query_history.user_agent` tag. The shorter `md-flights(<flight_id>)` form identifies only the Flight. Query elapsed time is an allocation signal, not billed Duckling uptime.
- **Procurement:** AWS Marketplace Private Offers let a customer pay through its AWS bill and draw down AWS commitments. Treat terms as a sales conversation.

## How To Map Workload To Cost Shape

- Pulse:
  - lightweight, bursty, ad-hoc work
  - high-volume read-only workloads can also fit when the unit size is small enough
- Standard:
  - common warehouse work
  - routine loads, transforms, and engineering tasks
- Jumbo:
  - larger transformations, complex joins, heavier concurrent workloads
- Mega and Giga:
  - unusually heavy transformations or high-complexity workloads
- Read Scaling:
  - BI dashboards and read-only workloads with concurrency pressure

## ROI Questions That Matter

- What systems does MotherDuck replace or simplify?
- Does the team avoid maintaining a larger warehouse cluster or extra replicas?
- Does Hypertenancy reduce the need for custom isolation infrastructure?
- Do service accounts create a cleaner way to map compute spend back to workloads, teams, or customers?
- Does `pg_duckdb` avoid a full warehouse migration in phase one?
- Does read scaling let the team separate dashboard concurrency from write-heavy paths?
- Does DuckLake add value, or would it add unnecessary complexity compared with managed storage?

## ROI Guidance

Frame ROI with concrete categories:

- faster initial delivery
- lower operational overhead
- simpler app or dashboard architecture
- fewer systems to integrate and maintain
- faster internal or external access to analytics

## Plan-Aware Talking Points

Plan names, entitlements, and SLA figures change; verify against the live pricing page before quoting any of these in a durable answer.

- Verify which current plan covers production analytics, service accounts, read scaling, retention, query history, support, and SLA requirements.
- Verify ordinary-Dive and embedded-Dive entitlements separately.
- Verify which current commercial path covers custom terms, fixed-cost capacity, or private connectivity.
- Trust and compliance can matter to ROI because security review friction, support level, and procurement constraints affect total adoption cost.

## What Not To Do

- Do not invent custom discounts, annual terms, or enterprise commitments.
- Do not promise lower total cost than another system without workload evidence.
- Do not treat a pricing question as purely technical when it is really about predictability, procurement, or downside risk.
- Do not make up pricing numbers, savings claims, or contract terms.
