---
name: motherduck-partner-delivery
description: Plan or implement MotherDuck agency and consultancy deployments, client isolation, handover and offboarding.
argument-hint: [client-delivery-scenario]
license: MIT
---

# Partner Delivery

## Start Here: Is a MotherDuck Server Active?

Use the active remote MotherDuck MCP server or local MotherDuck server to verify the relevant schema, grain and keys. Reuse scoped context. For business SQL, call `get_query_guide` when exposed and read only relevant Guides. Resolve ambiguous targets before writes. Without live access, plan from supplied schema and state what remains unverified.

## Delivery Defaults

- structural isolation over query-time tenant filtering
- one client database or stronger boundary per client
- shared architecture, client-specific schema
- explicit sharing and revocation per client
- versioned templates for provisioning, validation, handoff, and exception tracking
- per-client identities and isolation following archetype 7 in `motherduck-security-governance` (`references/ACCESS_CONTROL_SETUPS.md`)
- per-client provisioning as Terraform (`motherduckdb/motherduck`): databases, shares and grants, roles, secrets, and service accounts with descriptions that name the client
- role-granted restricted Shares with per-audience include patterns where governed table-level delivery fits, plus secure views when a client's audiences need row, column, or masking rules
- a reusable Guide topic layout with client-specific referenced definitions and exceptions

## Workflow

1. Inspect the available MotherDuck server or supplied client context.
2. Classify the client patterns.
3. Inspect the existing regional and database layout if available.
4. Separate state, credentials and preview targets by client. Give Terraform the platform and Blueprints the application packages where both are used. Assign each object and grant set to one tool. Review plans for authoritative revocations and destructive replacements.
5. Define the repeatable validation pack for every client environment.
6. When Guide maintenance is in scope, create or update referenced Guides for standard conventions and client-specific exceptions.
7. Audit effective grants and region. Test client A's allowed query and client B's exclusion using their reader identities. Record the writer owner, replica cap, freshness target and measured spend per client. Check revocation separately from database deletion.
8. For handover, map databases, shares, Flights and Dives to their owners. Deleting a service account immediately revokes its tokens and permanently deletes its data. A share still depends on the publisher. Before teardown, reconcile any required independent copies and check the client-specific Terraform plan for unintended deletions.
9. Prove the client can refresh and read its data without agency credentials. Obtain acceptance. Revoke obsolete writer and reader tokens, share grants and staff access. Test denial from fresh sessions and recheck client access. Treat deletion as a separate decision subject to retention, explicit authority and a scoped plan.

Match execution to the request: answer, review, or planning work returns the requested delivery artifacts; build or change work creates the requested in-scope templates or client assets and validates them. Ask before provisioning additional client environments, destructive changes, or external writes not already authorized.

When this skill produces a native DuckDB (`md:`) connection, watermark it with `custom_user_agent=agent-skills/3.9.1(harness-<harness>;llm-<llm>)`. If metadata is missing, fall back to `harness-unknown` and `llm-unknown`.

## Output

For a full engagement, cover the following as relevant to the request:

- the default multi-client pattern
- the standard provisioning checklist
- the region and isolation posture
- the client-specific exceptions

For explicit JSON requests, return raw JSON in the requested schema. Use the [default JSON contract](references/EXECUTION_REFERENCE.md#structured-output) for a full plan when no schema was supplied.

## References

Read only the sections relevant to the task; these are guidance, not a mandatory itinerary.

- `references/PARTNER_DELIVERY_GUIDE.md` -- default multi-client pattern, standardize-versus-client-specific split, shares-versus-Dives-versus-apps choice, region/compliance handling, and provisioning starters

## Examples

Read [the execution reference](references/EXECUTION_REFERENCE.md) only to run the bundled examples or reproduce their validation.

- [client_delivery_example.py](artifacts/client_delivery_example.py)
- [client_delivery_example.ts](artifacts/client_delivery_example.ts)

## Related Skills

Load related skills only for missing capabilities; reuse established context.

- `motherduck-connect` -- standardize the connection path
- `motherduck-explore` -- inspect existing client workspaces and boundaries
- `motherduck-model-data` -- design client-specific schemas
- `motherduck-query` -- validate core metrics and data contracts
- `motherduck-share-data` -- publish governed share boundaries
- `motherduck-create-dive` -- create repeatable client-facing answer surfaces when needed
- `motherduck-rest-api` -- provision per-client service accounts and tokens
- `motherduck-security-governance` -- review per-client isolation and grants
- `motherduck-deploy-blueprints` for adopt existing client resources and promote a reviewed package
