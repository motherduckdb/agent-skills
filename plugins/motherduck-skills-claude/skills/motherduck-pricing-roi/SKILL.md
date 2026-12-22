---
name: motherduck-pricing-roi
description: Estimate MotherDuck costs and ROI, attribute Flight hours, Duckling and AI usage, and size read-scaling pools against a budget.
argument-hint: [workload-or-pricing-question]
license: MIT
---

# Pricing and ROI

## Source Of Truth

- Always verify current numbers, plan limits, and feature entitlements against the live public pricing page before answering.
- If the MotherDuck MCP `ask_docs_question` feature is available, use it first for pricing-related documentation lookups.
- Use the live pricing, Hypertenancy, and Trust & Security pages for exact commercial framing.

## Default Posture

- For billed Duckling usage, start from `MD_INFORMATION_SCHEMA.COMPUTE_USAGE` (hourly uptime, Duckling size and multiplier, and query counts per user or service account); `UPTIME_SECONDS * DUCKLING_SIZE_MULTIPLIER / 3600` approximates billed hours for every size except Pulse, which bills per query. `MD_INFORMATION_SCHEMA.AGENT_USAGE` gives Agent Chat AI Units by `session_id` and `run_seq` for `surface = 'chat'`. Both are Business-plan views for users who can read query history; the **Settings → Usage** page charts the same compute usage with CSV export.
- For Flight runner time check `DESCRIBE MD_INFORMATION_SCHEMA.FLIGHT_USAGE` and query-history access. In the per-run schema, sum `flight_hours` by Flight and size. Extract the run UUID from query history tags and aggregate by `run_id` before joining. Count Duckling SQL separately. See `references/PRICING_ROI_PLAYBOOK.md` for the query and coverage checks.
- To find what drives spend, group `md_information_schema.query_history` by `user_agent` (workload tags from `custom_user_agent`; look for the `md-flights(<flight_id>` tag on Flight queries), user or service account, and `instance_type`; the Duckling Overview shows the same in the UI. Recommend tagging untagged workloads.
- Do not hardcode pricing numbers unless you have verified them in the current turn.
- Look for idle uptime before resizing. Standard and larger Ducklings bill wall-clock time including cooldown, which is at least one minute, so a health check, BI refresh or poller that queries every minute can keep one running all day. Compare `COMPUTE_USAGE` uptime with `QUERY_HISTORY` execution time per Duckling. Then slow or remove the poller, test health without a query, move light frequent reads to per-query Pulse, or end batch jobs with `SHUTDOWN`.
- MotherDuck has no spend cap, per-query cost limit or built-in spend alert. Propose a scheduled usage check instead of promising one.
- A read-scaling pool limit caps replicas. Spending depends on usage. Compare actual uptime including cooldown across accounts, or per-query Pulse usage, at equal demand and freshness. Cap application concurrency and retries first. Increase the pool only if measured queue time and p95 latency justify the extra cost.
- When quoting numbers, include the verification date and the public source you checked.
- For estimates and comparisons, separate storage, compute, and operational overhead. A narrow price lookup needs only the relevant verified rate and conditions.
- Map workload shape to cost shape before comparing vendors or plans.
- Treat many pricing questions as risk, predictability, or procurement questions rather than purely technical ones.
- Verify plan-sensitive entitlements such as Flight sizes and scheduling/runtime limits, custom roles, table-level security, secure views, regions, and embedded features in the current turn; do not infer them from an older release note.
- Price Flights and AI functions as their own lines. Flights bill per run-hour by size (`F4`, `F16`, `F32`), and the SQL a Flight sends is Duckling compute. AI functions bill in AI Units under the AI session cap: `prompt_jev()` meters input tokens only and is usually the cheapest way to classify at scale; `prompt()` cost depends on the model and `reasoning_effort` (default `'none'`).
- Region drives rates: AWS and Azure regions sit in pricing tiers (Azure `eastus` is Tier 1, `uksouth` Tier 2) that set compute, Flight, and storage rates. An organization's cloud and region are fixed at creation.
- For procurement through AWS, MotherDuck is available on AWS Marketplace by Private Offer for consolidated AWS billing.

## Workflow

1. Identify the workload shape, team size, and comparison baseline.
2. Determine whether the real concern is raw spend, predictability, procurement, or operational overhead.
3. Map the workload to MotherDuck cost buckets and plan posture.
4. Frame ROI in terms of systems replaced, complexity removed, and faster delivery.
5. Call out what still needs live pricing-page or sales confirmation.

## References

Read only the reference sections needed for the current task.

- Read `references/PRICING_ROI_PLAYBOOK.md` for workload-to-cost mapping, publicly safe talking points, ROI framing, and what not to promise

## Related Skills

Load related skills only for missing capabilities; reuse established context.

- `motherduck-connect` when the pricing discussion depends on connection-path choices
- `motherduck-security-governance` when compliance, residency, or commercial controls affect ROI
- `motherduck-build-cfa-app` and `motherduck-build-dashboard` when the economics depend on the application architecture
