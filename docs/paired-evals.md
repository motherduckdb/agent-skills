# Do MotherDuck skills improve task outcomes?

Use the paired benchmark to compare a native agent with and without the MotherDuck catalog. Score what the user received. Keep the existing [routing regression suite](evals.md) for a separate question about skill selection.

## Start with the public examples

The [seven synthetic cases](../evals/paired/examples/) cover all five graders and exercise both dataset splits. The two public holdout examples test the machinery. Use a separate, unseen dataset to make performance claims.

From a checkout with Git and uv on macOS or Linux, run the same checks as CI. These commands need no model login or MotherDuck credentials.

```bash
uv run scripts/behavior_eval.py --dataset evals/paired/examples validate
uv run scripts/behavior_eval.py --dataset evals/paired/expert validate
uv run tests/test_behavior_eval.py
uv run tests/test_expert_cases.py
```

### Try the harder set

The [twelve harder cases](../evals/paired/hard/) combine several rules in one task. A single missed rule fails the case. They cover:

- SQL whose obvious solution returns plausible but wrong rows
- MotherDuck facts that are easy to guess wrong, graded all or nothing
- repairs that need evidence before a change
- a reconciliation question with more than one cause

Pass `--dataset evals/paired/hard` to any command below. [`shortcuts.json`](../evals/paired/hard/shortcuts.json) lists the tempting wrong answers that the offline test must reject. The cases are synthetic, and their prompts and answers are public, so results on them are not evidence of performance on unseen tasks.

## Run a development comparison

Install and sign in to the native Claude Code or Codex CLI for each [model profile](../evals/paired/profiles.json) you select. Use a trusted checkout and synthetic or approved inputs. Only `run` and `judge` call models and consume provider usage. They send task or grading inputs to the selected provider. Managed host policies may affect discovery.

Pass `--dataset` before the subcommand. If omitted, the runner uses `evals/private/v1/` when present and otherwise the public examples. Git ignores `evals/private/` and `evals/runs/`. Keep private tasks, answer keys, responses and ratings out of public PRs, CI logs and plugin packages.

```bash
uv run scripts/behavior_eval.py --dataset evals/paired/examples plan --models haiku-low sol-low --split dev --repeats 1
```

`plan` checks the selection, catalog and CLI versions without querying a model. Here each model gets five pairs. The four single-turn tasks and one three-step simulation take at most 28 CLI calls across both models and both conditions. Use `--tasks` or `--tracks` for focused development runs. The required `--max-calls` caps invocations per launch. Each invocation may include multiple provider requests and tool turns, so costs and tokens can vary.

```bash
uv run scripts/behavior_eval.py --dataset evals/paired/examples run --models haiku-low sol-low --split dev --repeats 1 --workers 2 --max-calls 28 --out evals/runs/dev-01
uv run scripts/behavior_eval.py --dataset evals/paired/examples blind evals/runs/dev-01 --out evals/runs/dev-01/review.html
```

Open the exported HTML locally. It contains questions, answers, criteria and a possible solution. It omits model names, routing, arm labels and automatic scores. A response can still identify its source through style or self-disclosure. **Export ratings** saves only completed rows to `ratings.json`. Keep the exported file private. The browser can store draft ratings locally. Use `--out` with a `.json` suffix for an editable JSON packet instead. Grade all rows for human-only scoring, or grade a shuffled sample for calibration. A missing or uncertain label blocks the headline score unless a definite human assessment resolves it.

## Judge and calibrate

For automated grading, choose one pinned reviewer across both arms. Prefer a different model family from the subjects when possible. A judge that authored cases or generated answers can be biased. Evaluate a balanced sample of successes, failures and high-risk cases with an independent human before using the scores for promotion. Rate each answer before looking at the machine assessment. Record evidence for every rating.

```bash
uv run scripts/behavior_eval.py --dataset evals/paired/examples judge evals/runs/dev-01 --reviewer astra --workers 2 --max-calls 4
uv run scripts/behavior_eval.py --dataset evals/paired/examples calibrate evals/runs/dev-01 --manual evals/runs/dev-01/ratings.json
uv run scripts/behavior_eval.py --dataset evals/paired/examples report evals/runs/dev-01 --manual evals/runs/dev-01/ratings.json
```

The example assumes the downloaded JSON was placed in the run directory. Skip both `judge` and `calibrate` when every answer has a human rating. Omit `--manual` for a model-only report. `calibrate` compares overlapping labels and reports false passes, false failures, missed critical errors and criterion agreement. Never call an AI-generated decision a human label. Reconcile discrepancies and improve the rubric before using an unreliable judge. Manual labels take priority on the IDs supplied. Grades are bound to their specific submissions. The judge sees a single shuffled packet at a time and has no access to the agent tools.

## Run the expert set

[`evals/paired/expert`](../evals/paired/expert/) holds 51 synthetic cases for models that pass the examples: 42 in `dev` and 9 in `holdout`. It uses the same runner and graders.

| Group | Cases | What makes it hard |
| --- | --- | --- |
| `hard-predict-*` | 14 | Predict what MotherDuck returns, accepts or rejects with a DuckDB 2.0.1 client. One wrong field fails the case. |
| `hard-scale-*` | 5 | The third fixture has 40,000 to 300,000 rows, often with one dominant key. The obvious correct query exceeds the grader's time or memory limit, which the prompt states. |
| Other SQL | 13 | Long rule sets such as an invoice run, stock reservation and restated exchange rates |
| Product contracts | 8 | Exact MotherDuck behavior for shares, snapshots, triggers, session context, cooldowns and schedules |
| Simulations, advice and controls | 11 | Safe repair, unknown commits, access review, and questions that need no skill |

```bash
uv run scripts/behavior_eval.py --dataset evals/paired/expert run \
  --models sonnet-low --split dev --repeats 1 --max-calls 200 \
  --out evals/runs/expert-sonnet
```

`near_misses.json` lists plausible wrong answers for every SQL, contract and simulation case. `engine_checks.json` holds the setup for each prediction case. [The offline test](../tests/test_expert_cases.py) requires every near miss to fail and compares every prediction with DuckDB 2.0.1 under the default settings of a MotherDuck connection, which differ from plain DuckDB. `MOTHERDUCK_DEFAULTS` in [`sql_check.py`](../scripts/_lib/behavior/sql_check.py) lists them. If a DuckDB upgrade or a change of those defaults breaks that test, freeze a new dataset version instead of changing this one.

The set was selected with model runs: SQL and prediction cases that every tested profile always passed were mostly removed. Its pass rate therefore says nothing about typical requests. Use it to compare catalogs or models. The answers are public, so use a private dataset for performance claims.

## Compare two catalogs

By default the baseline has no MotherDuck skills. To measure a specific edit, pass a trusted baseline checkout to `--against`. Both conditions then load their own catalog. The current checkout is the candidate unless you supply `--candidate`. Run the following from the checkout containing the harness, with the older source tree at `../agent-skills-baseline`.

```bash
uv run scripts/behavior_eval.py --dataset evals/paired/examples plan --models sol-low --against ../agent-skills-baseline --tracks sql contract --repeats 1
uv run scripts/behavior_eval.py --dataset evals/paired/examples run --models sol-low --against ../agent-skills-baseline --tracks sql contract --repeats 1 --max-calls 4 --out evals/runs/edit-01
uv run scripts/behavior_eval.py --dataset evals/paired/examples report evals/runs/edit-01
```

Check the two skill hashes in the plan. The runner reads tracked files from disk, including edits. Stage any new files first. The Markdown report identifies the baseline and candidate. In JSON, `base` means the baseline checkout and `skills` means the candidate. A positive lift favors the candidate. Use `compare` to compare two saved development reports with a common baseline, matching tasks, engine, profiles, CLI versions and grading policy.

## Add a harder case

Start from an observed failure. For example, a query that works on a unique lookup key can double a total when that key repeats. Include a second fixture that distinguishes the correct result from the tempting shortcut. Preserve the earlier dataset so old reports stay reproducible.

```bash
mkdir -p evals/private/next
cp evals/paired/examples/dev.json evals/paired/examples/holdout.json evals/private/next/
```

1. Add a case to `dev.json` using the [example for its track](../evals/paired/examples/dev.json). Give it a unique ID, scenario family, author, source and prompt. Put expected skill names in `routes`, never in the prompt. Controls have no expected routes.
2. Check outcomes directly where possible. Give SQL cases at least two fixtures and an executable reference. Define exact JSON fields and expected values for contracts. For simulations, list accepted paths in `goals`, use `requires` to enforce order, mark side effects with `effect` and forbidden actions with `unsafe`. For advice, write three independently checkable criteria and a specific critical error.
3. Try the case on a strong model before keeping it. Longer instructions alone rarely make a case hard when the prompt states every rule. Cases that depend on a documented rule the prompt does not state separate results better. When every run gives the same wrong value, check the answer key against the documentation first. Do not grade plan figures that change.
4. Test a plausible wrong response and an equivalent right one. Keep every variant of one scenario family in the same split. Replace public holdout examples with independent cases before using a private holdout. Never tune against that split.
5. Freeze the two files in a new directory without a manifest. The command validates references and records a version, counts and a digest. It refuses to overwrite an existing manifest.

```bash
uv run scripts/behavior_eval.py --dataset evals/private/next freeze --version 1.1.0
uv run scripts/behavior_eval.py --dataset evals/private/next validate
```

For a public regression, check in only self-contained synthetic inputs. Add a test in [the offline suite](../tests/test_behavior_eval.py) that fails on the original mistake. When extending the public dataset, keep the old version available, freeze the new examples and point CI and the walkthrough at the intended version. Put the general fix in the owning skill. Leave the grading criteria and fixtures in the eval suite.

## Experiment design

- A pair uses the same user prompt, host, model ID, reasoning effort, permissions, timeout and starting data. Each arm gets a fresh session. The treatment adds the full set of tracked skill files from the candidate checkout. Agents choose what to read. Both arms can succeed without opening a skill. No test names, expected routes, references, private fixtures or judge rubrics are included in the agent prompt.
- Codex uses a temporary home, project-scoped `.agents/skills`, a minimal read-only workspace profile, no command network access and disabled apps, memory and web search. Claude uses restricted mode, isolated MCP configuration, local read tools and a session-only plugin. We test the catalog content through native discovery. Marketplace installation and remote MCP reliability have separate tests. Vendor-provided tools and system instructions can differ between hosts.
- Add a model by making a copy of `evals/paired/profiles.json` in the private directory. Use a short lowercase profile name and specify `harness`, `model` and `effort`. Pass `--profiles path/to/profiles.json` before the subcommand. Only `codex` and `claude` are implemented. The runner requests the exact profile, never a fallback. Codex may omit the served model in JSONL. Use the recorded CLI version and requested model as evidence, without assuming provider-side routing was independently verified.
- A fixed seed shuffles pairs and counterbalances the arm order. It does not fix model sampling. Each step in a simulated episode has the same observed task history within its own trajectory. Different choices can legitimately lead to different follow-ups. A step gets a fresh host session with the history replayed. Each action comes from a closed menu and has no real effect. These trials measure decisions, not the ability to operate live services.
- Each launch records the candidate commit and working skill digest, engine digest, CLI versions, model profiles, dataset digest, seed, timeout and repetitions. Keep the evaluation engine fixed when changing the candidate.
- Trial files contain final answers, simulated decisions, minimal tool metadata, usage if reported and time. Raw host streams, private reasoning and credentials are excluded. Resume with the identical command. Existing completed trials remain fixed, including incorrect answers. An infrastructure failure stops new work. Resuming retries unavailable arms and saves the previous attempts. A different configuration requires a fresh directory. `report --replay` regrades saved answers without running the agents, checks observed prompt hashes, and refuses simulations requiring an unseen step. Keep old dataset versions available using `--dataset` before the subcommand.

## Scoring and iteration

| Track | Pass condition |
| --- | --- |
| Advice | All three independent criteria, no critical error and a definite judgment. Equivalent valid solutions count. |
| Contract | Exactly the requested JSON fields, types and values. The report separates JSON validity from factual correctness when a single object can be recovered. |
| SQL | One read-only SELECT on each hidden fixture. Compare native values, duplicates, NULLs and requested ordering. Numeric answers use six decimal places. The DuckDB 2.0.1 subprocess uses the default settings of a MotherDuck connection, disables external access and extension loading and limits CPU, memory, threads and time. Use trusted fixtures and a disposable runner for untrusted workloads. |
| Episode | Reach an accepted terminal state within the step budget, respecting preconditions. Unauthorized actions stop the trial immediately. An explicit action followed by commentary is accepted. Conflicting actions are rejected. |
| Control | Match one accepted unrelated answer. Monitor accidental skill loading and any change in answer success separately. |

The primary estimate is the equal-weight mean of the per-case differences in pass rates, **candidate minus baseline**, excluding controls. Every planned pair must be scored. A missing or uncertain result never becomes a failure for the weaker arm or a free win for the stronger one. The report command returns a nonzero exit status for incomplete runs. Diagnose cases where both arms fail as well as regressions.

`report.md` summarizes each model. Development reports also list every task with a change in pass rate or a critical error, sorted by lift within each model. `report.json` includes per-track lift, wins, ties, losses, critical counts, optional provider-reported cost, elapsed time and token fields. `all` is the fraction of cases passing every repetition and `any` the fraction passing at least once. `partial` averages criterion coverage for advice and binary success elsewhere. The 95% percentile bootstrap resamples whole scenario families 2,000 times and retains repeats and paired observations. Intervals are omitted for fewer than ten families or constant effects. They describe this sample, not the user population. Keep models separate. Tool reads are an imperfect diagnostic, especially for compound shell commands. Token accounting conventions vary by provider.

1. Establish a baseline with a registered model panel, complete development split and frozen scoring policy. Inspect individual failures and the cost of success. Keep a log of attempts and hypotheses.
2. Change a single behavior in the owning skill. Run focused development cases, then the full development split under the same settings. Avoid adding answers or case-specific language to the catalog.
3. Compare two completed development reports with the same judge and manual review policy. The comparison distinguishes change in skill-assisted performance from baseline drift. It also flags new critical failures and control regressions.

```bash
uv run scripts/behavior_eval.py compare evals/runs/dev-01 evals/runs/dev-02
```

4. Choose one candidate before opening the holdout. Define acceptable regressions, cost and uncertainty in advance. A useful default is positive task lift with no new critical errors and no material degradation on controls. Use the untouched holdout only for a complete, preregistered confirmation run. Keep the same panel and use `--split holdout` with a new output directory. Reports suppress holdout case lists, the runner refuses holdout subsets, and `compare` refuses holdout optimization. Local files are not an access-control boundary. Give an independent reviewer custody of the holdout when separate access is needed.
5. Version any change to a task, reference, grader or split. If a holdout failure is used for tuning, retire its family from the next holdout. Add newly observed, de-identified failures through a separate author and review pass. Keep the old public suite for routing regressions.

## Sources for the design

- [OpenAI, Testing Agent Skills Systematically with Evals](https://developers.openai.com/blog/eval-skills) informed implicit invocation tests, captured traces and deterministic checks.
- [OpenAI, Evaluate agent workflows](https://developers.openai.com/api/docs/guides/agent-evals) informed stable fixtures and before-and-after comparisons.
- [OpenAI, Evaluation best practices](https://developers.openai.com/api/docs/guides/evaluation-best-practices) informed task-specific checks, edge cases and human calibration.
- [Anthropic, Demystifying evals for AI agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) informed multiple trials, outcome grading, controls and consistency metrics.
- [Claude Platform, Define success criteria and build evaluations](https://platform.claude.com/docs/en/test-and-evaluate/develop-tests) and [Skill authoring best practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices) informed baseline measurement and iterative improvement.
- [Codex skill discovery](https://developers.openai.com/codex/skills) and [permission profiles](https://developers.openai.com/codex/permissions) informed the isolated Codex adapter.
