# Execution Reference

Read this for example execution or an explicit structured-output request. These fixtures illustrate the pattern; they are not the user’s dataset or a prerequisite for ordinary work.

## Structured Output

For explicit JSON requests, omit Markdown fences and commentary. A caller-supplied schema takes precedence. For a full use-case plan requested as JSON without a custom schema, use these five top-level keys.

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

- `artifacts/migration_validation_example.py` -- MotherDuck-backed Python example for source-vs-target validation and variance reporting
- `artifacts/migration_validation_example.ts` -- TypeScript companion artifact with the same validation output contract

Keep `_md_example.py` beside the example. From a checkout run the command below. For an installed skill use the absolute path to the Python file.

```bash
uv run --with duckdb==2.0.1 python skills/motherduck-migrate-to-motherduck/artifacts/migration_validation_example.py
```

Run the same validation flow against temporary MotherDuck databases:

```bash
MOTHERDUCK_ARTIFACT_USE_MOTHERDUCK=1 \
uv run --with duckdb==2.0.1 python skills/motherduck-migrate-to-motherduck/artifacts/migration_validation_example.py
```

From a checkout of this repository, validate the TypeScript companion artifacts:

```bash
uv run scripts/test_typescript_artifacts.py
```
