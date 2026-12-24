# MotherDuck Skills

24 skills that teach Claude how to work with [MotherDuck](https://motherduck.com), the serverless cloud data warehouse built on DuckDB. Explore a warehouse, write DuckDB SQL that runs on MotherDuck, load and model data, schedule Python jobs, and build dashboards and customer-facing analytics.

## Try it

Ask in your own words. Claude picks the skills that match the task.

- "Find the orders table in my MotherDuck database, check its grain, and write a monthly revenue query."
- "Five loaders and a backfill update the same orders table. Review the write path and show me how to retry a batch safely."
- "Build a MotherDuck dashboard for weekly active customers, with a trend and a breakdown by plan."
- "Our finance team can open a Dive but sees no data. Check the dependencies and explain the missing permissions. Keep this read-only."
- "Plan a migration from Postgres to MotherDuck with validation queries and a rollback step."

## Connect to your data

The skills are instructions, references and examples. They work alone for SQL, design and planning questions.

To let Claude read or change your MotherDuck data, also add the [MotherDuck connector](https://motherduck.com/docs/key-tasks/ai-and-motherduck/mcp-workflows/claude/connect/). It is a separate listing and signs in with your MotherDuck account. In Claude Code, the skills can also use the MotherDuck CLI or a DuckDB client that you have set up.

## Skills

| Skill | Use it for |
| --- | --- |
| `motherduck-connect` | Connections, authentication, writer concurrency and read scaling |
| `motherduck-cli` | Terminal queries and file-based Dive and Flight workflows |
| `motherduck-explore` | Databases, schemas, shares and row-count problems |
| `motherduck-query` | Writing, fixing and optimizing analytical SQL |
| `motherduck-duckdb-sql` | DuckDB syntax, transactions, triggers and version limits |
| `motherduck-rest-api` | Service accounts, tokens, Ducklings and embed sessions |
| `motherduck-load-data` | Loading files, cloud storage, dataframes and incremental changes |
| `motherduck-model-data` | Analytical schemas and transformation models |
| `motherduck-manage-guides` | Business definitions and reusable context in Guides |
| `motherduck-share-data` | Share audiences, grants, filters and refresh policy |
| `motherduck-create-dive` | Creating, editing, publishing, sharing and embedding Dives |
| `motherduck-dive-components` | Dive interfaces from a React component kit and brand themes |
| `motherduck-create-flight` | Running and scheduling Python jobs on MotherDuck |
| `motherduck-deploy-blueprints` | Previewing and promoting Flights, Dives and Guides from Git |
| `motherduck-ducklake` | DuckLake storage choices and operations |
| `motherduck-security-governance` | Permissions, tenant isolation, data residency and audits |
| `motherduck-pricing-roi` | Cost estimates, usage attribution and ROI |
| `motherduck-build-cfa-app` | Customer-facing analytics with tenant isolation |
| `motherduck-build-dashboard` | A dashboard's story, metrics and section queries |
| `motherduck-build-malleable-dive` | A generated briefing Dive that answers viewers' questions |
| `motherduck-build-data-pipeline` | Recurring ingestion, safe retries and publication |
| `motherduck-migrate-to-motherduck` | Migration, reconciliation, cutover and rollback |
| `motherduck-enable-self-serve-analytics` | Governed analytics for internal teams |
| `motherduck-partner-delivery` | Repeatable delivery across client projects |

## What the plugin runs, sends and downloads

Installing the plugin starts nothing. It has no hooks, background processes or bundled MCP server, and it stores no data itself. The items below happen only when Claude follows a skill in a session that can run code.

- **Your MotherDuck account.** Example scripts and generated code connect to MotherDuck to run the SQL you asked for. They read `MOTHERDUCK_TOKEN` from the environment and send it only to MotherDuck. Admin API calls use `MOTHERDUCK_ADMIN_TOKEN`, and read-scaling connections use `MOTHERDUCK_READ_SCALING_TOKEN`. The skills tell Claude never to hardcode, echo or commit a token.
- **A connection tag.** Native DuckDB connections created by the skills set `custom_user_agent` to the skills version, the agent name and the model name, for example `agent-skills/<version>(harness-claude-code;llm-<model>)`. MotherDuck receives it with the connection and shows it in your query history. It contains no prompts or conversation text. Remove the `custom_user_agent` setting to leave it out.
- **Packages.** Examples install pinned open-source packages such as `duckdb`, `dlt` and `dbt` from PyPI. Rebuilding the component gallery downloads `esbuild` from npm. dbt and dlt collect their own anonymous usage statistics by default. Set `DBT_SEND_ANONYMOUS_USAGE_STATS=false` and `RUNTIME__DLTHUB_TELEMETRY=false` to turn them off.
- **The MotherDuck installer.** If you ask Claude to install the MotherDuck or DuckDB CLI, it uses the script at `https://install.motherduck.com`.
- **The component gallery.** `artifacts/gallery/index.html` in `motherduck-dive-components` shows sample data. When you open it, your browser loads React, Recharts, D3, Lucide and Tailwind from cdnjs, unpkg and the Tailwind CDN.

## Install in Claude Code

```text
/plugin marketplace add motherduckdb/agent-skills
/plugin install motherduck-skills@motherduck-skills
```

## Help

- Questions about MotherDuck or your account: [MotherDuck support](https://motherduck.com/docs/troubleshooting/support/)
- Problems with a skill: [open an issue](https://github.com/motherduckdb/agent-skills/issues)
- [Agent skills documentation](https://motherduck.com/docs/key-tasks/ai-and-motherduck/agent-skills/), [privacy policy](https://motherduck.com/privacy-policy/) and [terms of service](https://motherduck.com/terms-of-service/)

Released under the [MIT license](LICENSE).
