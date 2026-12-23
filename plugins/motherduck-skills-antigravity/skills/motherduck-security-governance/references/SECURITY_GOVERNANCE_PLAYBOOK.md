# Security and Governance Playbook

Reference for discussing MotherDuck security posture, access-control boundaries, residency framing, and governance-safe architecture defaults.

## Contents

| Section | Covers |
|---|---|
| SQL Review Checks | Queries that verify the claimed governance boundary |
| Secure Defaults | Service accounts, credentials, isolation posture |
| Publicly Documented Security Anchors | SOC 2, GDPR, service accounts, shares, SSO, recovery |
| Governance Checklist | Questions every design must answer |
| Region and Residency Guidance | Region availability vs residency vs contracts, AI data flows |
| Roles and Grants | Preset/custom roles, inheritance, assignments, Share and Flight grants, Terraform |
| Product-Specific Patterns To Prefer | Hypertenancy, per-boundary service accounts, read tokens |
| Dives and Sharing Guidance | Share vs Dive vs application boundaries, secure views, write-back |
| SSO Guidance | Plan gating, verified domains, IdP rollout |
| Recovery and Retention Guidance | Snapshots, restore windows, UNDROP DATABASE |
| What Not To Overstate | Compliance claims requiring commercial confirmation |

## When To Use

- The user asks about residency, isolation, access control, auditing, sharing, or governance.
- The user is reviewing a proposed architecture for tenant isolation or token handling.
- The user needs a secure default pattern for an app, pipeline, or analytics rollout.

## SQL Review Checks

Use SQL to validate the governance boundary that the architecture claims to have.

Check what databases and aliases are actually in scope:

```sql
SELECT alias AS database_name, type
FROM MD_ALL_DATABASES();
```

Check what shares are owned:

```sql
FROM MD_INFORMATION_SCHEMA.OWNED_SHARES;
```

Check what shares are attached from others:

```sql
FROM MD_INFORMATION_SCHEMA.SHARED_WITH_ME;
```

Check whether a proposed consumer path is reading from a curated shared database instead of a raw internal database:

```sql
SELECT *
FROM "shared_partner_data"."main"."approved_metrics"
LIMIT 10;
```

## Secure Defaults

- Prefer service accounts for production systems, not personal tokens.
- Prefer backend-held credentials over browser-exposed credentials.
- Prefer structural isolation over query-time tenant filtering for serious B2B or CFA workloads.
- Prefer region-specific guidance when residency matters.
- Use shares as read-only publication boundaries. Use `INCLUDE_PATTERN` for whole-table/view filtering and secure views for row-level security, column-level security, and masking.

## Publicly Documented Security Anchors

These are safe public anchors to use:

- MotherDuck publicly states that it undergoes independent third-party audits and has a SOC 2 Type II attestation.
- MotherDuck publicly states that it is GDPR verified and that signed DPAs can be requested via `security@motherduck.com`.
- Public pricing and trust pages state that compliance reports are available through the commercial process, and that some commercial or security features vary by plan.
- MotherDuck publicly documents service accounts as organization-owned non-human identities for applications and automation.
- MotherDuck publicly documents shares as read-only and zero-copy, with optional table/view filtering through `INCLUDE_PATTERN` and, on Business and Enterprise, secure views that enforce row filters, hidden columns, and masking per consumer.
- MotherDuck publicly documents preset and custom roles, role inheritance, user assignments, and role-based Share grants. Custom roles are plan-gated, so verify current entitlements before promising availability.
- MotherDuck publicly documents SSO support with identity providers such as Okta, Microsoft Entra ID, and SAML/OIDC options. Verify current plan requirements and limitations before promising a rollout path.
- MotherDuck publicly documents data recovery through automatic snapshots, named snapshots, point-in-time restore, and `UNDROP DATABASE`, with retention and availability varying by plan.

Do not overstate beyond those anchors. If the user needs a compliance report, a signed DPA, a HIPAA BAA, or plan-specific contractual commitments, say that these require confirmation through current Trust/Security or commercial channels.

## Governance Checklist

Answer these questions:

1. Where do credentials live?
2. What is the isolation boundary: account, database, schema, or query filter?
3. Who can read, write, share, or administer data?
4. Does the design require region or residency constraints?
5. What proof or documentation still needs to come from current public trust or compliance material?

If the design claims governed distribution, also ask:

6. Which database is the share source and does it use an include pattern?
7. Which users or roles receive the Share grant?
8. Is the exposed catalog curated or just a raw internal workspace?
9. Does the plan rely on query-time tenant filtering where a stronger database or service-account boundary is warranted?

## Region and Residency Guidance

- Treat region and residency as first-class architectural constraints.
- Verify [region availability and model routing](https://motherduck.com/docs/about-motherduck/cloud-regions/) before answering. The organization’s region is fixed at creation. `uksouth` keeps database storage and compute in the UK. Check external services separately. Bring Your Own Compute (a private region in the customer's AWS account) isn't available on Azure.
- Shares are region-scoped and don't cross between AWS and Azure organizations; plan cross-cloud data movement explicitly.
- Distinguish clearly between:
  - region availability
  - data residency expectations
  - network connectivity requirements
  - contractual or compliance requirements

AI features move data differently from queries. Check each one the design uses:

| Feature | Where processing happens | Control |
|---|---|---|
| `prompt_jev()` | TypeSafe servers in the US for every MotherDuck region; input text or images, instructions, and labels are sent; only the token count is kept | On by default in every region, EU regions included; Admins turn it off on the AI Features settings page or disable all AI functions. Lite without a credit card has no AI functions |
| `prompt()` | US processing for US regions, European processing for Dublin (`eu-west-1`); Asia Pacific regions use a US endpoint | AI Features settings; contact support before use under residency rules; verify other regions and `embedding()` in current docs |
| Agent Chat (in-app agent, AI Chat in Dives) | Amazon Bedrock with zero data retention. US regions including Azure East US use US inference, Frankfurt and Dublin use EU inference, Tokyo uses Japan, Sydney uses Australia, and Azure UK South uses AWS London only | Admins toggle it on the AI Features settings page |
| `prompt()` on Azure | `eastus` processed in the US, `uksouth` processed in Europe | AI Features settings |
| Agent Chat web search | Context.dev processes search requests and page fetches in the United States regardless of the inference region | Admins control **Web Search for Agent Chat** separately in [AI Features](https://app.motherduck.com/settings/ai-features). On paid plans and free trials the default is on in the US and Asia Pacific, off in the EU and Azure UK South. Existing explicit settings take precedence. |

For a residency review, record the effective settings for each organization, including existing ones. Lite without a credit card has no Agent Chat or web search. If searches must stay in-region, check that web search is disabled before using chat outside the US. Do not send sensitive terms or private URLs to search.

Verify this table against current docs before giving a residency answer; AI feature routing changes often.

If the user is really asking for a residency guarantee or legal assurance, direct them to current Trust & Security materials and the account/security channel rather than improvising.

## Product-Specific Patterns To Prefer

- Hypertenancy for strong per-customer or per-user compute isolation
- one service account per customer or workload boundary when the blast radius matters
- read-only tokens or read-scaling tokens for high-concurrency read paths
- backend-only token handling for applications
- careful sharing boundaries when using shares or Dives

## Roles and Grants

- Preset roles are concentric: `explorer` capabilities are included by `builder`, which is included by `admin`.
- `explorer` is not read-only. By default it can create databases, shares, secrets, Dives and Flights and change its own Duckling sizes. It cannot manage service accounts, users, roles or billing, or view query history. Check the [capability table](https://motherduck.com/docs/concepts/security-and-access/roles-and-access-control/#what-each-role-can-do) before describing a role as view-only.
- Grants flow only to roles that inherit the grantee. An Admin does not receive a Share granted to a custom role unless `admin` holds that role, and an Admin cannot edit another user's Share.
- A custom role inherits platform permissions from one or more roles and can receive Share grants directly. Platform permissions are inherited as a unit; do not claim they can be individually assembled unless current docs say so.
- A user's effective permissions are the union of all assigned roles. Revoking one role does not remove access supplied by another.
- Grant restricted Shares to the lowest role that should receive them. Inheriting roles receive the same grant.
- A roleless user can sign in but has no data access until a role is assigned.
- [Deprovisioning and deletion](https://motherduck.com/docs/key-tasks/authenticating-and-connecting-to-motherduck/authenticating-to-motherduck/scim/#deletion-vs-deprovisioning) differ. A deprovisioned user keeps their data, loses all tokens for good, can be impersonated by an Admin and can be restored from the IdP at any time. A deleted user cannot be impersonated, and only support can restore the account within the fail-safe window. With SCIM enabled, members can be deleted only through the IdP.
- With [IdP-managed SCIM roles](https://motherduck.com/docs/key-tasks/authenticating-and-connecting-to-motherduck/authenticating-to-motherduck/scim/#users-without-a-role), check role names in each organization. Matching ignores case and skips unknown names. Create missing custom roles before sync. Review the change preview and preserve an active Admin.
- No matching role means a new user is skipped and a deprovisioned user stays inactive. Losing the last role deprovisions an existing owner (sign-in blocked and tokens revoked, data retained) or deletes a user without resources. Inventory ownership including `my_db`. Correct human mappings in the IdP and verify after sync. Manage service accounts separately in MotherDuck.
- Public share links sit outside role grants; treat them as a separate exposure path.

Audit the live state before making a governance claim:

```sql
SHOW ALL ROLES;
SHOW USERS OF ROLE finance;
SHOW ROLES TO USER alice;
SHOW GRANTS ON SHARE finance_share;
```

Use `GRANT ROLE ... TO USER ...`, `GRANT ROLE ... TO ROLE ...`, and `GRANT READ ON SHARE ... TO ROLE ...` only after confirming the caller has the required permissions. A grant determines who receives a Share; its include pattern determines which tables and views all its grantees see; its secure views determine which rows, columns, and values each grantee sees.

Custom roles are available on Business and Enterprise.

Flight run grants are a separate privilege:

```sql
SELECT * FROM md_list_flight_grantees('<flight_id>'::UUID);
SELECT * FROM md_list_dive_grantees('<dive_id>'::UUID);
```

Dive `READ` grants (`GRANT READ ON DIVE '<dive_id>' TO ROLE analysts`) decide who can open a Dive; new Dives are private. They don't grant the Dive's data or Flights, and revoking one leaves the person's share and `run` grants in place, so audit all three.

A run always uses the Flight owner's token, secrets, and database permissions, so a `RUN` grant to `ORGANIZATION` lets every member and service account trigger writes the owner can make. Only the owner can add grants; Admins can list and revoke them and can cancel any run. Agents should recommend grants and apply them only after explicit confirmation; sharing a Dive does not imply one. Removing someone's access to a Dive leaves their `run` grant in place, so include Flight grants in access reviews and offboarding.

Governance as code: the official Terraform provider (`motherduckdb/motherduck`, Terraform 1.5+ or OpenTofu) manages databases, schemas, shares and share grants, roles and role grants, secrets, and, with `MOTHERDUCK_ADMIN_TOKEN`, service accounts, tokens, and Duckling configuration. A clean plan only covers resources in state; compare observed grants (`SHOW GRANTS ...`) with policy to catch grants made outside Terraform. State can hold sensitive values, so keep it in an encrypted, access-controlled remote backend.

## Dives and Sharing Guidance

- Dives are shareable live visualizations that persist in the MotherDuck workspace.
- Shares are zero-copy and read-only. They may expose the whole source database or a table/view subset, and secure views on the share can filter rows, drop columns, or mask values per consumer using `current_email()`, `current_user`, or `is_role_in_session()`. Consumers cannot read the policy definitions. Verify a policy by attaching the share as a test identity; identity functions evaluate as whoever runs the query.
- A table the share exposes without a replacing secure view is fully readable. DuckDB's `CREATE SECURE VIEW` is unrelated and enforces nothing.
- Dive write-back runs Flights with the owner's credentials. The Dive viewer needs a `RUN` grant, and the Flight must validate every value the viewer sends.
- Do not assume Dives replace all BI tooling; MotherDuck positions them for the long tail of questions that do not justify a full dashboard.
- For broad external or client-facing access, be explicit about whether the right pattern is a share, a Dive, or a full customer-facing application.

## SSO Guidance

- Treat SSO as an organization-level authentication control, not a data-access boundary.
- Verify the current SSO entitlement and organization requirements before proposing implementation work.
- Confirm verified domains, IdP ownership, and domain conflicts before activation.
- Once SSO is active for matching domains, users should expect to authenticate through the identity provider rather than unmanaged login paths.
- If the user needs multi-org SSO behavior, verify current docs before committing; do not infer it from ordinary SAML or OIDC support.

## Recovery and Retention Guidance

- Treat recovery posture as a governance requirement when the user asks about rollback, deletion recovery, audit readiness, or operational resilience.
- Verify the plan-specific retention window before promising a recovery target; do not carry a plan name or day count forward from this reference.
- Use named snapshots for explicit restore points that should survive automatic snapshot garbage collection.
- `UNDROP DATABASE` can recover dropped databases only within the documented recovery window. Raising the retention later does not bring back expired snapshots.
- Include the clone and restore rules in a runbook: snapshot names are unique per user across databases, and `CREATE OR REPLACE DATABASE` fails on a target with shares and takes the retention of its source.

## What Not To Overstate

- Do not imply certifications, contractual terms, or legal guarantees that are not explicitly documented in current MotherDuck materials.
