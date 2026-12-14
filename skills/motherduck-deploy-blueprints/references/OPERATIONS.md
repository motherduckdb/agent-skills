# Blueprints operations

## Try the daily revenue example

Copy `artifacts/daily-aggregate-blueprint/` to a scratch directory. From that directory, use the [Blueprints CLI](https://github.com/motherduckdb/motherduck-blueprints/releases/tag/v0.12.0) compatible with `requiredCliVersion`. If needed, install the pinned release in an isolated environment. No warehouse credentials are needed to inspect it.

```bash
md-blueprints validate
md-blueprints list --json
md-blueprints render --target preview --branch feature/revenue --blueprints daily-revenue
md-blueprints render --target prod --blueprints daily-revenue
```

- In preview, find the database and share `skills_daily_revenue_preview_feature_revenue`, the unscheduled Flight and the Draft Dive. The stable target uses `skills_daily_revenue` and a daily 06:15 UTC schedule. This example keeps both resources in one package. Even a change to the Dive selects the Flight. Both targets have `runOnDeploy: true`, so a real deployment runs code and consumes compute.
- The owner writes one aggregate table from synthetic rows, then publishes a restricted hidden share. The expected daily totals are $195 and $210. No reader grants are requested. The Dive alias stays `daily_revenue` in both targets.
- Use dedicated test identities and unused names for any authorized deployment. Keep run access with the owner. If first setup stops between database and share creation, inspect the existing database before recovering. The sample refuses to overwrite an unrecognized database. No workflow files or credentials ship with the example.

## Trace one deployment

Consider an ingest package exporting `events` to two Dives, `revenue` and `retention`. A PR editing only `revenue` previews ingest and revenue, leaving retention alone. A stable deployment of that change expects the producer's share to exist. Editing ingest selects both consumers. Deploy producers first and retire consumers first.

In a generated project, set `PACKAGE` and `BRANCH` to the actual names. Use the repository's pinned CLI. The example below inspects a hypothetical revenue package without contacting MotherDuck.

```bash
PACKAGE=revenue
BRANCH=feature/revenue
make validate
.venv/bin/md-blueprints list --json
.venv/bin/md-blueprints render --target preview --branch "$BRANCH" --blueprints "$PACKAGE"
.venv/bin/md-blueprints render --target prod --blueprints "$PACKAGE"
```

Check these differences in the rendered output and source.

| Check | Expected evidence |
| --- | --- |
| Identity | Correct target, GitHub Environment and SQL owner. The credential determines organization and region. A display label cannot prove identity. |
| Isolation | Preview data names contain `${target.branch_slug}` as a distinct underscore-delimited part. No production IDs, literal write targets or unrestricted share URLs in preview. |
| Reads | Local `REQUIRED_DATABASES` aliases agree with target `requiredResources`. Branch data reaches the intended reader. Preview grants do not accidentally inherit production roles, users or organization access. |
| Writes | Flight config uses the rendered destination. The deployment owner can write it. Overlapping refreshes and retries are coordinated. `waitForRun: success` gates dependent work when `runOnDeploy: true`. Check the job timeout and expected cost. |
| Access | A restricted share grant and Dive read grant are independent. Flight run grants let callers invoke the owner's code with its credentials. Only the Flight owner can add them. Review separate Guide grants even with `access: user`. |

For changed Dives the template's `make preview-smoke NAME="$PACKAGE"` builds locally and may install dependencies. `make preview` can access live data. Cleanup and deployment callers must forward the named environment secret `MOTHERDUCK_TOKEN` to the reusable workflows. Keep untrusted PR code away from production credentials.

## New package dependencies

A declared share describes an expected output. Blueprints does not create it. Have the producer Flight create the database and share under its own account, or provision the dependency first. For a first deployment to a fresh target, run the producer and wait for success before the Dive mounts the share. Keep the SQL destination and share names tied to the rendered config. Validate a known aggregate as the reader after publication.

Access and visibility apply at share creation. Editing those manifest fields cannot retrofit an existing share. Check the live audience and URL. Replacement can invalidate URLs and remove secure views. Rebind and verify consumers deliberately. An omitted `includePattern` leaves filtering unmanaged, `null` resets it and `[]` includes no source tables.

## Adopt without creating duplicates

1. Verify the current owner and exact version of each selected Flight, Dive or Guide. In an existing repository, generate support files separately and merge deliberately. Avoid `init --force`.
2. Run a read-only import preview for a stable target. Repeat `--resource KIND:UUID` for a small selection. Use `--all` only for an account-wide request. Import with `--write` when local package creation is requested. Review source and config for embedded secrets before staging.
3. Compare each `import.json` with the live ID, owner, version, mounts and paused schedule. Import leaves grants, secrets and data in place. It cannot transfer ownership. A personal Flight still needs its creator to deploy updates. Moving to a service account requires a deliberate recreation and cutover.
4. Run `verify` while the imported package is disabled. Preserve the bindings. Enable `deploy: true` only in the reviewed stable target, then `plan` and check for unexpected creates. Preview needs its own resources. When transferring management from Terraform, relinquish the matching resource without destroying it and review both plans.

## Promote and recover

Read the actual triggers. With the default template, merging to main deploys production. With staging configured, main deploys staging and a published release promotes the tagged revision to production. Keep staging and production share names distinct. Preview and production can share credentials unless explicitly separated.

With authorized live access, select the target explicitly. These commands read live state. Run the first before deployment and the second afterwards.

```bash
.venv/bin/md-blueprints plan --target preview --branch "$BRANCH" --blueprints "$PACKAGE"
.venv/bin/md-blueprints verify --target preview --branch "$BRANCH" --blueprints "$PACKAGE"
```

For a stable target, use `--target staging` or `--target prod` and omit `--branch`. Omitting `--blueprints` selects all packages. Use the project's established CI path for the actual deployment.

- **Preflight failure.** Check the target token, owner, required roles, missing upstream share and the Flight's named runtime token. Fix the prerequisite before retrying.
- **Failure after a write.** A failed postcheck does not roll back changes. Inspect versions, grants and run numbers. If MCP is available, consult `get_flight_guide`, then inspect `list_flight_runs`, `get_flight_run` and focused logs. Reconcile the destination watermark before replaying a batch. Rerun the affected job for the intended revision when safe. A later push may select different packages.
- **Rollback.** Restore the reviewed definition through the owning workflow. Reverting code alone cannot undo loaded data, grants or external actions. Reconcile each separately.
- **Cleanup.** Inspect `md-blueprints cleanup --dry-run --target preview --branch "$BRANCH"` before authorized cleanup. Check every deletion. Reserve `dropDatabase: true` for disposable, package-created preview databases. For retirement, inventory stable IDs and consumers and explicitly stop schedules in scope. Removing a directory leaves live resources running.

## Product references

[Repository and targeting](https://github.com/motherduckdb/motherduck-blueprints/blob/main/docs/repository-reference.md) · [Manifest fields](https://github.com/motherduckdb/motherduck-blueprints/blob/main/docs/blueprint-yml-reference.md) · [Import](https://github.com/motherduckdb/motherduck-blueprints/blob/main/docs/adopt-existing-resources.md) · [CI](https://github.com/motherduckdb/motherduck-blueprints/blob/main/docs/github-action.md) · [Terraform handoff](https://github.com/motherduckdb/terraform-provider-motherduck/blob/main/docs/guides/blueprints-deployment.md)
