# Skill evals

| What you want to check | Where to start |
| --- | --- |
| Does a request trigger an appropriate skill? | [Routing tasks](golden_tasks.json) and [routing guide](../docs/evals.md) |
| Does using the catalog improve the answer? | [Paired examples](paired/examples/dev.json) and [development run](../docs/paired-evals.md#run-a-development-comparison) |
| Where do strong models still fail? | [Harder cases](paired/hard/dev.json) and [how they work](../docs/paired-evals.md#try-the-harder-set), or the larger [expert set](paired/expert/dev.json) and [how to run it](../docs/paired-evals.md#run-the-expert-set) |
| Do revised skills outperform the previous version? | [Compare two catalogs](../docs/paired-evals.md#compare-two-catalogs) |
| How can I cover a failure without changing old results? | [Add a harder case](../docs/paired-evals.md#add-a-harder-case) |

CI checks the public fixtures and graders without calling models. The public holdout examples exercise the runner. Keep unseen benchmarks under `private/` and local trials and ratings under `runs/`. Both directories are ignored by Git.
