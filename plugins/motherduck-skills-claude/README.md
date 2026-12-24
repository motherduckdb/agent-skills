# MotherDuck Skills

**Teach Claude how to work with MotherDuck.** Explore a warehouse, write SQL that runs, load data, build dashboards, and control access.

This plugin adds 24 skills from MotherDuck, the serverless cloud data warehouse built on DuckDB. Each one holds the rules, limits, and examples Claude needs for that job. Claude opens the skills that match your request, and you can also name one.

## What to ask

| Job | Try |
| --- | --- |
| Explore | "Find the orders table in my MotherDuck database, check its grain, and write a monthly revenue query." |
| Fix SQL | "This query is slow on MotherDuck. Find out why and rewrite it." |
| Load data | "Five loaders and a backfill update the same orders table. Show me how to retry a batch safely." |
| Build a dashboard | "Build a MotherDuck dashboard for weekly active customers, with a trend and a breakdown by plan." |
| Ship an app | "Design customer-facing analytics for 200 tenants, with each customer's data isolated." |
| Fix access | "Our finance team can open a Dive but sees no data. Explain the missing permissions. Keep this read-only." |
| Migrate | "Plan our move from Postgres to MotherDuck, with validation queries and a rollback step." |
| Estimate cost | "Estimate what this workload would cost on MotherDuck, and show your assumptions." |

## Get started

1. **Add the plugin.** In Claude Code, run:

   ```text
   /plugin marketplace add motherduckdb/agent-skills
   /plugin install motherduck-skills@motherduck-skills
   ```

2. **Ask a question.** SQL, design, and planning questions work without a MotherDuck account.
3. **Connect your data when you need it.** Add the [MotherDuck connector](https://motherduck.com/docs/key-tasks/ai-and-motherduck/mcp-workflows/claude/connect/) and sign in, so Claude can read or change data under your account's permissions. The connector is a separate listing. In Claude Code, the skills can also use a MotherDuck CLI or DuckDB client that you've set up.

## Skills

Four MotherDuck terms appear below. A **Dive** is an interactive data app built on live SQL. A **Flight** is a Python job that runs on MotherDuck. A **Guide** holds business definitions and conventions that agents read before they query. A **Duckling** is the compute that runs your queries.

### Connect and query

| Skill | Use it for |
| --- | --- |
| `motherduck-connect` | Connections, authentication, writer concurrency, and read scaling |
| `motherduck-cli` | Terminal queries and file-based Dive and Flight work |
| `motherduck-explore` | Databases, schemas, shares, and unexpected row counts |
| `motherduck-query` | Writing, fixing, and speeding up analytical SQL |
| `motherduck-duckdb-sql` | DuckDB syntax, transactions, triggers, and version limits |

### Load, model, and share

| Skill | Use it for |
| --- | --- |
| `motherduck-load-data` | Files, cloud storage, dataframes, and incremental changes |
| `motherduck-model-data` | Analytical schemas and transformation models |
| `motherduck-manage-guides` | Business definitions and reusable context |
| `motherduck-share-data` | Share audiences, grants, table filters, and refresh policy |
| `motherduck-ducklake` | DuckLake storage choices and operations |
| `motherduck-build-data-pipeline` | Recurring ingestion, safe retries, and publication |
| `motherduck-migrate-to-motherduck` | Migration, reconciliation, cutover, and rollback |

### Build dashboards and apps

| Skill | Use it for |
| --- | --- |
| `motherduck-create-dive` | Creating, editing, publishing, sharing, and embedding Dives |
| `motherduck-dive-components` | A React component kit for Dives, from stat cards to Sankeys, with brand themes |
| `motherduck-build-dashboard` | A dashboard's story, metrics, and section queries |
| `motherduck-build-malleable-dive` | A daily briefing Dive that answers viewers' questions |
| `motherduck-build-cfa-app` | Customer-facing analytics with tenant isolation |

### Automate, govern, and roll out

| Skill | Use it for |
| --- | --- |
| `motherduck-create-flight` | Running, scheduling, and debugging Python jobs |
| `motherduck-deploy-blueprints` | Previewing and promoting Flights, Dives, and Guides from Git |
| `motherduck-rest-api` | Service accounts, tokens, Ducklings, and embed sessions |
| `motherduck-security-governance` | Permissions, tenant isolation, data residency, and audits |
| `motherduck-pricing-roi` | Cost estimates, usage attribution, and ROI |
| `motherduck-enable-self-serve-analytics` | Governed analytics for internal teams |
| `motherduck-partner-delivery` | Repeatable delivery across client projects |

## What it runs, sends, and downloads

Adding the plugin starts nothing. It has no hooks, background processes, or bundled MCP server, and it stores no data. The items below happen only when Claude follows a skill in a session that can run code.

| What | Details |
| --- | --- |
| Your MotherDuck account | Example scripts and generated code connect to MotherDuck to run the SQL you asked for. They read `MOTHERDUCK_TOKEN` from the environment and send it only to MotherDuck. Admin API calls use `MOTHERDUCK_ADMIN_TOKEN`, and read-scaling connections use `MOTHERDUCK_READ_SCALING_TOKEN`. The skills tell Claude never to hardcode, echo, or commit a token. |
| A connection tag | Native DuckDB connections that the skills create set `custom_user_agent` to the skills version, agent name, and model name. MotherDuck receives the tag with the connection and shows it in your query history. It contains no prompts or conversation text. Remove the `custom_user_agent` setting to leave it out. |
| Open-source packages | Examples install packages such as `duckdb`, `dlt`, and `dbt` from PyPI. Rebuilding the component gallery downloads `esbuild` from npm. dbt and dlt collect anonymous usage statistics by default. Set `DBT_SEND_ANONYMOUS_USAGE_STATS=false` and `RUNTIME__DLTHUB_TELEMETRY=false` to turn them off. |
| The MotherDuck installer | If you ask Claude to install the MotherDuck or DuckDB CLI, it uses the script at `https://install.motherduck.com`. |
| The component gallery | `artifacts/gallery/index.html` in `motherduck-dive-components` shows sample data. When you open it, your browser loads React, Recharts, D3, Lucide, and Tailwind from cdnjs, unpkg, and the Tailwind CDN. |

## Help

- **Your account or data:** [MotherDuck support](https://motherduck.com/docs/troubleshooting/support/)
- **A problem with a skill:** [open an issue](https://github.com/motherduckdb/agent-skills/issues)
- **More detail:** [skills documentation](https://motherduck.com/docs/key-tasks/ai-and-motherduck/agent-skills/) and [source code](https://github.com/motherduckdb/agent-skills)
- **Legal:** [privacy policy](https://motherduck.com/privacy-policy/), [terms of service](https://motherduck.com/terms-of-service/), and [MIT license](https://github.com/motherduckdb/agent-skills/blob/main/LICENSE)
