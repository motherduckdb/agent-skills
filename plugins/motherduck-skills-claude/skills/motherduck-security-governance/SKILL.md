---
name: motherduck-security-governance
description: Design or audit MotherDuck permissions, SCIM role changes, tenant isolation, AI residency, Agent Chat web search and Terraform or Blueprints ownership.
argument-hint: [security-question]
license: MIT
---

# Security and Governance

## Source Of Truth

- Prefer current MotherDuck public trust, security, pricing, and product documentation.
- If the MotherDuck MCP `ask_docs_question` feature is available, use it first.
- Use current SSO and data-recovery docs when the requirement involves identity-provider login, restore windows, named snapshots, or `UNDROP DATABASE`.
- Verify claims against live public materials before making compliance or commercial assertions.

## Default Posture

- Prefer service accounts for production systems, not personal tokens.
- In Terraform and Blueprints projects, choose one owner per resource and one tool for the full grant set on each object. Two reconcilers can undo each other’s changes. Review both plans for replacements and authoritative revocations. Verify live grants after deployment. See `references/DEPLOYMENT_OWNERSHIP.md` for ownership and offline checks.
- For MCP agents, restrict the account's data first. For hosted MCP use a reader with an empty owned database attached as its default, curated shares and a read-scaling token for read-only SQL. Review Flight runs, data sharing, token issuance and other mutating tools separately. Client tool permissions complement database permissions.
- Check **Settings → Authentication** before changing roles. When an Enterprise org uses the IdP as its SCIM role source, sync replaces human roles and MotherDuck blocks manual edits. Manage service account roles in MotherDuck.
- Check ownership before removing the last IdP role. MotherDuck deprovisions resource owners (access blocked, data retained) and deletes users who own nothing. Check even the default database. Restore a valid role in the IdP before reprovisioning.
- Linked Enterprise organizations share login, SSO and SCIM provisioning but keep separate members, data and billing.
- Keep credentials in backend-controlled secrets, not browsers or hardcoded notebooks.
- Only the database owner can write. There is no write grant. For team changes, use a reviewed pipeline or a narrowly scoped Flight owned by the writer. Keep the writer's credentials out of users' hands. Shares give read access only. Pick the archetype in `references/ACCESS_CONTROL_SETUPS.md` before writing grants.
- For answer or review requests, report the current and proposed access without changing it. For configuration, use the authorized management path. Verify effective grants with `SHOW` statements and test as a real reader. Check inherited roles and unintended access before broadening or revoking grants.
- Prefer structural isolation over query-time tenant filtering for serious B2B or CFA workloads.
- Treat region and residency as first-class architectural constraints that require current public confirmation. MotherDuck runs on AWS and on Azure (`eastus`, `uksouth`); an organization's cloud and region are fixed at creation, shares don't cross regions, and `uksouth` keeps database storage and compute in the UK. Review each AI feature separately. Check `SELECT region FROM md_user_info()`.
- Be explicit about whether the boundary is a share, a Dive, a database, or a full application.
- Separate platform permissions (roles), data grants (who can attach a share), include patterns (which tables/views that share exposes), and secure views (which rows, columns, and values each consumer of that share sees).
- For row or column security on a share, use a secure view with explicit columns and a positive consumer check such as `is_role_in_session('finance')` for row filters or masking. Other identity inputs include `current_email()`, `current_user` and `session_context()` (plan-gated; verify current availability). With session context, trust follows whoever sets it: a token context minted server-side can't be changed by its holder, while a connection context is whatever the token holder chooses, so hand end users only token-context tokens and set every key the policy reads. For multi-tenant customer-facing products, structural isolation remains the stronger default; secure views fit internal audiences and partner or per-service-account shares.
- A Guide's `access = 'user'` only rules out an organization grant. Use `SHOW GRANTS ON GUIDE '<uuid>'` to identify grantees, then check role membership and inheritance to find effective readers. Guide readers can use its contents as agent context, independently of access to the data it describes.
- Dives have their own `READ` grant. Check `read_dive.access` for grantees, `reaches` and `follow_ups`. Before `share_dive_data`, name the audience and whole databases exposed and obtain explicit approval. Preserve existing secure views and filters. Audit with `md_list_dive_grantees('<dive_id>'::UUID)`. Opening a Dive grants nothing on its data or Flights.
- Flight `RUN` grants let others trigger a Flight that always executes with the owner's credentials. Review them like any privileged entry point: who holds the grant, which config the caller controls, and what the owner's token can write.
- Separate Agent Chat inference from web search. Context.dev processes searches and page fetches in the US from every region. For paid plans and free trials, web search defaults on in US and Asia Pacific regions and off in EU regions and Azure UK South. This includes existing organizations. Explicit admin choices persist. Verify **Settings → AI Features → Web Search for Agent Chat** before relying on a default.
- Audit AI functions separately. `prompt_jev()` sends inputs to TypeSafe in the US from every region. Asia Pacific `prompt()` calls use a US endpoint. See the processing table in `references/SECURITY_GOVERNANCE_PLAYBOOK.md`.
- Flights can process PHI only under a signed HIPAA BAA; verify the current terms before relying on it.
- Separate documented product guarantees from architectural recommendations and assumptions in the final answer.

## Workflow

1. Identify where credentials live and who administers them.
2. Define the actual isolation boundary: account, database, schema, share secure view, or query filter.
3. Determine which preset/custom roles users hold, who can read, write, share, or administer the data, and which grants actually provide access.
4. Check whether residency, compliance, or contractual guarantees are part of the requirement.
5. Use only publicly documented security anchors unless the user has current commercial documentation in hand.

## References

Read only the reference sections needed for the current task.

- Read `references/ACCESS_CONTROL_SETUPS.md` to design or review who can read and write what: the access model, a requirement-to-mechanism table, seven setup archetypes (simple warehouse, dev/prod, curated BI reader, team roles, row- and column-level access, customer-facing hypertenancy, partners), Terraform, and verification.
- Read `references/SECURITY_GOVERNANCE_PLAYBOOK.md` for public security anchors, service-account posture, residency and AI data flows, sharing boundaries, Flight run grants, governance as code, and what not to overstate

## Related Skills

Load related skills only for missing capabilities; reuse established context.

- `motherduck-connect` for secure token handling and endpoint selection
- `motherduck-explore` when governance depends on what data is actually present and how it is partitioned
- `motherduck-share-data` when the design includes governed data distribution
