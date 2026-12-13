# Deploy with Terraform and Blueprints

Start with the existing repository. Look for Terraform roots, provider aliases, the lock file and backend, then `motherduck.yml`, package `blueprint.yml` files and the workflow that selects the deployment target. Trace one change from the writer to the intended viewer. A project can use either tool alone.

## Assign one manager to each object and grant set

| Responsibility | Usual owner when using both | What to check |
| --- | --- | --- |
| Service accounts, tokens, Duckling settings | Terraform bootstrap | Use an admin credential only in the restricted bootstrap environment. Protect state and saved plans like credentials. |
| Platform databases, secrets, roles, durable shares and their grants | Terraform as the intended SQL identity | Verify the provider alias and `motherduck_current_user`. The workspace selects state. `MOTHERDUCK_TOKEN` selects the owner. Creating a service account does not switch SQL identity. |
| Flight source, configuration, schedule and run grants | Blueprints under the deploying service account | Only the Flight owner can add a run grant. Confirm which database its runtime credential owns and which inputs callers may override. |
| Package output databases, shares, Dives, Guides and previews | Blueprints | Trace producer outputs to consumer aliases. Reference platform resources without taking over their definitions or cleanup. |
| Dive or Guide readers | Choose one tool per grant set | If Terraform manages these grants, omit the corresponding Blueprints grants. Check the Guide's organization access separately. |
| Loads, backfills, mart refresh and manual share publication | The owning pipeline | A clean infrastructure plan says nothing about data freshness. Verify a batch through the consumer path. |

A small project can use one writer service account per environment. One account's databases share a single read-write Duckling. Stage extraction in parallel, then coordinate overlapping loads, backfills and retries through that owner. For separate write capacity, give a stage its own owner and database and read the upstream share. Limit reader concurrency and measure actual billed usage before increasing the replica cap.

## Example of conflicting grants

Suppose Terraform declares a finance role on a Dive while Blueprints declares only sales in authoritative mode. Terraform restores finance on apply and the next Blueprints deploy revokes it. First confirm the intended readers. If Terraform owns this grant set, omit the Dive’s `grants` in Blueprints and import any desired grants missing from Terraform state. If Blueprints owns it, declare the intended readers there and relinquish Terraform management without destroying their grants. Check both plans and read back `md_list_dive_grantees` after the next authorized deployment.

## Plan before changing access

1. **Identify the target.** Record the organization, environment, SQL owner, immutable object ID, current grants and proposed diff. Check the backend and credentials separately. Match an adopted Blueprints object by `id` and `owner` to avoid overwriting a same-name resource.
2. **Check offline first.** For a locked Terraform root use `terraform fmt -check`, `terraform init -backend=false -input=false -lockfile=readonly` and `terraform validate`. Check the installed provider schema in an isolated local root if a remote backend is required. Mock plans can test wrong-owner rejection. For a Blueprints template use `make validate`, `.venv/bin/md-blueprints list --json` and `make render-preview NAME=<package>`. Inspect the branch suffix on every output and dependency.
3. **Review the live plan when in scope.** Check replacements, column drops, changed share URLs, schedules, grants and data loss. Blueprints additive grants preserve other readers. Authoritative mode can revoke every omitted grant. Resolve dual ownership in source before applying, including grants made by hand. For a transfer, bind the existing ID and relinquish management without destroying the object. Confirm the next plan shows no unintended deletion or recreation.
4. **Separate preview from production.** A preview can execute code, consume credits and use the same credentials as production. Keep untrusted changes away from secrets. Use separate credentials and state where isolation matters. In the template, pass `BRANCH=<branch>` to `make plan NAME=<package>` and `make verify NAME=<package>` for previews. Without a branch these can target production. Reserve `dropDatabase: true` for disposable package-created preview databases.
5. **Verify the requested outcome.** Provision dependencies before consumers. Check the deployed version, Flight run and watermark, declared and unexpected grants, then open the Dive and query as an intended reader. Test exclusion as a second identity. Report any checks that lacked credentials. On retirement remove dependents before the owning account. Deleting the account deletes its data.

## Primary references

- [Blueprints and Terraform ownership, grants and adoption](https://github.com/motherduckdb/motherduck-blueprints/blob/main/docs/use-with-terraform.md)
- [Blueprints template commands and deployment checks](https://github.com/motherduckdb/motherduck-blueprints/blob/main/src/md_blueprints/template_repo/AGENTS.md)
- [Terraform deployment model](https://github.com/motherduckdb/terraform-provider-motherduck/blob/main/docs/guides/deployment-model.md) and [agent validation guide](https://github.com/motherduckdb/terraform-provider-motherduck/blob/main/docs/guides/automation.md)
