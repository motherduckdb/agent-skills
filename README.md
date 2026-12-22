<h1><img src="assets/duck_skills.png" alt="MotherDuck Skills" height="80" align="center" /> MotherDuck Skills</h1>

[![Latest release](https://img.shields.io/github/v/release/motherduckdb/agent-skills)](https://github.com/motherduckdb/agent-skills/releases/latest)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

24 skills for coding agents working with [MotherDuck](https://motherduck.com). Explore a warehouse, write DuckDB SQL, ship a pipeline or build a dashboard. Start with a task in your own words.

> Five loaders and a backfill update the same orders table. Review the write path and show me how to retry a batch safely.

> Our finance team can open a Dive but sees no data. Check the dependencies and explain the missing permissions. Keep this read-only.

> Use motherduck-deploy-blueprints to check which Flights will run if I change just this Dive. Flag any preview that could write to production.

Skills load instructions, references and examples as needed. A connected [MotherDuck MCP server](https://motherduck.com/docs/key-tasks/ai-and-motherduck/mcp-workflows/mcp-setup/) supplies live tools under your account's permissions. The GitHub Copilot CLI and Google Antigravity plugins bundle the hosted server configuration. Other installs can use a connection you already have.

## Install

Choose the install route for your agent. Commands starting with `/` run inside the agent; all others run in your terminal.

| Agent | Install |
| --- | --- |
| Claude Code | `/plugin marketplace add motherduckdb/agent-skills`, then `/plugin install motherduck-skills@motherduck-skills` |
| GitHub Copilot CLI | `/plugin marketplace add motherduckdb/agent-skills`, then `/plugin install motherduck@motherduck-skills` |
| Google Antigravity | `agy plugin install https://github.com/motherduckdb/agent-skills/tree/main/plugins/motherduck-skills-antigravity` |
| Codex | `codex plugin marketplace add motherduckdb/agent-skills`, then open `/plugins` and install **MotherDuck Skills** |
| Gemini CLI | `gemini extensions install https://github.com/motherduckdb/agent-skills` |
| Cursor / VS Code / other agents | Use the Skills CLI below |

The [Skills CLI](https://github.com/vercel-labs/skills) requires Git and [Node.js 22.20+](https://github.com/vercel-labs/skills/blob/main/package.json). Run it without a global install.

```bash
npx -y skills add motherduckdb/agent-skills
```

Pick skills and target agents interactively, or install the full catalog in one command (for example, Cursor):

```bash
npx -y skills add motherduckdb/agent-skills --agent cursor --skill '*' --yes --global
```

Swap `--agent cursor` for `--agent github-copilot` (VS Code / GitHub Copilot) or another supported agent, and omit `--global` for a project-scoped install.

See the [install matrix](docs/install-matrix.md) for updates, verification, and manual installs, and [HARNESSES.md](HARNESSES.md) for native plugin surfaces and discovery paths.

## Work with MotherDuck MCP

1. **Connect once.** Use the bundled OAuth sign-in, an existing MotherDuck app connection or the [setup instructions](skills/motherduck-connect/references/MCP_SETUP.md). For local DuckDB files, use a native client or the [local MCP server](https://github.com/motherduckdb/mcp-server-motherduck). Keep credentials out of prompts and committed files.
2. **Check the target.** Ask the agent to confirm the organization and find a known table. The hosted server can search the catalog, read relevant [Guides](https://motherduck.com/docs/key-tasks/guides/) and check column types before the agent writes DuckDB SQL.
3. **Choose the scope.** Ask for a read-only review, a local change or a deployment. The agent follows the connected tools' approval rules. Opening a Dive, reading its data and triggering a Flight require separate permissions.

For a concrete task, name a skill directly or let the agent select it. For example, `motherduck-explore` finds the orders table and its grain. `motherduck-build-dashboard` turns those verified metrics into a Dive. The agent can reuse the same schema and Guide context.

## Plan a deployment

| Decision | Starting point |
| --- | --- |
| Who writes? | [One read-write Duckling per owner](https://motherduck.com/docs/concepts/compute/reads-and-writes/) can serve multiple connections and databases. Batch through that owner and serialize overlapping refreshes. More tokens share the same compute. |
| Who reads? | Grant a restricted share to a reader account and attach it there. [Bound read scaling](skills/motherduck-connect/references/CONNECTION_GUIDE.md#bound-read-concurrency-and-cost) by measured concurrency, latency, freshness and spend. Replicas may lag a committed batch. |
| Who deploys? | In projects using both tools, [Terraform](https://github.com/motherduckdb/terraform-provider-motherduck) usually owns the platform and [Blueprints](https://github.com/motherduckdb/motherduck-blueprints) the application packages. Give each resource and grant set [one manager](skills/motherduck-security-governance/references/DEPLOYMENT_OWNERSHIP.md). |

Try the [daily revenue project](skills/motherduck-deploy-blueprints/artifacts/daily-aggregate-blueprint/) to see how a Flight publishes a restricted share for a Dive. Follow the [offline walkthrough](skills/motherduck-deploy-blueprints/references/OPERATIONS.md) to check preview names, schedule and data access without using a MotherDuck token.

## Skills Overview

**Utility** skills handle individual operations. **Workflow** skills cover a MotherDuck capability. **Use-case** skills combine them for end-to-end work.

| Skill | Layer | Use it for |
| --- | --- | --- |
| `motherduck-connect` | Utility | Connections, MCP setup, writer concurrency and read scaling |
| `motherduck-cli` | Utility | Terminal queries and file-based Dive/Flight workflows |
| `motherduck-explore` | Utility | Databases, schemas, shares, and sample data |
| `motherduck-query` | Utility | Writing, executing, and optimizing analytical SQL |
| `motherduck-duckdb-sql` | Utility | DuckDB syntax, [trigger queues](skills/motherduck-duckdb-sql/artifacts/trigger_queue_example.py), VARIANT and version limits |
| `motherduck-rest-api` | Utility | Service accounts, tokens, Ducklings, and embed sessions |
| `motherduck-load-data` | Workflow | Bulk ingestion from files, storage, or external systems |
| `motherduck-model-data` | Workflow | Analytical schemas and transformation models |
| `motherduck-manage-guides` | Workflow | Business definitions, reusable context and Guide sharing |
| `motherduck-share-data` | Workflow | Share audiences, grants, table filters, and refresh policy |
| `motherduck-create-dive` | Workflow | Creating, editing, designing, publishing, sharing, or embedding Dives |
| `motherduck-dive-components` | Workflow | Building Dive UIs from a component kit: stat cards, gauges, heatmaps, Sankey, treemaps, timelines, date pickers, brand themes, and custom components |
| `motherduck-create-flight` | Workflow | Running and scheduling Python jobs on MotherDuck |
| `motherduck-deploy-blueprints` | Workflow | [Previewing and promoting packages](skills/motherduck-deploy-blueprints/SKILL.md), importing existing resources and recovering deployments |
| `motherduck-ducklake` | Workflow | DuckLake storage choices and operations |
| `motherduck-security-governance` | Workflow | Permissions, isolation, Agent Chat data residency, Terraform and Blueprints |
| `motherduck-pricing-roi` | Workflow | Flight hours, Duckling and AI usage, plan fit and ROI |
| `motherduck-build-cfa-app` | Use-case | Customer-facing analytics with tenant isolation |
| `motherduck-build-dashboard` | Use-case | A dashboard's analytical story, metrics, and section queries |
| `motherduck-build-malleable-dive` | Use-case | A generated Dive: daily briefing with insights to investigate, and question-to-page answers that viewers can rearrange |
| `motherduck-build-data-pipeline` | Use-case | Recurring ingestion, replay-safe writes and publication |
| `motherduck-migrate-to-motherduck` | Use-case | Migration, reconciliation, cutover, and rollback |
| `motherduck-enable-self-serve-analytics` | Use-case | Governed analytics for internal teams |
| `motherduck-partner-delivery` | Use-case | Repeatable delivery across client engagements |

Browse the [source skills](skills/) or the [machine-readable catalog](skills/catalog.json). For distribution through an agent host, see [loading skills on demand](docs/mcp-integration.md).

## Troubleshooting

- **Skill not discovered:** check that it is installed for the agent you are using, reload the agent, and name the skill explicitly.
- **Hosted MCP signs in but tools fail to load.** Check that the selected account has [an attached database it owns](skills/motherduck-connect/references/MCP_SETUP.md#remote-tools-fail-after-sign-in). A share alone is insufficient.
- **Live queries fail:** verify the MCP server or database connection and its credentials. Skills provide guidance, not account access.
- **PostgreSQL-only syntax:** use `motherduck-duckdb-sql`. PostgreSQL wire compatibility does not change the SQL dialect.

## Evals

Use the [routing suite](docs/evals.md) to check which skills an agent opens. The [paired benchmark](docs/paired-evals.md) measures whether answers improve with the catalog installed or after a skill edit. Both conditions are scored on the same task outcomes.

Run the [public examples](evals/paired/examples/), the [harder set](evals/paired/hard/) and the grader checks without a login or model calls.

```bash
uv run scripts/behavior_eval.py --dataset evals/paired/examples validate
uv run scripts/behavior_eval.py --dataset evals/paired/hard validate
uv run tests/test_behavior_eval.py
```

CI checks the fixtures and graders. Live comparisons are opt-in. See [how to add a harder case](docs/paired-evals.md#add-a-harder-case).

## Contributing

Edit source skills under `skills/`; the `plugins/` directories contain generated packages. See [CONTRIBUTING.md](CONTRIBUTING.md) for checks and package synchronization, [skill authoring](docs/skill-authoring.md) for conventions, and [ARCHITECTURE.md](ARCHITECTURE.md) for catalog rules.

Releases use the [release process](docs/release-process.md) and `scripts/bump_version.py`; do not edit version numbers by hand.

## Resources

- [MotherDuck documentation](https://motherduck.com/docs/)
- [DuckDB documentation](https://duckdb.org/docs/)
- [Agent Skills specification](https://agentskills.io)

## License

[MIT](LICENSE).
