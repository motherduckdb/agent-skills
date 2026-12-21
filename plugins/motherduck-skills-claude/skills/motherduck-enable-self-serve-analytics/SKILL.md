---
name: motherduck-enable-self-serve-analytics
description: Roll out governed MotherDuck analytics to internal teams, choosing trusted datasets, access boundaries, and owners.
argument-hint: [team-or-rollout-scenario]
license: MIT
---

# Enable Self-Serve Analytics

## Start Here: Is a MotherDuck Server Active?

Use the active remote MotherDuck MCP server or local MotherDuck server to verify the relevant schema, grain and keys. Reuse scoped context. For business SQL, call `get_query_guide` when exposed and read only relevant Guides. Resolve ambiguous targets before writes. Without live access, plan from supplied schema and state what remains unverified.

## Rollout Defaults

- first audience first, not company-wide exposure
- curated dataset before broad access
- Dive or share boundary over raw table dumping
- standard ownership for metric changes
- lightweight metric definitions and owners before inviting more users
- a short root orientation Guide plus shallow domain Guides for definitions that agents cannot infer from schema
- team access as custom roles that inherit `explorer` or `builder`, with share grants to the role (archetypes 4 and 5 in `motherduck-security-governance`)
- restricted Shares granted to roles; use include patterns for table/view subsets and secure views (keyed on `current_email()` or `is_role_in_session()`) for per-team rows, hidden columns, or masked values, instead of one Share per audience
- Dives as the consumption surface, with the Dive's AI Chat (Agent Chat) for follow-up questions on a governed Dive; Admins can turn it off on the AI Features settings page
- check `read_dive` as the owner and test as a viewer. Verify Dive read, curated data access, Guide read and any Flight run grants separately. A broken chart alone never authorizes a whole-database share
- for teams that live in a BI tool or spreadsheet, point Sigma (public beta, read-only) at the PG endpoint with a read-scaling token, or use the MotherDuck for Excel add-in (preview), against the same curated shares
- roles, grants, and Shares managed as code with the Terraform provider once the rollout pattern is stable

## Workflow

1. Inspect the available MotherDuck server or supplied schema context.
2. Inspect the data model that internal teams would use.
3. Pick the first audience and first use case.
4. Publish one trusted dataset.
5. When Guide maintenance is in scope, create or update the relevant Guide with the metric owner, validated definition, join rules, and referenced objects.
6. Publish one Ready Dive or one restricted, role-granted Share.
7. Verify an allowed metric and a denied field or row as the target reader. Compare direct, inherited and organization grants. Bound simultaneous BI and agent queries and check reader freshness and uptime before expansion.
8. Expand only after the first workflow is stable.

Match execution to the request: answer, review, or planning work returns the requested rollout artifacts; build or change work creates the requested in-scope dataset, Dive, or share and validates it. Ask before broader access grants, destructive changes, or external writes not already authorized.

When this skill produces a native DuckDB (`md:`) connection, watermark it with `custom_user_agent=agent-skills/3.8.1(harness-<harness>;llm-<llm>)`. If metadata is missing, fall back to `harness-unknown` and `llm-unknown`.

## Output

For a full engagement, cover the following as relevant to the request:

- the first audience
- the first asset
- the governing dataset
- the ownership model
- the rollout guardrails

For explicit JSON requests, return raw JSON in the requested schema. Use the [default JSON contract](references/EXECUTION_REFERENCE.md#structured-output) for a full plan when no schema was supplied.

## References

Read only the sections relevant to the task; these are guidance, not a mandatory itinerary.

- `references/SELF_SERVE_ROLLOUT_GUIDE.md` -- curate-publish-expand sequence, Dive-versus-share choice, data freshness checks, scale guidance, and starter snippets

## Examples

Read [the execution reference](references/EXECUTION_REFERENCE.md) only to run the bundled examples or reproduce their validation.

- [self_serve_rollout_example.py](artifacts/self_serve_rollout_example.py)
- [self_serve_rollout_example.ts](artifacts/self_serve_rollout_example.ts)

## Related Skills

Load related skills only for missing capabilities; reuse established context.

- `motherduck-explore` -- inspect the real workspace before rollout
- `motherduck-query` -- validate KPI definitions
- `motherduck-model-data` -- publish curated analytical views or tables
- `motherduck-create-dive` -- build the first shareable answer surface
- `motherduck-manage-guides` -- preserve governed metric and join context for agents
- `motherduck-share-data` -- publish table/view subsets and role-granted access
- `motherduck-security-governance` -- design roles, grants, and secure-view policy
