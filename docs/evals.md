# Skill Evals

| Question | What to run |
|---|---|
| Did the agent open an expected skill and follow its guidance? | The [routing regression suite](../evals/golden_tasks.json) below |
| Is the answer better with skills installed? | The [paired behavior benchmark](paired-evals.md) |
| Does an edit help compared with another checkout? | The [catalog comparison](paired-evals.md#compare-two-catalogs) |
| How do we cover a new failure? | [Add a harder case](paired-evals.md#add-a-harder-case) and validate the [public fixtures](../evals/paired/examples/) |
| Where do strong models still fail? | The [hard dataset](paired-evals.md#run-the-hard-dataset) |

Routing is required to pass the public regression suite. A paired benchmark instead scores answers identically in both conditions and records skill use separately. Keep the two scores separate.

The golden eval set checks the catalog end to end on real agent harnesses. Each task is a realistic request with:

- `expect_skills`: the skills an agent may load to handle it (routing passes if it loads any of them)
- `must` / `must_not`: regex checks on the final answer, each with the reason it matters

The suite lives in `evals/golden_tasks.json`. `scripts/validate_skills.py` checks it on every run: unique ids, real skill names, compilable patterns.

## Run

Run it from the repo root after syncing the plugin packages (`uv run scripts/sync_claude_plugin.py`):

```bash
uv run scripts/run_skill_evals.py --harness claude --runs 2 --out evals/results/<label>.json
uv run scripts/run_skill_evals.py --harness codex --model <model> --runs 2
uv run scripts/run_skill_evals.py --harness gemini --runs 2
```

- `claude` loads `plugins/motherduck-skills-claude` with `--plugin-dir` in an empty working directory, with only project settings and no MCP servers, so the user's own plugins and `CLAUDE.md` do not leak in. Skill loads come from `Skill` tool calls.
- `codex` installs the packaged plugin into a clean Codex configuration and runs in an empty Git repository with a read-only sandbox. The use-case runner uses the same isolation. File reads are allowed for loading skill instructions and references. Skill loads are inferred from successful commands reading a named `SKILL.md` or Markdown reference. This includes relative reads after `cd` and explicit brace lists of skills. A wildcard search or directory listing alone does not count.
- `gemini` uses the Gemini CLI with the MotherDuck extension already installed. Skill loads are inferred from tool-call events. This adapter is the least verified; check a `--tasks <one-id> --runs 1` run by hand before trusting a full report.

Tasks ask for answers, not actions, so runs need no MotherDuck credentials and change nothing.

## Read the report

- `routing_accuracy`: share of runs that loaded an expected skill
- `run_pass_rate`: share of runs that routed correctly and passed every check
- per-task `passes/runs`, marked `intermittent` when a task passed only some runs

Compare against an earlier report with `--baseline <report.json>`. The `flips` block lists tasks that regressed or improved. Read flips before the aggregate: a merge that keeps the average flat can still break one contract.

## When to run it

- Before and after merging, splitting, or renaming skills, or rewriting a description. Keep the change only if no task regresses.
- When adding a skill or a launch to the catalog, add at least one task that routes to it and checks its key contract.
- Across model families before a release: at least Claude Code plus one of Codex or Gemini CLI.

Live routing trials consume provider usage and run outside CI. CI validates the task definitions and exercises the paired graders offline.
