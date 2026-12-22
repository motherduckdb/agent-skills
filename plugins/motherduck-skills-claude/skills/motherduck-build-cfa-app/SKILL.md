---
name: motherduck-build-cfa-app
description: Build MotherDuck analytics into customer-facing applications with tenant isolation, backend routing, and serving APIs.
argument-hint: [app-or-tenant-scenario]
license: MIT
---

# Build a Customer-Facing Analytics App

## Start Here: Is a MotherDuck Server Active?

Use the active remote MotherDuck MCP server or local MotherDuck server to verify the relevant schema, grain and keys. Reuse scoped context. For business SQL, call `get_query_guide` when exposed and read only relevant Guides. Resolve ambiguous targets before writes. Without live access, plan from supplied schema and state what remains unverified.

## Default Serving Choices

- **3-tier CFA** is the default:
  - browser -> backend API -> MotherDuck
- Keep customer routing, connection selection, service-account usage, and embed-session creation on the backend.
- **Embedded Dives** are acceptable when:
  - the requirement is read-only
  - the product needs a live Dive surface shipped into an app
  - app-side policy and UX control are limited
  - a backend can create embed sessions and keep admin tokens server-side
- **DuckDB-Wasm** is acceptable only for small, browser-side, read-only workloads.
- Default per-tenant build (read hypertenancy): a writer service account owns one database per tenant; each tenant gets a reader service account, a restricted hidden share of its database granted to that reader, a temporary read-write setup credential used once to attach the share, and a read-scaling token the backend uses. See archetype 6 in `motherduck-security-governance` (`references/ACCESS_CONTROL_SETUPS.md`) and manage it with Terraform.
- **Single shared tenant_id filtering** is the fallback, not the recommendation. When tenants do share one database, enforce the filter in MotherDuck, not in app SQL: a secure view with `WHERE tenant_id = session_context('tenant')` on a share granted to one service account, and a per-tenant token context set server-side (the embed session's `context`, or `POST /v1/tokens/short-lived` with `{"token_type": "read_scaling", "context": {...}}`). The token's keys win over anything the client sets; set every key the views read (use `''` to lock a key) because unset keys fall back to the connection context, which whoever holds the token controls.
- A filtered Share exposes a curated table/view subset. Secure views on a Share add row filters, hidden columns, and masking keyed on the consumer's identity (`current_user` for a per-customer service account), which can serve a modest number of customers from one database. Keep a database per customer as the default when tenants need independent data lifecycles or contractual isolation. Databases owned by one writer share its compute.
- Set native `connection_timeout` and bound in-flight queries across all workers. Reuse pools only within the same account, tenant and policy context. Evict idle pools and invalidate them on revocation or credential change. Cap read-scaling replicas by measured p95, queue time and cost. Verify a fresh batch and denied cross-tenant access as actual readers.
- Embedded Dives are read-only and cannot run Flights; in-app actions go through the backend API. Share the Dive with the embed's target service account first (`GRANT READ ON DIVE`); new Dives are private.
- Validate `postMessage` origin, type and payload. Treat `initial_state` and viewer edits as JSON-serializable UI preferences. For a tenant switch, reauthorize on the backend and mint a new embed session scoped to that tenant. Verify that changing a client-side filter alone cannot expose another tenant. Keep navigation, export and persistence policy in the host app.

## Workflow

1. Inspect the available MotherDuck server or supplied schema context.
2. Read relevant Guides, explore the actual data model, and validate the governed definitions that will back the app.
3. Choose the serving pattern:
   - 3-tier app
   - embedded Dive
   - browser-only prototype
4. Design the isolation model:
   - per customer database
   - per workload or service-account boundary
5. Define the API contract with allowlisted metrics, dimensions, filters, and customer boundaries.
6. Choose the connection path and read-scaling posture.
7. Produce the implementation plan, API contract, and rollout sequence.

Match execution to the request: answer, review, or planning work returns the requested architecture artifacts; build or change work creates the requested in-scope files or services and validates them. Ask before destructive actions, external writes not already requested, or a material expansion of scope.

When this skill produces a native DuckDB (`md:`) connection, watermark it with `custom_user_agent=agent-skills/3.9.0(harness-<harness>;llm-<llm>)`. If metadata is missing, fall back to `harness-unknown` and `llm-unknown`.

## Output

For a full engagement, cover the following as relevant to the request:

- a recommended serving architecture
- the isolation model
- the connection strategy
- the first implementation slice
- the validation and rollout plan

For explicit JSON requests, return raw JSON in the requested schema. Use the [default JSON contract](references/EXECUTION_REFERENCE.md#structured-output) for a full plan when no schema was supplied.

## References

Read only the sections relevant to the task; these are guidance, not a mandatory itinerary.

- `references/CFA_IMPLEMENTATION_GUIDE.md` -- backend implementation, service accounts, routing, and read-scaling examples
- `references/CFA_ARCHITECTURE.md` -- architecture comparison, isolation model, and connection-path detail

## Examples

Read [the execution reference](references/EXECUTION_REFERENCE.md) only to run the bundled examples or reproduce their validation.

- [customer_routing_example.py](artifacts/customer_routing_example.py)
- [customer_routing_example.ts](artifacts/customer_routing_example.ts)

## Related Skills

Load related skills only for missing capabilities; reuse established context.

- `motherduck-connect` -- choose the correct PG endpoint or native DuckDB path
- `motherduck-explore` -- inspect the live database and schema before choosing an architecture
- `motherduck-model-data` -- design analytics-ready per-customer tables
- `motherduck-query` -- validate serving queries and latency-sensitive aggregations
- `motherduck-load-data` -- build ingestion paths for customer-facing data refresh
- `motherduck-rest-api` -- provision per-customer service accounts, tokens, and Dive embed sessions
- `motherduck-security-governance` -- review the isolation boundary and access model
