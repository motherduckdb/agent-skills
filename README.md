# MotherDuck Skills

[![Latest release](https://img.shields.io/github/v/release/motherduckdb/agent-skills)](https://github.com/motherduckdb/agent-skills/releases/latest)
[![Validation](https://github.com/motherduckdb/agent-skills/actions/workflows/validate-skills.yml/badge.svg?branch=main)](https://github.com/motherduckdb/agent-skills/actions/workflows/validate-skills.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**Teach your coding agent how to work with [MotherDuck](https://motherduck.com).**

24 skills that cover the path from a first query to a production app: explore a warehouse, write DuckDB SQL that runs on MotherDuck, load and model data, schedule jobs, build dashboards, and control access. Each skill holds the rules, limits, and examples an agent needs for that job, and loads only when the task calls for it.

[Install](#install) · [What to ask](#what-to-ask) · [Skills](#skills) · [Connect your data](#connect-your-data) · [Troubleshooting](#troubleshooting) · [Contributing](#contributing)

## Install

In Claude Code, run:

```text
/plugin marketplace add motherduckdb/agent-skills
/plugin install motherduck-skills@motherduck-skills
```

For other agents, commands that start with `/` run inside the agent. The rest run in your terminal.

| Agent | Install |
| --- | --- |
| Codex | `codex plugin marketplace add motherduckdb/agent-skills`, then open `/plugins` and install **MotherDuck Skills** |
| GitHub Copilot CLI | `/plugin marketplace add motherduckdb/agent-skills`, then `/plugin install motherduck@motherduck-skills` |
| Gemini CLI | `gemini extensions install https://github.com/motherduckdb/agent-skills` |
| Google Antigravity | `agy plugin install https://github.com/motherduckdb/agent-skills/tree/main/plugins/motherduck-skills-antigravity` |
| Cursor | `npx -y skills add motherduckdb/agent-skills --agent cursor --skill '*' --yes --global` |
| VS Code | `npx -y skills add motherduckdb/agent-skills --agent github-copilot --skill '*' --yes --global` |
| Any other agent | `npx -y skills add motherduckdb/agent-skills`, then pick your skills and agent |

The `npx` commands use the [Skills CLI](https://github.com/vercel-labs/skills), which needs Git and [Node.js 22.20+](https://github.com/vercel-labs/skills/blob/main/package.json). Omit `--global` to install for one project. The [install matrix](docs/install-matrix.md) covers updates and manual installs, and [HARNESSES.md](HARNESSES.md) shows how to verify each one.

## What to ask

Describe the task in your own words. Your agent picks the skills, or you can name one.

| Job | Try |
| --- | --- |
| Explore | "Find the orders table, check its grain, and tell me which joins are safe." |
| Fix SQL | "This query is slow on MotherDuck. Find out why and rewrite it." |
| Load data | "Five loaders and a backfill update the same orders table. Review the write path and show me how to retry a batch safely." |
| Build a dashboard | "Build a dashboard for weekly active customers, with a trend and a breakdown by plan." |
| Ship an app | "Design customer-facing analytics for 200 tenants, with each customer's data isolated." |
| Fix access | "Our finance team can open a Dive but sees no data. Explain the missing permissions. Keep this read-only." |
| Deploy | "Use motherduck-deploy-blueprints to check which Flights will run if I change this Dive. Flag any preview that could write to production." |
| Migrate | "Plan our move from Postgres, with validation queries and a rollback step." |

## Skills

Four MotherDuck terms appear throughout. A **Dive** is an interactive data app built on live SQL. A **Flight** is a Python job that runs on MotherDuck. A **Guide** holds business definitions and conventions that agents read before they query. A **Duckling** is the compute that runs your queries.

**Utility** skills handle one operation, **Workflow** skills cover one MotherDuck capability, and **Use-case** skills combine them for end-to-end work.

### Connect and query

| Skill | Layer | Use it for |
| --- | --- | --- |
| `motherduck-connect` | Utility | Connections, MCP setup, writer concurrency, and read scaling |
| `motherduck-cli` | Utility | Terminal queries and file-based Dive and Flight work |
| `motherduck-explore` | Utility | Databases, schemas, shares, and unexpected row counts |
| `motherduck-query` | Utility | Writing, fixing, and speeding up analytical SQL |
| `motherduck-duckdb-sql` | Utility | DuckDB syntax, transactions, [trigger queues](skills/motherduck-duckdb-sql/artifacts/trigger_queue_example.py), and version limits |

### Load, model, and share

| Skill | Layer | Use it for |
| --- | --- | --- |
| `motherduck-load-data` | Workflow | Files, cloud storage, dataframes, and incremental changes |
| `motherduck-model-data` | Workflow | Analytical schemas and transformation models |
| `motherduck-manage-guides` | Workflow | Business definitions and reusable context |
| `motherduck-share-data` | Workflow | Share audiences, grants, table filters, and refresh policy |
| `motherduck-ducklake` | Workflow | DuckLake storage choices and operations |
| `motherduck-build-data-pipeline` | Use-case | Recurring ingestion, safe retries, and publication |
| `motherduck-migrate-to-motherduck` | Use-case | Migration, reconciliation, cutover, and rollback |

### Build dashboards and apps

| Skill | Layer | Use it for |
| --- | --- | --- |
| `motherduck-create-dive` | Workflow | Creating, editing, publishing, sharing, and embedding Dives |
| `motherduck-dive-components` | Workflow | A React component kit for Dives, from stat cards to Sankeys, with brand themes |
| `motherduck-build-dashboard` | Use-case | A dashboard's story, metrics, and section queries |
| `motherduck-build-malleable-dive` | Use-case | A daily briefing Dive that answers viewers' questions |
| `motherduck-build-cfa-app` | Use-case | Customer-facing analytics with tenant isolation |

### Automate, govern, and roll out

| Skill | Layer | Use it for |
| --- | --- | --- |
| `motherduck-create-flight` | Workflow | Running, scheduling, and debugging Python jobs |
| `motherduck-deploy-blueprints` | Workflow | [Previewing and promoting](skills/motherduck-deploy-blueprints/SKILL.md) Flights, Dives, and Guides from Git |
| `motherduck-rest-api` | Utility | Service accounts, tokens, Ducklings, and embed sessions |
| `motherduck-security-governance` | Workflow | Permissions, isolation, data residency, and Terraform |
| `motherduck-pricing-roi` | Workflow | Cost estimates, usage attribution, and ROI |
| `motherduck-enable-self-serve-analytics` | Use-case | Governed analytics for internal teams |
| `motherduck-partner-delivery` | Use-case | Repeatable delivery across client projects |

Browse the [source](skills/) or the [machine-readable catalog](skills/catalog.json). Planning a production setup? Start with [who writes, who reads, and who deploys](docs/deployment-planning.md).

## Connect your data

Skills give your agent knowledge. Access to your data comes from a connection you control.

1. **Connect.** Add the [MotherDuck MCP server](https://motherduck.com/docs/key-tasks/ai-and-motherduck/mcp-workflows/mcp-setup/) and sign in with your account. The GitHub Copilot CLI and Google Antigravity plugins include its configuration. The [setup guide](skills/motherduck-connect/references/MCP_SETUP.md) covers other clients. For local DuckDB files, use a native client or the [local MCP server](https://github.com/motherduckdb/mcp-server-motherduck).
2. **Check the target.** Ask the agent to confirm the organization and find a table you know. It can then search the catalog, read relevant [Guides](https://motherduck.com/docs/key-tasks/guides/), and check column types before it writes SQL.
3. **Set the scope.** Ask for a read-only review, a local change, or a deployment. The agent works under your account's permissions and follows the connected tool's approval rules. Opening a Dive, reading its data, and triggering a Flight each need their own permission.

Keep credentials out of prompts and committed files. The skills read tokens from environment variables such as `MOTHERDUCK_TOKEN`. Native DuckDB connections they create carry a tag with the skills version, agent name, and model name, which you can see in your query history. The tag contains no prompts or conversation text.

## Troubleshooting

| Problem | Check |
| --- | --- |
| The agent doesn't use a skill | Confirm it's installed for that agent, reload the agent, then name the skill in your request. |
| MCP signs in but its tools fail to load | The account needs [an attached database it owns](skills/motherduck-connect/references/MCP_SETUP.md#remote-tools-fail-after-sign-in). A share alone is insufficient. |
| Live queries fail | Check the MCP server or database connection and its credentials. Skills don't grant account access. |
| PostgreSQL syntax fails | MotherDuck runs DuckDB SQL, including over the Postgres endpoint. Ask for `motherduck-duckdb-sql`. |

Found a mistake in a skill? [Open an issue](https://github.com/motherduckdb/agent-skills/issues). For your account or data, contact [MotherDuck support](https://motherduck.com/docs/troubleshooting/support/).

## Contributing

Edit source skills under `skills/`. The packages under `plugins/` are generated from them.

- [CONTRIBUTING.md](CONTRIBUTING.md): local checks and package sync
- [Skill authoring](docs/skill-authoring.md) and [ARCHITECTURE.md](ARCHITECTURE.md): conventions and catalog rules
- [Routing suite](docs/evals.md): which skills an agent opens for a request
- [Paired benchmark](docs/paired-evals.md): whether answers improve with the skills installed, with [public](evals/paired/examples/) and [harder](evals/paired/hard/) cases you can validate offline
- [Loading skills on demand](docs/mcp-integration.md): serving the catalog from your own agent host
- [Release process](docs/release-process.md): versions are set by `scripts/bump_version.py`

Learn more in the [MotherDuck docs](https://motherduck.com/docs/), the [DuckDB docs](https://duckdb.org/docs/), and the [Agent Skills specification](https://agentskills.io).

## License

[MIT](LICENSE)
