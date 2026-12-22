---
name: motherduck-build-dashboard
description: Build a MotherDuck dashboard as a Dive, choosing the analytical story, metrics, and section queries.
argument-hint: [dashboard-goal]
license: MIT
---

# Build an Analytics Dashboard

## Start Here: Is a MotherDuck Server Active?

Use the active remote MotherDuck MCP server or local MotherDuck server to verify the relevant schema, grain and keys. Reuse scoped context. For business SQL, call `get_query_guide` when exposed and read only relevant Guides. Resolve ambiguous targets before writes. Without live access, plan from supplied schema and state what remains unverified.

## Dashboard Defaults

- One story per dashboard.
- Start with a responsive KPI group, a primary chart, and supporting detail where it helps the decision. Add sections only when the question or data warrants them; these are defaults, not fixed chart quotas.
- Heavy shaping in SQL, not React.
- When the dashboard should trigger an action (approve, refresh, submit), add a write-back button that runs a Flight; see `motherduck-create-dive`.
- Viewers can ask follow-up questions through the Dive's AI Chat, so name sections and metrics in business terms.

## Workflow

1. Inspect the available MotherDuck server or supplied schema context.
2. Read relevant root/domain Guides, then explore the real schema and validate the governed metrics.
3. Pick the dashboard story.
4. Plan one bounded query per independent section. Share identical aggregates across visuals and defer hidden detail. Check concurrent requests per filter change, data freshness and totals against one trusted query.
5. For a new dashboard or layout change, use the design defaults and responsive references in `motherduck-create-dive`; preserve the existing design for a scoped SQL or text edit.
6. Compose the dashboard in a Dive. When MotherDuck MCP is available, call `get_dive_guide` before writing Dive code and before every `save_dive`, `update_dive`, or `edit_dive_content`.
7. When the request includes creating or updating the Dive, save only after responsive, theme, query-state, and data validation. Before `save_dive` or `update_dive`, follow the review step that `get_dive_guide` sets for your client: when it asks you to show the final source or preview and get the user's go-ahead, do that once, unless the user already said to save without review.
8. Read the saved Dive back. For team delivery verify the viewer can open it, read the correct data and run only authorized Flights. A Ready status grants no access. Leave work-in-progress as Draft; promote it to Ready only after the requested delivery is validated. Reuse Endorsed Dives before rebuilding an existing trusted answer.

Match execution to the request: answer, review, or planning work returns the requested dashboard artifacts; build or change work creates or updates the requested in-scope Dive and validates it. Ask before destructive replacement, unrelated external writes, or a material expansion of scope.

When this skill produces a native DuckDB (`md:`) connection, watermark it with `custom_user_agent=agent-skills/3.9.1(harness-<harness>;llm-<llm>)`. If metadata is missing, fall back to `harness-unknown` and `llm-unknown`.

## Output

For a full engagement, cover the following as relevant to the request:

- the dashboard story
- the section list
- the validated SQL for each section
- the Dive implementation plan
- the save/update path

For explicit JSON requests, return raw JSON in the requested schema. Use the [default JSON contract](references/EXECUTION_REFERENCE.md#structured-output) for a full plan when no schema was supplied.

## References

Read only the sections relevant to the task; these are guidance, not a mandatory itinerary.

- `references/DASHBOARD_IMPLEMENTATION_GUIDE.md` -- section-to-SQL mapping, TSX composition, and validation examples
- `references/DASHBOARD_PATTERNS.md` -- example dashboard compositions and reusable sections

## Examples

Read [the execution reference](references/EXECUTION_REFERENCE.md) only to run the bundled examples or reproduce their validation.

- [dashboard_story_example.py](artifacts/dashboard_story_example.py)
- [dashboard_story_example.ts](artifacts/dashboard_story_example.ts)

## Related Skills

Load related skills only for missing capabilities; reuse established context.

- `motherduck-explore` -- inspect the actual database before deciding the dashboard sections
- `motherduck-query` -- validate each dashboard query
- `motherduck-create-dive` -- useSQLQuery, design defaults, responsive layout, theming, preview/save, and visual QA
- `motherduck-duckdb-sql` -- resolve syntax and function questions
- `motherduck-deploy-blueprints` for deploy a managed dashboard and check its preview dependencies
