---
name: motherduck-explore
description: Explore unfamiliar MotherDuck tables and shares. Diagnose missing records, duplicate join matches and unexpected row counts.
argument-hint: [database-or-workspace]
license: MIT
---

# Explore MotherDuck Data

## Prerequisites

- Use a live connection for discovery. For a plan or SQL draft, use the supplied schema and state which assumptions still need checking.

## Default Posture

- Start at the known catalog object; broaden to databases or shares only when the target is unknown.
- Prefer fully qualified `"database"."schema"."table"` names; they are required once more than one database or share is attached.
- Check shared databases before concluding that data is unavailable. A share with secure views can hide columns and rows: a missing column in an attached share may be policy, not schema drift.
- Use the MotherDuck MCP tools (`list_databases`, `list_tables`, `list_views`, `list_columns`, `list_macros`, `search_catalog`) when available because they return structured results faster than ad hoc SQL. Check `list_macros` before reimplementing logic; table and scalar macros often encode governed definitions.
- When MotherDuck MCP is available and the SQL answers a business question, call `get_query_guide` first, then read only the relevant Guide topics and validate their claims against the live schema. Follow `relatedGuides` returned by catalog tools when they govern the objects in scope.
- Record whether a share is filtered and whether an existing Dive is Draft, Ready, Endorsed, or Archived; these attributes change what downstream agents should trust or expect to see.
- Return a concise schema map with table grain, join keys, date columns, and likely measures before moving into modeling or dashboard work.

## Workflow

1. Use `search_catalog` for a business term or `list_tables` with keywords for a known database. For a known table go straight to `list_columns`. When `truncated` is true, narrow the request before concluding an object is absent.
2. Follow relevant `relatedGuides` by UUID. If expected data is missing check `get_connection_info`, permissions and `list_shares` before assuming the object was deleted. An unattached share requires a separate authorized setup step.
3. Check types, nullability, comments and key uniqueness. Prefer grouped profiles over raw sensitive rows. Limit output and bound scan cost separately.
4. For a lookup join, establish one row per base key first. Use a left join and count matches per base row. Within each reporting group, separate missing keys, unmatched non-null keys and multiple matches. Gains and losses can cancel in the total. Confirm effective dates and overlap rules before aggregating.

## References

Read only the reference sections needed for the current task.

- Run `artifacts/join_coverage.sql` as a read-only DuckDB query for a synthetic example of gaps, overlapping validity windows and duplicated rows. Adapt the inputs and grouping to the actual data.
- Read `references/EXPLORATION_PLAYBOOK.md` for the full SQL workflow, share discovery patterns, MCP tool guidance, and common exploration mistakes

## Related Skills

Load related skills only for missing capabilities; reuse established context.

- `motherduck-connect` for session setup and authentication
- `motherduck-query` for analytical SQL after the schema is understood
- `motherduck-duckdb-sql` for DuckDB syntax patterns during exploration
- `motherduck-share-data` for creating and consuming shares once shared datasets become part of the workflow
- `motherduck-manage-guides` for reading or maintaining the context attached to discovered objects
