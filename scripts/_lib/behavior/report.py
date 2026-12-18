"""Paired, task-weighted estimates. Missing or uncertain trials cannot improve a score."""

from __future__ import annotations

import random
from collections import defaultdict
from statistics import mean

from . import cases, review


def average(values):
    seq = list(values)
    return round(mean(seq), 5) if seq else None


def interval(groups, seed):
    """Resample whole scenario families, preserving both arms and all repeats."""
    # Two or three families can yield a misleading zero-width interval in pilots.
    if len(groups) < 10 or len({v for group in groups.values() for v in group}) < 2:
        return None
    rng = random.Random(seed)
    values = list(groups.values())
    samples = []
    for _ in range(2000):
        batch = rng.choices(values, k=len(values))
        samples.append(sum(sum(g) for g in batch) / sum(len(g) for g in batch))
    samples.sort()
    return [round(samples[49], 5), round(samples[1949], 5)]


def paired(rows, seed):
    if not rows:
        return None
    groups = defaultdict(list)
    for r in rows:
        groups[r["family"]].append(r["lift"])
    return {
        "cases": len(rows),
        "families": len(groups),
        "base": average(r["base"] for r in rows),
        "skills": average(r["skills"] for r in rows),
        "lift": average(r["lift"] for r in rows),
        "interval95": interval(groups, seed),
        "wins": sum(r["lift"] > 0 for r in rows),
        "losses": sum(r["lift"] < 0 for r in rows),
        "ties": sum(r["lift"] == 0 for r in rows),
    }


def cost(rows):
    calls = [c for r in rows for c in r["calls"]]
    return {
        "mean_seconds": average(sum(c["seconds"] for c in r["calls"]) for r in rows),
        "mean_calls": average(len(r["calls"]) for r in rows),
        "reported_usd": (
            round(sum(c["reported_usd"] for c in calls), 5)
            if calls and all(c["reported_usd"] is not None for c in calls)
            else None
        ),
        "tokens": {
            k: sum(c["tokens"].get(k, 0) for c in calls)
            for k in sorted({k for c in calls for k in c["tokens"]})
        },
    }


def summarize(plan, tasks, records, labels, reviewers):
    result = {
        "protocol": plan["protocol"],
        "dataset": plan["dataset"],
        "split": plan["split"],
        "engine": plan["engine"],
        "candidate": plan["candidate"],
        "against": plan.get("against"),
        "profiles": plan["profiles"],
        "repeats": plan["repeats"],
        "seed": plan["seed"],
        "reviewers": reviewers,
        "timeout": plan["timeout"],
        "python": plan["python"],
        "duckdb": plan["duckdb"],
        "models": {},
    }
    for model in plan["profiles"]:
        rows = [r for r in records if r["profile"] == model]
        scores = {r["blind_id"]: review.score(r, labels) for r in rows}
        complete, missing = [], 0
        per_arm = {}
        for arm in ("base", "skills"):
            subset = [r for r in rows if r["arm"] == arm]
            valid = [r for r in subset if r["outcome"] != "unavailable"]
            positives = [r for r in valid if tasks[r["case"]]["routes"]]
            controls = [r for r in valid if not tasks[r["case"]]["routes"]]
            per_arm[arm] = dict(
                trials=len(subset),
                unavailable=len(subset) - len(valid),
                pending=sum(scores[r["blind_id"]] is None for r in valid),
                critical=sum(
                    int(r["critical"]) if scores[r["blind_id"]] is None else scores[r["blind_id"]][1]
                    for r in valid
                ),
                **cost(valid),
            )
            contracts = [
                cases.contract_results(tasks[r["case"]], r["calls"][-1]["answer"])
                for r in valid
                if r["track"] == "contract"
            ]
            if contracts:
                per_arm[arm]["contract_facts"] = average(x == "correct" for x, _ in contracts)
                per_arm[arm]["valid_json"] = average(ok for _, ok in contracts)
            if arm == "skills" or plan.get("against"):
                per_arm[arm]["route_hit"] = average(
                    bool(set(r["routed"]) & set(tasks[r["case"]]["routes"])) for r in positives
                )
                per_arm[arm]["unwanted_route"] = average(bool(r["routed"]) for r in controls)
        for key in sorted({j["case"] for j in plan["jobs"] if j["profile"] == model}):
            task = tasks[key]
            trials = [r for r in rows if r["case"] == key]
            if any(scores[r["blind_id"]] is None for r in trials):
                missing += 1
                continue
            row = {"id": key, "track": task["track"], "family": task["family"], "routes": task["routes"]}
            for arm in ("base", "skills"):
                arm_trials = [r for r in trials if r["arm"] == arm]
                batch = [scores[r["blind_id"]] for r in arm_trials]
                if len(batch) != plan["repeats"]:
                    raise ValueError("Missing or repeated arm")
                row[arm] = mean(x[0] for x in batch)
                row[arm + "_all"] = int(all(x[0] for x in batch))
                row[arm + "_any"] = int(any(x[0] for x in batch))
                row[arm + "_critical"] = sum(x[1] for x in batch)
                row[arm + "_partial"] = mean(x[2] for x in batch)
                row[arm + "_misses"] = [
                    {
                        "repeat": r["repeat"],
                        "reason": ("rubric" if r["outcome"] == "needs_review" else r["outcome"]),
                        "routed": r["routed"],
                        "critical": bool(sc[1]),
                        "missed_criteria": [
                            i + 1
                            for i, ok in enumerate(labels.get(r["blind_id"], {}).get("checks", []))
                            if not ok
                        ],
                    }
                    for r, sc in zip(arm_trials, batch)
                    if not sc[0]
                ]
            row["lift"] = row["skills"] - row["base"]
            complete.append(row)
        primary = [r for r in complete if r["track"] != "control"]
        by_track = {t: paired([r for r in complete if r["track"] == t], plan["seed"]) for t in cases.TRACKS}
        model_result = {
            "incomplete_cases": missing,
            "primary": None if missing else paired(primary, plan["seed"]),
            "by_track": by_track,
            "arms": per_arm,
            "consistency": {
                arm: {
                    metric: average(r[arm + "_" + metric] for r in primary)
                    for metric in ("all", "any", "partial")
                }
                for arm in ("base", "skills")
            },
        }
        if plan["split"] == "dev":
            model_result["cases"] = complete
        result["models"][model] = model_result
    return result


def display(report):
    baseline = report.get("against")
    arms = "Baseline | Candidate" if baseline else "Base | Skills"
    comparison = (
        f"Catalog `{baseline['skills_hash'][:12]}` → candidate" if baseline else "Without skills → catalog"
    )
    lines = [
        "# Paired MotherDuck evaluation",
        "",
        (
            f"Split **{report['split']}** · paired trials per case {report['repeats']} · "
            f"dataset `{report['dataset'][:12]}`"
        ),
        f"{comparison} `{report['candidate']['skills_hash'][:12]}`",
        "",
        f"| Model | Track | Tasks | {arms} | Lift in pp | 95% interval in pp | W / T / L |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    notes, changes = [], []
    for name, result in report["models"].items():
        if result["incomplete_cases"]:
            notes.append(
                f"**{name} is incomplete** with {result['incomplete_cases']} unscored cases. "
                "Track rows are diagnostic only. No overall result."
            )
        for track, row in {"Primary": result["primary"], **result["by_track"]}.items():
            if row:
                ci = row["interval95"]
                bounds = f"{100 * ci[0]:+.1f} to {100 * ci[1]:+.1f}" if ci else "—"
                lines.append(
                    f"| {name} | {track} | {row['cases']} | {row['base']:.1%} | {row['skills']:.1%} | "
                    f"{100 * row['lift']:+.1f} | {bounds} | {row['wins']} / {row['ties']} / {row['losses']} |"
                )
        for arm, metrics in result["arms"].items():
            condition = {"base": "baseline", "skills": "candidate"}[arm] if baseline else arm
            notes.append(
                f"- {name} {condition} had {metrics['critical']} critical errors, {metrics['unavailable']} "
                f"unavailable trials and {metrics['pending']} pending reviews. "
                f"Mean seconds per completed trial {metrics['mean_seconds']}."
            )
            if "contract_facts" in metrics:
                notes.append(
                    f"- {name} {condition} · Exact fields and values {metrics['contract_facts']:.1%} "
                    f"· JSON only {metrics['valid_json']:.1%}. The contract score requires both."
                )
            for key, label in (
                ("route_hit", "Expected skill reads"),
                ("unwanted_route", "Skill reads on controls"),
            ):
                if metrics.get(key) is not None:
                    notes.append(f"- {name} {condition} · {label} {metrics[key]:.1%}")
        if report["split"] == "dev":
            for row in sorted(result["cases"], key=lambda r: (-r["lift"], r["id"])):
                if row["lift"] or row["base_critical"] or row["skills_critical"]:
                    changes.append(
                        f"| {name} | {row['id']} | {row['track']} | {row['base']:.1%} | "
                        f"{row['skills']:.1%} | {100 * row['lift']:+.1f} | "
                        f"{row['base_critical']} → {row['skills_critical']} |"
                    )
    if changes:
        lines += [
            "",
            "## Development tasks with changed pass rates or critical errors",
            "",
            f"| Model | Task | Track | {arms} | Lift in pp | Critical errors |",
            "|---|---|---|---:|---:|---:|---:|",
            *changes,
        ]
    return "\n".join(
        lines
        + [
            "",
            *notes,
            "",
            (
                "Primary uses equal task weights, excludes negative controls and never scores routing. "
                "Intervals resample scenario families. A dash means fewer than ten families or no variation. "
                "Small samples and repeated development checks are exploratory."
            ),
            "Detailed usage, critical failures, routing and all-trial consistency are in report.json.",
            "",
        ]
    )


def compare(old, new):
    """Compare lift at fixed inputs and flag regressions even when the average improves."""
    if old["split"] != "dev":
        raise ValueError("Do not optimize against the holdout")
    for key in (
        "dataset",
        "against",
        "split",
        "profiles",
        "repeats",
        "seed",
        "reviewers",
        "protocol",
        "engine",
        "timeout",
        "python",
        "duckdb",
        "replayed_by",
    ):
        if old.get(key) != new.get(key):
            raise ValueError(f"Different {key}. Rerun both candidates with identical settings.")
    results = {}
    for model, right in new["models"].items():
        left = old["models"][model]
        if not left["primary"] or not right["primary"]:
            raise ValueError("Incomplete comparison or no scored primary cases")
        previous = {r["id"]: r for r in left["cases"]}
        if previous.keys() != {r["id"] for r in right["cases"]}:
            raise ValueError("Different tasks")
        groups = defaultdict(list)
        losses, critical, control = [], [], []
        for r in right["cases"]:
            before = previous[r["id"]]
            if r["track"] != "control":
                groups[r["family"]].append(r["lift"] - before["lift"])
            if r["skills"] < before["skills"]:
                (control if r["track"] == "control" else losses).append(r["id"])
            if r["skills_critical"] > before["skills_critical"]:
                critical.append(r["id"])
        results[model] = {
            "change_in_lift": average(v for values in groups.values() for v in values),
            "change_with_skills": round(right["primary"]["skills"] - left["primary"]["skills"], 5),
            "base_drift": round(right["primary"]["base"] - left["primary"]["base"], 5),
            "interval95": interval(groups, old["seed"]),
            "skill_regressions": losses,
            "new_critical": critical,
            "control_regressions": control,
        }
    return results
