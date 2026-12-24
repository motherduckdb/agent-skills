# Plan a deployment

Settle these three decisions before you build a production workload on MotherDuck.

| Decision | Starting point |
| --- | --- |
| Who writes? | [One read-write Duckling per owner](https://motherduck.com/docs/concepts/compute/reads-and-writes/) can serve multiple connections and databases. Batch through that owner and serialize overlapping refreshes. More tokens share the same compute. |
| Who reads? | Grant a restricted share to a reader account and attach it there. [Bound read scaling](../skills/motherduck-connect/references/CONNECTION_GUIDE.md#bound-read-concurrency-and-cost) by measured concurrency, latency, freshness and spend. Replicas may lag a committed batch. |
| Who deploys? | In projects using both tools, [Terraform](https://github.com/motherduckdb/terraform-provider-motherduck) usually owns the platform and [Blueprints](https://github.com/motherduckdb/motherduck-blueprints) the application packages. Give each resource and grant set [one manager](../skills/motherduck-security-governance/references/DEPLOYMENT_OWNERSHIP.md). |

Try the [daily revenue project](../skills/motherduck-deploy-blueprints/artifacts/daily-aggregate-blueprint/) to see how a Flight publishes a restricted share for a Dive. Follow the [offline walkthrough](../skills/motherduck-deploy-blueprints/references/OPERATIONS.md) to check preview names, schedule and data access without using a MotherDuck token.
