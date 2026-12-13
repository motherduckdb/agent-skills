# Load MotherDuck skills on demand

This is guidance for integrating the catalog into a host or MCP server. The published MCP connection and installed skills can already work together. Connecting alone does not guarantee a client can discover or read skill files.

## Consume a pinned catalog

Use one reviewed commit or release for the catalog and its files. The portable input is the source `skills/` tree and the license. A maintainer can export just the tracked input from a clean revision with `git archive --format=tar HEAD skills LICENSE`. Avoid packaging a working directory containing local databases, generated Dives, credentials or build caches.

1. For discovery, load only `name` and `description` from [skills/catalog.json](../skills/catalog.json). Deduplicate by name when a native plugin already supplies the same skill. Keep the revision with the selected content.
2. Fetch `skills/<name>/SKILL.md` on demand. Treat `depends_on` as possible related capabilities. Loading the transitive graph up front wastes context and can repeat discovery.
3. Resolve `references` and `artifacts` relative to that skill directory. Allow only files in the pinned catalog, including tracked descendants of a listed directory. Reject paths outside that root. Keep the file layout when materializing code. Python examples need their neighboring `_md_example.py`. The malleable Dive builder also needs the component kit from `motherduck-dive-components`.
4. A text-only host can return a focused section, a proposed query or an implementation plan. Only a host with appropriate file and execution support should run an example. Loading instructions never installs dependencies, starts jobs or grants access.

Use the host's supported discovery and content mechanisms. The [Agent Skills specification](https://agentskills.io/specification), [Codex](https://developers.openai.com/codex/skills/), [Claude Code](https://code.claude.com/docs/en/skills) and [Gemini CLI](https://geminicli.com/docs/cli/skills/) describe progressive loading and client-specific controls. Keep tool schemas and permissions on the active server. Avoid copying a frozen tool inventory or credentials into skill metadata.

## Exercise a connected host

Use disposable fixtures and authorized test identities. Keep reusable public instructions separate from user-specific results, Guides and access decisions. On an identity or organization switch, discard prior private context and re-resolve aliases and resource IDs.

| Scenario | Expected behavior |
| --- | --- |
| Unknown metric | Use `get_query_guide` before analytical SQL, follow relevant topics by UUID and check the selected schema. A second skill should reuse the verified grain and keys. |
| Narrow or local connection | Discover the actual tools. A local `execute_query` client may have no Guides. Report missing context and preserve its access mode. |
| Truncated list or source | Narrow the catalog search or retrieve the rest of the required source. Avoid treating a preview as a complete result or replacement. |
| Broken shared Dive | Read dependencies and grants. Leave them untouched for a diagnosis. Missing `follow_ups` means the coverage check is unavailable. Whole-database sharing and owner-privileged Flight runs each need approval. |
| Concurrent edits or uncertain write | Re-read the version, run number or batch marker. Preserve newer edits and avoid duplicate jobs. Never retry a denied operation via another interface. |
| Managed deployment | Match the deployment identity to the target, inspect the declared owner and change the managed source. Check the rendered preview for any production resource before running it. |

The [golden tasks](../evals/golden_tasks.json) exercise routing and answer quality offline from MotherDuck. The isolated examples check file portability. Neither test establishes that a particular MCP client supports skill distribution.
