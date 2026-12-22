---
name: motherduck-deploy-blueprints
description: Set up or troubleshoot MotherDuck Blueprints projects, GitHub Actions previews, resource imports and promotion of Flights, Dives and Guides from Git.
argument-hint: [package-or-deployment-goal]
license: MIT
---

# Deploy MotherDuck Blueprints

Use this for a repository-managed deployment. For a single unmanaged object, use its native editor, CLI or MCP tools. A request to review a PR or diagnose a deployment authorizes inspection only.

## What runs on a PR?

Select whole packages. If a Flight and Dive share a package, editing only the Dive still selects both. For independent packages, distinguish selection from execution. Name the effective `runOnDeploy` value for each selected Flight, or say it needs checking in the rendered manifest. `disableSchedules` suppresses cron only. With `runOnDeploy: true`, even a Dive-only PR can run an upstream Flight once using the preview identity and incur compute charges.

| Changed package | PR preview | Stable deployment |
| --- | --- | --- |
| One consumer-only Dive | That Dive and its required producers. Sibling Dives stay out. | Only that Dive, using the existing share. |
| Producer Flight | The producer, all downstream consumers and any additional inputs they require. | The producer and downstream consumers. |

The default template deploys main to production. With staging configured, main deploys staging and a published release promotes the tag to production. Confirm the repository's workflow triggers.

## Find the actual target

- Read the project's instructions, `motherduck.yml`, matching `blueprint.yml` files and workflow callers. Identify the event, commit, package, target, GitHub Environment and expected service account. Check the CLI and action pins before using a flag.
- With a shell, start with `make validate` and `.venv/bin/md-blueprints list --json` in a generated project. The first Make invocation may install the pinned CLI. For a known package, render the actual branch with `.venv/bin/md-blueprints render --target preview --branch "$BRANCH" --blueprints "$PACKAGE"`. These checks need no MotherDuck credentials. Review configuration locally and redact sensitive fields.
- With MCP alone, use the exposed read tools to check the selected identity, object IDs, versions, grants and run state. Check `get_connection_info` if the account is unclear. The interactive account may differ from CI. Request only missing manifests or the failing step when necessary. Do not equate inspecting a live Dive with verifying a Git deployment.
- Choose one owner for each resource and one tool for its grant set. Terraform typically provisions identities, compute and platform resources. Blueprints manages packages and previews. An authoritative grant list revokes omitted grants. Check both plans and verify actual grantees before declaring drift resolved.

## Choose the change

- **New project.** In a generated repo use `make new-project revenue` for one lifecycle. For independent releases use `make new-flight events-ingest` and `make new-dive events-dashboard INPUT=events-ingest.data`. Connect the producer's share output to the consumer's input and match the rendered `requiredResources` alias to the Dive SQL. The producer must create its share or use a provisioned one. Check the scaffold’s production audience before publishing. See [the example walkthrough](references/OPERATIONS.md#try-the-daily-revenue-example).
- **Existing object.** Preview `md-blueprints import --target prod --resource flight:UUID` for the selected stable target. Add `--write` only to create local packages. Only the original creator can update that Flight. A new service account cannot take it over. Keep imports disabled and bound by ID and owner. Preserve `manageSchedule: false` and `runOnDeploy: false` on adopted Flights unless explicitly changing them. Never remove an inaccessible ID to force creation. See [adoption and recovery](references/OPERATIONS.md).
- **Existing package.** Edit the managed source. Avoid direct MCP saves or native pushes that the next deployment could overwrite. For authoring, consult the available runtime guide (`get_flight_guide` or `get_dive_guide`) or the CLI equivalent. Use `get_query_guide` before business-semantic MCP queries.
- **Failed run or retirement.** Identify writes already applied, schedules still active and dependent consumers before retrying or removing resources. Deleting a package leaves its live objects and schedules in place.

## Review and verify

1. Check branch-specific databases, shares, names and aliases. Render the consumer as well as the producer, and confirm the share its alias resolves to is the one the producer creates in that same target. A matching alias alone can still point at another environment. Look for literal production URLs, Flight IDs and writes in source. The default preview may share production credentials. Review these effects before opening a PR.
2. For an authorized live check, run `plan` with the explicit target, package and preview branch if applicable. Compare the source diff too. Stop on an unexpected create, owner, grant revocation or production dependency. Use the project's promotion workflow only within the requested scope.
3. Verify the deployed revision and target with `verify`, then check the exact Flight run and reader-visible batch. Test Dive read, share read and optional Flight run access separately. Report local checks, live checks, remaining effects and the next safe recovery step on failure.

## References

- [Operations](references/OPERATIONS.md) covers preview isolation, imports, deployment checks, promotion, retries and cleanup.
- [Daily revenue example](artifacts/daily-aggregate-blueprint/motherduck.yml) pairs a Flight with a restricted share and Dive. In a copy of `artifacts/daily-aggregate-blueprint/`, run `md-blueprints validate` and `md-blueprints render --target preview --branch feature/revenue --blueprints daily-revenue` with the compatible CLI. The example has no Makefile. Validate and render without deploying.

## Related Skills

- `motherduck-cli` for direct inspection of individual assets
- `motherduck-connect` for connection identity and runtime selection
