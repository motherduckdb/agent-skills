# Execution Reference

Read this for example execution or an explicit structured-output request. These fixtures illustrate the pattern; they are not the user’s dataset or a prerequisite for ordinary work.

## Structured Output

If the caller explicitly asks for structured JSON, return raw JSON only with no Markdown fences or prose before/after it.
This is mainly for automated tests, regression checks, or downstream tooling that needs a stable machine-readable shape. Normal human-facing use of the skill can stay in prose unless JSON is explicitly requested.

Use this exact top-level shape when JSON is requested:

```json
{
  "summary": {},
  "assumptions": [],
  "implementation_plan": [],
  "validation_plan": [],
  "risks": []
}
```

## Runnable Artifact

- `artifacts/pipeline_stage_example.py` -- MotherDuck-backed Python example that stages a Parquet extract, lands it into raw, deduplicates it, and publishes analytics output across raw/staging/analytics databases
- `artifacts/pipeline_stage_example.ts` -- TypeScript companion artifact with the same stage layout and output contract
- `references/dlt-dbt-motherduck-project/` -- end-to-end MotherDuck example that bootstraps the target database, lands raw data with `dlt`, builds staging and analytics models with `dbt`, and validates the final mart

The Python artifact writes all three stages through one connection. It uses
`CREATE OR REPLACE TABLE` for replay-safe retries. Local execution replays the
bounded batch once and compares the stage snapshot. MotherDuck execution runs
one batch only, keeping remote writes and their cost bounded.

Keep `_md_example.py` beside the example. From a checkout run the command below. For an installed skill use the absolute path to the Python file.

```bash
uv run --with duckdb==2.0.1 python skills/motherduck-build-data-pipeline/artifacts/pipeline_stage_example.py
```

Run the same stage pattern against temporary MotherDuck databases:

```bash
MOTHERDUCK_ARTIFACT_USE_MOTHERDUCK=1 \
uv run --with duckdb==2.0.1 python skills/motherduck-build-data-pipeline/artifacts/pipeline_stage_example.py
```

From a checkout of this repository, validate the TypeScript companion artifacts:

```bash
uv run scripts/test_typescript_artifacts.py
```

For the full MotherDuck project, inject `MOTHERDUCK_TOKEN` through the process environment. Use a disposable database for this run.

```bash
cd skills/motherduck-build-data-pipeline/references/dlt-dbt-motherduck-project
export MOTHERDUCK_PIPELINE_DB="tmp_pipeline_$(python3 -c 'import uuid; print(uuid.uuid4().hex)')"
uv sync --python 3.12
uv run python pipeline/run_all.py
uv run python pipeline/cleanup.py
```

## Verified Notes

- Bootstrap the target MotherDuck database before running `dlt`. The `motherduck` destination does not create the database for you.
- Use Python 3.11 or 3.12 to reproduce this reference project; its tested `dbt-duckdb` path did not run reliably on Python 3.14.
- If you want exact schema names like `raw`, `staging`, and `analytics` in dbt, override `generate_schema_name`.
- When a long-lived Python process loads data and a separate `dbt` subprocess builds models, run post-build validation in a fresh process or refresh database state before reading new relations.
- Keep one writer phase active per database. The reference runner executes bootstrap, raw loading, and dbt serially, and invokes dbt with `--threads 1`.
- Bound reader queries to the columns and rows needed for validation or previews. The reference validator caps its detail read at 100 rows while retaining full row-count checks.
- The MotherDuck extension reads `MOTHERDUCK_TOKEN` from the process environment at connection startup. Keep it out of the URI and dbt profile. The adapter applies `settings` after connecting, too late for authentication.
