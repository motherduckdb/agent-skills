---
name: motherduck-manage-guides
description: Create, version, share or audit access to MotherDuck Guides for business definitions, join rules and reusable conventions.
argument-hint: [context-or-guide-task]
license: MIT
---

# Manage MotherDuck Guides

## Source Of Truth

- Prefer the current MotherDuck Guides documentation and MCP tool descriptions.
- When MotherDuck MCP is available and the SQL answers a business question, call `get_query_guide` first, then read only the relevant Guide topics and validate their claims against the live schema.
- `get_dive_guide` and `get_flight_guide` automatically include summaries from the reserved `dives` and `flights` topics; do not load those topics separately unless deeper context is needed.

## Default Posture

- Keep one short root orientation Guide only when its guidance applies broadly. Put domain-specific knowledge under shallow, descriptive topics.
- Default new Guides to `access = 'user'`. This field tracks only the organization grant. To audit readers, use `SHOW GRANTS ON GUIDE '<uuid>'` and expand every granted role through inherited membership. Readers' agents can use the Guide as context. Check referenced data permissions separately.
- Use `grant_access` / `revoke_access` for specific readers, `set_guide_access` for organization scope or `GRANT READ ON GUIDE '<uuid>' TO ROLE finance` for a role in SQL. Grants take effect immediately. Undo with the matching `REVOKE`. Builder owners can share, Admins can manage others' access and only the owner edits content.
- Document tables that Flights create under the `data-sources` topic (not `flights`, which holds authoring conventions): source, purpose, grain, key columns, transformations, refresh behavior, and caveats, with references to the table, its producing Flight, and any consuming Dive. Create these with `user` access; when the table's database has an owned share, propose `organization` access and apply it only on request.
- Write one coherent subject per Guide, with a discriminating title and description. Lead with rules, tested SQL, and named pitfalls.
- Attach references to the databases, shares, schemas, tables, columns, Dives, Flights, or Guides the content governs so agents discover it at the right time.
- Validate referenced objects and executable SQL against the live workspace before presenting a Guide as trustworthy.
- Use `get_guide(uuid)` with search or line ranges for large Guides. Prefer `edit_guide_content` for unique text replacements and `update_guide_metadata` for metadata. Recheck the latest version before replacement, preserve concurrent edits and explain the change in a version comment.
- When a shell is available and Guides should live in Git or be reviewed like code, use `motherduck guide` (see `motherduck-cli`): edit `guide.md` locally, `push` with `--version-description`, and pass the commit SHA as `--external-id` so each version traces to a change.

## Workflow

1. Inspect `get_query_guide` or `list_guides` to understand the visible topic tree and avoid duplication.
2. Read the relevant Guide versions and referenced objects before drafting a change.
3. Choose the narrowest useful topic; leave the topic empty only for organization-wide orientation.
4. Draft concise Markdown that maps business language to exact catalog objects and validated SQL.
5. For a create or update request, apply the change through MCP or the documented SQL function and read it back.
6. Verify metadata, access, references, current version, and change comment. For query work, follow the Guide and still validate the resulting SQL against the live schema.

For answer, review, or planning requests, inspect and draft without creating or modifying Guides. For explicit create/update requests, perform the in-scope mutation and verify it; ask before deletion (`delete_guide`) or expanding visibility beyond the authorized audience. An explicit organization-publication request already authorizes that audience, subject to the caller’s sharing permissions.

## References

Read only the reference sections needed for the current task.

- Read `references/GUIDES_PLAYBOOK.md` for topic design, access governance, references, MCP/SQL operations, versioning, and quality checks.

## Related Skills

Load related skills only for missing capabilities; reuse established context.

- `motherduck-explore` for validating referenced catalog objects
- `motherduck-query` for testing SQL and applying Guide-aware analysis
- `motherduck-create-dive` and `motherduck-create-flight` for reserved-topic conventions
- `motherduck-security-governance` for organization visibility and permission boundaries
