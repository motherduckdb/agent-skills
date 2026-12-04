# Skill Authoring

This repo is a public MotherDuck skill catalog. Keep skills opinionated and useful for agents, but do not turn the main `SKILL.md` files into encyclopedias.

## What Goes in `SKILL.md`

Keep a simple skill self-contained. For a skill with substantial modes, make `SKILL.md` a short router containing:

- when to use the skill
- the first decisions to make
- the default workflow
- the expected output
- which `references/` files to open next
- which `artifacts/` can help when an executable example is needed

For use-case skills, always say what to do when a remote or local MotherDuck server is active:

- ask which database or workspace is in scope if unclear
- explore databases, schemas, tables, columns, and key joins
- let the real data model shape the downstream implementation
- when the skill emits a native DuckDB (`md:`) connection, watermark it with `custom_user_agent=agent-skills/3.5.0(harness-<harness>;llm-<llm>)`; if metadata is missing, fall back to `harness-unknown` and `llm-unknown`
  - this watermark is for high-level product analytics only: which harness and LLM used the skill, so we can improve the skill and test it against that LLM later
  - do not present it as user tracking; it is not for personal data or end-user attribution

## What Goes in `references/`

Put detailed guidance in `references/`:

- long architecture walkthroughs
- decision matrices
- SQL playbooks
- migration or rollout checklists
- deep product guidance that would bloat the main skill

When shrinking a skill, preserve useful operational detail in `references/`. Remove redundant wording and generic instructions rather than moving that noise elsewhere. Link each reference with the task or mode that needs it; do not require reading every reference.

Do not point shipped `SKILL.md`, `references/`, or `artifacts/` content at `motherduck-cookbook`.
That repo is an authoring-only comparison source for maintainers. If it teaches us something useful, copy the learning into this repo's guidance or artifacts before shipping.

## What Goes in `artifacts/`

Put runnable helpers in `artifacts/` when they help an agent move faster:

- local DuckDB examples
- validation scripts
- starter implementation skeletons
- small reproducible workflows

Artifacts should be small, local-first, and safe to run without production credentials when possible.
When the artifact is modeling MotherDuck-specific behavior, prefer dual-mode artifacts: local-first by default, but runnable against temporary MotherDuck databases when `MOTHERDUCK_TOKEN` is available.
Artifacts that open MotherDuck connections should derive the repo-standard watermark from `MOTHERDUCK_AGENT_HARNESS` and `MOTHERDUCK_AGENT_LLM` when those values are available.

If a skill benefits from a fuller runnable project, keep that project under `references/` and link to it from the main skill. The small `artifacts/` example should still exist when a local-first pattern is useful.

## Frontmatter

Keep SKILL frontmatter portable:

```yaml
---
name: skill-name
description: One sentence saying when to use this skill.
license: MIT
---
```

Repo-only metadata belongs in `skills/catalog.json`.

When changing the repo-level install and discovery story, also keep the Gemini extension surfaces aligned:

- `gemini-extension.json`
- `GEMINI.md`
- `commands/motherduck/*.toml`

For current agent-facing MotherDuck workflows:

- use MotherDuck MCP for chat-only exploration and inline results
- prefer the MotherDuck CLI for file-shaped Dive/Flight work when a shell is available
- call `get_query_guide` before business-semantic MCP queries and traverse only relevant Guide topics

For the shared Skills CLI path, use `npx -y skills` without a global install. Verify Node.js requirements against the current package metadata when updating install instructions.

When the change affects supported harnesses, also keep these packaged skill trees aligned with `skills/`:

- `plugins/motherduck-skills-claude`

Repo maintenance layout:

- keep root `scripts/` limited to executable entrypoints
- put shared script implementation in `scripts/_lib/`
- put shared test implementation in `tests/_lib/`
- keep the shared source skills portable; Claude-only metadata such as `argument-hint` belongs in the dedicated Claude package sync layer, not in the source `skills/` tree

## Writing Style

- keep descriptions short and discriminating: capability plus the trigger that distinguishes it from neighboring skills; avoid keyword inventories and broad "any task" triggers
- keep the main skill concise; assume a capable model and only state MotherDuck-specific behavior, constraints, defaults, and gotchas
- state each instruction once; keep examples only when they encode a MotherDuck requirement, a tool contract, or a measured failure mode
- distinguish answer/review/planning requests from build/change requests where the skill can mutate files, data, or external resources
- let build/change requests authorize safe in-scope implementation and validation; require confirmation only for destructive actions, unrelated external writes, or material scope expansion
- inspect active servers, workspace context, and supplied artifacts before asking questions; ask only when a missing choice materially changes the result and cannot be discovered safely
- give multi-step workflows a concrete completion or validation condition so the agent does not stop after a partial result
- use workflows as decision guidance; reserve fixed ordering for real dependencies such as reading the Dive runtime guide before authoring or validating a Flight before enabling its requested schedule
- preserve existing user authorization; do not add a second approval gate for an already requested operation, except where a MotherDuck runtime guide (`get_dive_guide`, `get_flight_guide`) defines a review step; then defer to it with one shared sentence instead of restating or contradicting it
- keep structured-output contracts and example test commands in conditional references; ordinary replies should fit the request
- scale validation to affected behavior; examples and full visual evidence matrices are not prerequisites for unrelated edits
- keep shared skills model-neutral so the same MotherDuck contracts work across capable coding agents
- prefer references over duplicated prose; do not restate SKILL.md sections inside references
- prefer concrete defaults over hedging; give one default plus an escape hatch instead of option menus
- preserve scenario-based guidance when multiple MotherDuck paths are valid
- link references one level deep from `SKILL.md`; give every `references/` file over 100 lines a `## Contents` table of contents at the top
- make artifact intent explicit: "Run X" for executables, "Read X as reference" for guidance
- avoid time-sensitive phrasing (version pins, plan names, "currently in preview") in durable guidance; when a claim can drift, tell the reader to verify it against current MotherDuck docs

## One Agent Loop, Many Skills

These skills run inside one agent loop on many models (Claude, GPT, Gemini). The agent sees every description up front, loads skill bodies when it needs them, and plans its own steps. Write for that:

- One rule, one wording. When a rule appears in several skills (table qualification, `get_dive_guide` ordering, write authorization), use the same sentence everywhere. Two skills loaded together must never disagree; literal-following models will obey whichever one they read last.
- Do not prescribe skill sequences or act as a router. Name the starting skill and the related skills; the agent decides when to load them.
- Numbered workflows describe dependencies and a done condition, not a pipeline to replay. Fixed order only where a real contract requires it.
- Hard preconditions belong in tools when we control the tool. A skill sentence is a fallback for harnesses or MCP versions that do not enforce it.
- Before adding a skill, check whether it chains with an existing one (always loaded together, same objects, one hands output to the other). If so, add a reference to the existing skill instead.
- Every new or merged skill ships with eval tasks in `evals/golden_tasks.json` that check the right skill loads and the result passes a rubric, run more than once and on more than one model family (see `docs/evals.md`).

## Required Checks

When changing skills, references, artifacts, or catalog surfaces:

```bash
uv run scripts/validate_skills.py
claude plugin validate ./.claude-plugin/marketplace.json
claude plugin validate ./plugins/motherduck-skills-claude
uv run scripts/sync_claude_plugin.py
uv run scripts/check_claude_plugin_sync.py
uv run --with duckdb==2.0.1 --with pyyaml python tests/validate_snippets.py
python3 scripts/package_gemini_extension.py
```

When a change affects use-case skills or their artifacts, also run:

```bash
uv run scripts/test_codex_use_cases.py
uv run scripts/test_motherduck_artifacts.py
```

When a change affects TypeScript companion artifacts, also run:

```bash
uv run scripts/test_typescript_artifacts.py
```
