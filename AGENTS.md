# MotherDuck Skills -- Agent Guide

This repo publishes public MotherDuck skills for AI coding agents.

Optimize for:

- clear, opinionated MotherDuck guidance
- low-drift docs and manifests
- runnable examples that reflect real MotherDuck behavior
- small, mechanical changes over broad prose rewrites

## Repo Shape

The catalog is a 3-layer graph:

- `utility`: `motherduck-connect`, `motherduck-cli`, `motherduck-query`, `motherduck-explore`, `motherduck-duckdb-sql`, `motherduck-rest-api`
- `workflow`: `motherduck-load-data`, `motherduck-model-data`, `motherduck-manage-guides`, `motherduck-share-data`, `motherduck-create-dive`, `motherduck-dive-components`, `motherduck-create-flight`, `motherduck-deploy-blueprints`, `motherduck-ducklake`, `motherduck-security-governance`, `motherduck-pricing-roi`
- `use-case`: `motherduck-build-cfa-app`, `motherduck-build-dashboard`, `motherduck-build-malleable-dive`, `motherduck-build-data-pipeline`, `motherduck-migrate-to-motherduck`, `motherduck-enable-self-serve-analytics`, `motherduck-partner-delivery`

Primary source-of-truth files:

- `skills/*/SKILL.md`: actual skill content and frontmatter
- `skills/catalog.json`: machine-readable skill index and source-doc map
- `README.md`: public catalog and install docs
- `HARNESSES.md`: supported agent harnesses and native discovery paths
- `ARCHITECTURE.md`: invariants and dependency rules
- `docs/skill-authoring.md`: repo-specific authoring guidance
- `docs/skills-sync.md`: docs-to-skills drift workflow
- `docs/evals.md` and `evals/golden_tasks.json`: cross-model routing and rubric evals
- `docs/paired-evals.md` and `evals/paired/`: paired task outcomes, versioned examples and blind review
- `docs/release-process.md`: version bump and release publishing workflow
- `docs/install-matrix.md`: copy-paste install routes by harness
- `CLAUDE.md`: Claude-facing catalog/context
- `.claude-plugin/marketplace.json`: Claude marketplace manifest
- `plugins/motherduck-skills-claude/.claude-plugin/plugin.json`: packaged Claude plugin manifest
- `.codex-plugin/plugin.json`: Codex plugin manifest
- `.github/plugin/marketplace.json`: GitHub Copilot marketplace manifest
- `plugins/motherduck-skills-copilot/plugin.json` and `mcp.json`: packaged Copilot plugin (Agent Plugins 1.0) and its MotherDuck MCP server
- `plugins/motherduck-skills-antigravity/plugin.json`, `mcp_config.json`, and `rules/AGENTS.md`: packaged Antigravity plugin and its MotherDuck MCP server
- `.agents/plugins/marketplace.json`: repo-local Codex marketplace wiring

Important supporting surfaces:

- `skills/*/references/`: preserved deep guidance and fuller runnable reference projects
- `skills/*/artifacts/`: small runnable examples, now expected to support local-first and MotherDuck-backed validation where appropriate
- `scripts/`: executable repo-maintainer entrypoints only
- `scripts/_lib/`: shared implementation used by the entrypoint scripts
- `tests/_lib/`: shared implementation used by test entrypoints
- `scripts/test_motherduck_artifacts.py`: end-to-end MotherDuck-backed artifact test runner
- `scripts/test_typescript_artifacts.py`: TypeScript companion artifact runner
- `scripts/test_codex_use_cases.py`: strict Codex use-case output and structure runner
- `scripts/check_claude_plugin_sync.py`: packaged Claude plugin sync checker

## Non-Negotiable Content Rules

- Always write DuckDB SQL, not PostgreSQL SQL.
- Prefer fully qualified table names: `"database"."schema"."table"`.
- Never hardcode tokens; use `MOTHERDUCK_TOKEN` or the documented read-scaling variants.
- Never imply runtime extension installation is generally available.
- Treat DuckLake as opt-in, not the default storage posture.
- Keep related-skill guidance in prose sections like `Related Skills`; do not invent repo-specific frontmatter fields for it.

## Product Defaults to Preserve

- Lead with the Postgres endpoint for thin-client and PostgreSQL-driver interoperability.
- Keep native DuckDB APIs in the guidance when local files, hybrid execution, or direct DuckDB control matter.
- For Skills CLI installs, use `npx -y skills` and verify Node.js requirements against the current `skills` package; no global install is required.
- Prefer MCP-assisted exploration when MotherDuck MCP is available.
- For use-case skills, if a remote or local MotherDuck server is active, start from the user's real database/schema instead of inventing one.
- Prefer a native `md:` workspace connection for multi-database exploration, bootstrap flows, and temporary validation environments.
- Call `get_dive_guide` before `save_dive`, `update_dive`, or `edit_dive_content` when MCP is available.
- Call `get_query_guide` before business-semantic MCP queries and traverse only relevant Guide topics.
- Prefer the MotherDuck CLI for file-shaped Dive/Flight work when a coding agent has a shell; prefer MCP for chat-only exploration.
- Prefer Parquet over CSV when the format is under our control.
- Prefer structural isolation over query-time tenant filtering for serious customer-facing analytics.

## Editing Rules

- Keep changes targeted. This repo is mostly documentation and manifests; broad rewrites create drift.
- Write for current frontier models: keep MotherDuck-specific signal, cut explanations of general concepts the model already knows.
- Keep descriptions short and distinct; load only task-relevant references and related skills. Reuse established connection and schema context.
- Treat workflow defaults as guidance unless order protects a concrete contract. Match validation to affected behavior and preserve the user's existing scope and authorization.
- Keep `skills/catalog.json` descriptions byte-identical to SKILL.md frontmatter descriptions; `scripts/validate_skills.py` enforces this.
- Give every `references/` file over 100 lines a `## Contents` table of contents, and keep references linked one level deep from `SKILL.md`.
- When updating one catalog surface, check the others in the same pass.
- Prefer deduplicating repeated guidance by pointing to the owning skill instead of copying blocks between skills.
- If you shrink a skill, move preserved detail into `references/`; do not silently delete useful content.
- If a change affects real MotherDuck behavior, update the runnable artifact or reference project, not just the prose.
- Do not point shipped skill content at `motherduck-cookbook`; it is a maintainer-only comparison input, not a plugin/runtime dependency.
- In use-case skills, structured JSON output is only for explicit test/tooling flows. Normal human-facing use can stay in prose unless JSON is explicitly requested.
- `Validation Signals` sections in references are for testing, review, and regression checks; they should not be treated as a required heading in normal user-facing replies.
- Preserve the layer graph:
  - utility skills cannot depend on other skills
  - workflow skills can depend only on utility skills
  - use-case skills can depend only on utility and workflow skills

## Required Checks

Run these when changing skills, catalogs, or manifests:

```bash
uv run scripts/validate_skills.py
claude plugin validate ./.claude-plugin/marketplace.json
claude plugin validate ./plugins/motherduck-skills-claude
uv run scripts/sync_all_plugins.py
uv run scripts/sync_all_plugins.py --check
agy plugin validate ./plugins/motherduck-skills-antigravity --strict
```

Run this when editing markdown examples or code fences:

```bash
uv run --with duckdb==2.0.1 --with pyyaml python tests/validate_snippets.py
```

Run this when changing TypeScript companion artifacts or guidance that claims the TS artifacts are runnable:

```bash
uv run scripts/test_typescript_artifacts.py
```

Run this when changing artifact behavior, reference projects, or any guidance that claims to be validated against real MotherDuck:

```bash
uv run scripts/test_motherduck_artifacts.py
```

Run this when changing use-case skill output contracts or use-case reference guidance:

```bash
uv run scripts/test_codex_use_cases.py
```

For changes to the paired runner or fixtures, run `uv run scripts/behavior_eval.py --dataset evals/paired/examples validate`, the same command with `evals/paired/hard`, and `uv run tests/test_behavior_eval.py`. Use the development split for tuning. Keep private datasets, ratings and traces out of Git and shipped skill text. See [paired evals](docs/paired-evals.md) for live comparisons and dataset versioning.

Run the golden evals before and after merging, splitting, or renaming skills, rewriting descriptions, or adding a launch, and compare with `--baseline` (see `docs/evals.md`):

```bash
uv run scripts/run_skill_evals.py --harness claude --runs 2 --out evals/results/<label>.json --baseline evals/results/<previous>.json
```

## Releasing

- Never hand-edit version numbers or `agent-skills/<version>` watermarks; run `uv run scripts/bump_version.py <X.Y.Z>` so every surface moves together.
- Releases are published by tagging `v<X.Y.Z>` on main; the tag-triggered workflow verifies version consistency before publishing. See `docs/release-process.md`.

## Common Drift Traps

- `README.md`, `CLAUDE.md`, `plugins/motherduck-skills-claude/.claude-plugin/plugin.json`, `.codex-plugin/plugin.json`, and `.agents/plugins/marketplace.json` falling out of sync with `skills/`
- `skills/catalog.json` no longer matching the actual `references/` and `artifacts/` paths
- `motherduck-build-dashboard` reintroducing duplicated `motherduck-create-dive` mechanics
- accidental PostgreSQL-specific claims in SQL examples
- artifacts drifting into local-only behavior when the repo now claims MotherDuck-backed validation
- shipped references accidentally telling plugin users to consult `motherduck-cookbook`
- use-case skills drifting away from the strict raw-JSON contract used by the Codex test harness
- overcommitting to a single connection path when the guidance should stay scenario-based

## When Unsure

- Check `README.md` for the public story.
- Check `ARCHITECTURE.md` for repo invariants.
- Prefer the simpler, more maintainable wording.
- If two skills overlap, keep the shared mechanics in the lower-level skill and let the higher-level skill focus on orchestration.
