---
name: motherduck-build-malleable-dive
description: Build a generative MotherDuck Dive where a Flight writes a daily briefing and question-to-page specs from a semantic catalog, and viewers ask, investigate, and rearrange it.
argument-hint: [briefing-goal]
license: MIT
---

# Build a Malleable Dive

A scheduled Flight generates the daily briefing. When a viewer asks a question, the Dive starts the Flight with `useRunFlight` in `ask` mode, tracks it with `useFlightRun` and opens the returned page by request ID. Python compiles a catalog plan into SQL and writes a JSON spec. The Dive renders that spec with the `motherduck-dive-components` kit, and viewers rearrange it. Use this skill for a daily briefing with insights that drill down, or a Dive that answers new questions with new pages. For one fixed dashboard, use `motherduck-build-dashboard`.

## Start Here: Is a MotherDuck Server Active?

Use the active remote MotherDuck MCP server or local MotherDuck server to verify the relevant schema, grain and keys. Reuse scoped context. For business SQL, call `get_query_guide` when exposed and read only relevant Guides. Resolve ambiguous targets before writes. Without live access, plan from supplied schema and state what remains unverified.

## Interview First

Before writing a recipe, ask the owner who reads the briefing, what they decide, which numbers and targets matter, what explains a change, and which questions they expect to ask. `references/RECIPE_GUIDE.md` has the eight questions. Record answers in the recipe and `questions.json`. When Guide creation is in scope, use topic `briefings/<db>`. When you can't wait for the answers, or the user asked for a plan, list the questions with the assumptions you would use, and continue with the full design. After the first briefing, ask which insight they would act on, which is noise, and what is missing.

## How It Works

The template is in `artifacts/`. A recipe holds everything domain-specific; the rest stays generic:

- `recipes/<name>/domain.py`: the sources to attach, the marts (curated tables), a catalog of datasets, dimensions and measures with descriptions, metrics to watch for change, the fixed daily plan, and context for the model.
- `recipes/<name>/app.json`: brand, theme (a kit theme key or a `makeTheme` brand), example questions, output database, Flight id.
- `python3 artifacts/build.py recipes/<name>` writes `flight/main.py` and `dive/index.tsx`. It inlines the planner rules from the kit's `components.json` and assembles the kit into the Dive. It finds the kit next to this skill, or through `--kit PATH`.

The Flight runs in five modes:

| Mode | What it does |
| --- | --- |
| `briefing` | Plans the page from the recipe's fixed plan. Runs on a schedule. |
| `feedback` | Records viewer events only. |
| `ask` | Plans a page that answers the viewer's question. |
| `investigate` | Plans a drill-down that explains an insight. Its `PARENT` is the page the insight came from. |
| `refresh` | Rebuilds the marts. |

For page generation, the Flight follows these steps. Feedback returns after recording events.

1. **Marts:** briefing and refresh initialize the output tables and build the marts. Viewer requests reuse them.
2. **Plan:** `prompt()` returns a plan through a strict JSON schema whose enums are the catalog ids and the kit's component types.
3. **Compile:** Python validates the plan and compiles it to SQL with bound parameters.
4. **Changes:** a deterministic scan for weekly shifts in the watched metrics.
5. **Probe:** `prompt()` proposes up to three follow-up queries that test why something moved. They're catalog ids too, so Python writes the SQL.
6. **Narrate:** `prompt()` writes the headline, insights, captions, a "so what" line per block, and annotations.
   - It reads the follow-up results, the recipe's Guides, the last briefings' insights and viewer ratings.
   - It marks each insight new, ongoing, worsening, improving or resolved.
   - Every number is checked against the data, and if too many don't match, the narrator retries once.
   - It may ask viewers up to two questions about a date or segment the data can't explain. Their answers become notes on the charts and context for every later analysis.
7. **Publish:** one spec row in `<db>.main.dive_specs`. The run, its model calls, its insights and any viewer feedback go to the log tables. After a briefing, the Flight updates a memory Guide.

The Dive learns from use:
- Viewer ratings and chart-type switches reach the Flight with the next run, because a Dive can't write.
- The chart types viewers keep choosing become the defaults.
- Viewers answer the briefing's questions or pin a note to any chart; notes explain later movements and appear on every chart that shows that date or value.
- A Memory page shows the insight timeline, questions, viewer actions and prompt versions.

`references/LEARNING_LOOP.md` covers the tables, Guides, feedback and `eval.py`.

One Flight can serve several boards: dashboards for different audiences on the same data, such as a daily team view and a monthly leadership view. Each board has its own morning page, memory and Dive, and they all share the marts, viewer notes and Guides. `references/RECIPE_GUIDE.md` covers `BOARDS`.

The Dive reads specs and memory tables. Boards share notes, source access and the Flight owner's authority. Separate audiences with different permissions into separate recipes, output databases and Flights. Review prompts, logs and feedback for sensitive data before granting any reader access. Run a briefing to initialize the schema and marts before enabling questions or feedback.

## Workflow

1. Explore the data and write the recipe. Copy `artifacts/recipes/nyc-311` (public `sample_data`), then follow `references/RECIPE_GUIDE.md`.
2. Consult the available Dive and Flight runtime guides before authoring. Build in a writable project copy with the component kit. A local `MODE=briefing` run still writes to MotherDuck and incurs AI usage. Verify the target and budget before running. For offline work stop at compilation and report unchecked behavior. For a full evaluation see `references/EXECUTION_REFERENCE.md`.
3. For an authorized deployment, consult `get_flight_guide` first when available. Start unscheduled, follow `references/EXECUTION_REFERENCE.md` and verify one cloud run and its logs. Schedule only when requested. Avoid overlapping mart refreshes.
4. Put the Flight id in `app.json`, rebuild, and preview with `motherduck dive watch recipes/<name>/dive`. Test the briefing, one question, one Investigate click and Arrange mode.
5. When MotherDuck MCP is available, call `get_dive_guide` before writing Dive code and before every `save_dive`, `update_dive`, or `edit_dive_content`. Before `save_dive` or `update_dive`, follow the review step that `get_dive_guide` sets for your client: when it asks you to show the final source or preview and get the user's go-ahead, do that once, unless the user already said to save without review.

For a full live evaluation, check that
- the briefing, a question and an investigation each render in the preview with no compile or query errors;
- the eval baseline exists;
- the page's number check passes;
- at least one headline number matches a hand-written query.

To let others use the Dive, they need `read` on the Dive (new Dives are private: `GRANT READ ON DIVE '<dive_id>' TO ROLE <role>`, or `grant_access` with `resource_type: "dive"`), read access to the required output tables, and `run` on the Flight. The owner grants `run` (`grant_access` over MCP, or `GRANT RUN ON FLIGHT '<flight_id>' TO ROLE <role>`). Recommend the grantees and grant only after the user confirms; a request to share a Dive is not that confirmation.

For answer, review, or planning requests, stop at the requested recipe, plan, or design. For build requests, preview and validate within the authorized environment. Ask before destructive replacement or a broader rollout.

When this skill produces a native DuckDB (`md:`) connection, watermark it with `custom_user_agent=agent-skills/3.8.0(harness-<harness>;llm-<llm>)`. If metadata is missing, fall back to `harness-unknown` and `llm-unknown`. The template engine reads them from `MOTHERDUCK_AGENT_HARNESS` and `MOTHERDUCK_AGENT_LLM`.

## Rules That Keep It Safe

- The model names only catalog ids and component types; Python writes all SQL, with filter values as bound parameters. Never let a model write SQL that the Flight or the Dive runs.
- Every run uses the Flight owner's token. The engine validates each config value a caller can pass: the mode, id formats, a 600-character prompt cap, and ISO dates.
- Highlights, annotations, and marker series survive only if they exist in the block's data.
- The Dive never runs SQL from a spec; the Source panel's SQL is display text.
- Viewer feedback reaches the database only through the Flight, which validates every event.
- The viewer's layout lives in `useDiveState('layout')` per page and overrides the generated layout. The open page's question and headline go to `useDiveState('context')`, which the Dive's AI Chat reads.

## Output

For a full engagement, show the recipe (sources, marts, catalog, daily plan), how a viewer question starts the Flight via `useRunFlight`, the validated numbers, the saved IDs and URLs, and any unconfirmed grants. For explicit JSON requests, return raw JSON in the requested schema. Use the [default JSON contract](references/EXECUTION_REFERENCE.md#structured-output) for a full plan when no schema was supplied.

## References

- `references/RECIPE_GUIDE.md` -- writing `domain.py` and `app.json`, catalog descriptions, the spec checklist, custom components
- `references/SPEC_CONTRACT.md` -- the spec the Flight writes and the Dive renders
- `references/LEARNING_LOOP.md` -- log tables, memory, Guides, viewer feedback, the analyst step, the number check, `eval.py`
- `references/EXECUTION_REFERENCE.md` -- local runs, evals, deploy commands, structured output

## Related Skills

Load related skills only for missing capabilities; reuse established context.

- `motherduck-dive-components` for the component kit, themes, brand themes, and custom components
- `motherduck-create-flight` for Flight scheduling, secrets, run grants, and the Flight Explainer
- `motherduck-create-dive` for the Dive runtime contract, saving, sharing, and embedding
- `motherduck-explore` and `motherduck-query` for the data behind the catalog
- `motherduck-cli` for `flight push`, `dive watch`, and `dive push`
