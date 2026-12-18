---
name: motherduck-share-data
description: Create, grant, refresh or copy MotherDuck shares. Diagnose filtered shares, secure views and consumer access.
argument-hint: [database-and-audience]
license: MIT
---

# Share Data with MotherDuck

## Source Of Truth

- Prefer the current MotherDuck sharing docs and SQL reference first.
- If the MotherDuck MCP `ask_docs_question` feature is available, use it before falling back to public docs.
- Keep the sharing model aligned with the documented behavior:
  - zero-copy and metadata-only
  - a database is the share source, with optional table/view filtering through `INCLUDE_PATTERN`
  - optional secure views that filter rows, drop columns, or mask values for each consumer
  - read-only recipients
  - owner-controlled update and include-pattern policy

## Prerequisites

A working connection, the source database, and the intended audience. Reuse these from context; related skills are available for missing setup or SQL details.

## Default Posture

- Prefer `ACCESS RESTRICTED` plus `GRANT READ ON SHARE ... TO ROLE ...` for governed internal distribution. Use `ACCESS ORGANIZATION` only when the caller deliberately wants its legacy organization-wide behavior.
- Use `INCLUDE_PATTERN` when every recipient of one share should see the same table/view subset. Create separate shares when audiences need different table subsets; when they differ only by rows, columns, or masked values, one share with secure views can serve them all.
- The UI's **Filtered** tag tells owners and organization Admins that an include pattern (even empty) or secure view applies. Inspect the share's filters to see which. Recipients can lack the tag and pattern details, so a missing tag does not prove full access.
- For a writable copy, check the source first. A share with an include pattern or secure views cannot be cloned by alias or URL. Use plain `COPY FROM DATABASE` into a fresh target for a physical copy of visible data. Budget for storage. See the copy example in `references/SHARE_PLAYBOOK.md`.
- Use `UPDATE MANUAL` for a stable native snapshot. DuckLake shares require automatic updates.
- `VISIBILITY HIDDEN` limits discovery only. Use `ACCESS RESTRICTED` to enforce grants. Treat unrestricted share URLs as credentials.
- Confirm whether the recipient is an internal user, another organization, or public before choosing access and visibility.
- For write-heavy publishers, verify the DuckDB client version is one MotherDuck supports before relying on checkpoint or concurrent-write behavior during share-update workflows.
- Include patterns work on native MotherDuck and fully managed DuckLake. On filtered DuckLake shares consumers lose time travel and metadata functions including the change feed. If history is required, have the producer publish an approved history table.
- For row filtering, hidden columns, or masked values, add secure views to the share: `CREATE SHARE ... WITH SECURE VIEW REPLACES <table> AS (SELECT ...)` or `ALTER SHARE ... ADD [OR REPLACE] SECURE VIEW`. Key the policy on `current_email()` for people, `current_user` for service accounts, `is_role_in_session('<role>')`, or `session_context('<key>')` when many tenants connect as one service account and a server-minted token context (or embed session `context`) carries the tenant. One share with secure views can replace a set of per-audience shares. They are plan-gated, and managing them in SQL needs a recent DuckDB client and a read-write token; check the current secure-views docs for both.
- Write secure views with explicit column lists. Wildcards, including those with `EXCLUDE` or `REPLACE`, can expose new source columns. When only secured views should be visible use `INCLUDE_PATTERN ''` and verify the consumer catalog. A table the share exposes without a replacing secure view stays fully readable. Combine `INCLUDE_PATTERN` (which tables) with secure views (which rows and columns) and keep macro schemas and mapping tables outside the pattern.
- MotherDuck secure views are share policies. DuckDB's own `CREATE SECURE VIEW` is only an optimizer barrier and restricts nothing.

## Workflow

1. Identify the exact database to publish and who should consume it.
2. Decide the audience, visible table/view subset, discoverability, and freshness requirements before writing SQL.
3. Preview and validate any include pattern against the live source catalog, then create the share with explicit access, visibility, update mode, and optional `INCLUDE_PATTERN`.
4. Grant restricted access to the named users or roles. Deliver access-bearing URLs only to authorized recipients over a secure channel. MCP `grant_access` handles Dives, Guides and Flights. Share grants use SQL under the active `query_rw` rules or the existing deployment owner.
5. Read the share back with `LIST SHARES` or `MD_INFORMATION_SCHEMA.OWNED_SHARES`; for filtered shares, verify the stored pattern and consumer-visible catalog. For secure views, run `SHOW SECURE VIEWS ON SHARE <name>` and attach the share as a consumer to check the result; identity functions evaluate as whoever runs the test.
6. Attach once as the intended reader with a read-write setup credential. Query with the reader's read-scaling token. Check both an allowed result and an excluded table, column or row, plus the latest published batch. Reader replicas can lag.
7. Use `ALTER SHARE ... SET|RESET INCLUDE_PATTERN` for table/view scope changes and `ALTER SHARE ... ADD|DROP SECURE VIEW` for policy changes (not both in one statement). Avoid `CREATE OR REPLACE SHARE` on a share with secure views; it drops any view it does not restate. If the share uses `UPDATE MANUAL`, the owner runs `UPDATE SHARE` and consumers run `REFRESH DATABASE` when a new snapshot is ready.

For answer, review, or planning requests, return the sharing design and SQL without provisioning. For create, update, grant, or revoke requests, perform the requested in-scope operation and validate the resulting access; ask before public exposure, destructive revocation, or unrelated grants.

## References

Read only the reference sections needed for the current task.

- For who-gets-what design across teams, tenants, or environments, use `motherduck-security-governance` (`references/ACCESS_CONTROL_SETUPS.md`).
- Read `references/SHARE_PLAYBOOK.md` for the full SQL playbook, role grants, include-pattern rules, secure views, access/update decisions, consumer workflow, and common failure modes.

## Related Skills

Load related skills only for missing capabilities; reuse established context.

- `motherduck-connect` for MotherDuck authentication and connection setup
- `motherduck-explore` for discovering databases, tables, columns, and existing shares
- `motherduck-query` for validating share SQL and downstream queries
- `motherduck-duckdb-sql` for DuckDB SQL syntax and lookup support
- `motherduck-security-governance` for role design and access-boundary review
