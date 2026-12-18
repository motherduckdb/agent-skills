"""Create paired manifests, run counterbalanced trials, and resume interrupted batches."""

from __future__ import annotations

import json
import random
import secrets
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import duckdb

from . import agents, cases

ARMS = ("base", "skills")


def schedule(tasks, models, repeats, seed):
    if repeats < 1:
        raise ValueError("At least one repeat is required")
    rng = random.Random(seed)
    jobs = []
    for model in sorted(models):
        shuffled = sorted(tasks)
        rng.shuffle(shuffled)
        for i, key in enumerate(shuffled):
            for r in range(repeats):
                jobs.append(
                    {
                        "profile": model,
                        "case": key,
                        "repeat": r + 1,
                        "arms": list(ARMS if (r + i) % 2 == 0 else reversed(ARMS)),
                    }
                )
    rng.shuffle(jobs)
    return jobs


def implementation_hash():
    modules = Path(__file__).parent
    paths = [
        *modules.glob("*.py"),
        modules.parent / "evals.py",
        modules.parent / "claude_plugin.py",
        modules.parents[1] / "behavior_eval.py",
    ]
    return cases.digest({p.name: p.read_text() for p in paths})


def make_plan(args, tasks, profiles, candidate):
    jobs = schedule(tasks, profiles, args.repeats, args.seed)
    max_calls = sum(2 * tasks[j["case"]].get("limit", 1) for j in jobs)
    return {
        "protocol": 1,
        "split": args.split,
        "dataset": args.dataset_hash,
        "candidate": candidate,
        "profiles": profiles,
        "seed": args.seed,
        "repeats": args.repeats,
        "jobs": jobs,
        "max_calls": max_calls,
        "timeout": args.timeout,
        "engine": implementation_hash(),
        "python": sys.version.split()[0],
        "duckdb": duckdb.__version__,
    }


def paths(directory, jobs):
    for job in jobs:
        for arm in job["arms"]:
            key = f"{job['profile']}.{job['case']}.{job['repeat']}.{arm}"
            yield directory / "trials" / (key + ".json"), job, arm


def trial(task, job, arm, profile, files, names, timeout, invoke, *, against=None):
    history, calls = [], []
    condition = arm
    if arm == "base":
        if against is None:
            files = {}
        else:
            files, names, _ = against
            condition = "skills"
    record = {
        "case": task["id"],
        "profile": job["profile"],
        "repeat": job["repeat"],
        "arm": arm,
        "calls": calls,
        "history": history,
        "critical": False,
        "track": task["track"],
    }
    try:
        for _ in range(task.get("limit", 1)):
            prompt = cases.public_prompt(task, history)
            # A head-to-head baseline can also have a catalog installed. Preserve
            # the arm label in the trace and expose only this arm's own files.
            trace = invoke(profile, files, names, condition, prompt, timeout)
            calls.append(dict(prompt_hash=cases.digest(prompt), **trace))
            if not trace["answer"].strip():
                record.update(outcome="empty_answer")
                break
            code, critical = cases.grade(task, trace["answer"], history)
            if code:
                record.update(outcome=code, critical=critical)
                break
    except agents.InfrastructureError as exc:
        record.update(outcome="unavailable", error=str(exc))
    record["routed"] = sorted({s for call in calls for s in call["routed"]})
    return record


def execute(plan, directory, tasks, files, names, workers=1, invoke=agents.invoke, *, against=None):
    if plan.get("against") != (against[2] if against else None):
        raise ValueError("Baseline snapshot differs from the planned catalog")
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    metadata = directory / "manifest.json"
    if metadata.exists():
        manifest = json.loads(metadata.read_text())
        if plan != manifest["plan"]:
            raise ValueError("Resume refused. Dataset, candidate, protocol or settings differ.")
    else:
        if any(f.name != ".lock" for f in directory.iterdir()):
            raise ValueError("Use a new empty run directory")
        manifest = {"plan": plan, "nonce": secrets.token_hex(20)}
        cases.save(metadata, manifest)
    plan_hash = cases.digest(manifest)
    stop = threading.Event()

    def pair(job):
        for path, _, arm in paths(directory, [job]):
            if stop.is_set():
                return
            if path.exists():
                previous = json.loads(path.read_text())
                if previous.get("plan_hash") != plan_hash:
                    raise ValueError("Stale trial")
                if previous["outcome"] != "unavailable":
                    continue
                # Only host failures can be retried on explicit resume, never wrong answers.
                cases.save(directory / "attempts" / (secrets.token_hex(12) + ".json"), previous)
            trace = trial(
                tasks[job["case"]],
                job,
                arm,
                plan["profiles"][job["profile"]],
                files,
                names,
                plan["timeout"],
                invoke,
                against=against,
            )
            trace.update(plan_hash=plan_hash, blind_id=cases.digest([manifest["nonce"], path.name])[:24])
            cases.save(path, trace)
            if trace["outcome"] == "unavailable":
                stop.set()
            if plan["split"] == "dev":
                print(path.stem, trace["outcome"], trace.get("error", ""), flush=True)
            else:
                print("Saved holdout trial.", flush=True)

    with ThreadPoolExecutor(max_workers=workers) as pool:
        list(pool.map(pair, plan["jobs"]))
    if stop.is_set():
        raise ValueError("Stopped on host failure. Inspect unavailable trials and resume the same run.")


def replay(tasks, records):
    """Regrade recorded decisions without resampling or rewriting the original traces."""
    for row in records:
        if row["outcome"] == "unavailable":
            continue
        task, history = tasks[row["case"]], []
        code = None
        for call in row["calls"]:
            if code or cases.digest(cases.public_prompt(task, history)) != call["prompt_hash"]:
                raise ValueError("Replay diverged from the recorded prompts. Run again.")
            if not call["answer"].strip():
                code, critical = "empty_answer", False
            else:
                code, critical = cases.grade(task, call["answer"], history)
        if not code:
            raise ValueError("Replay needs an unobserved follow-up. Run again.")
        row.update(outcome=code, critical=critical)


def read_run(directory, data):
    manifest = json.loads((directory / "manifest.json").read_text())
    plan = manifest["plan"]
    if cases.digest(data) != plan["dataset"]:
        raise ValueError("Dataset fingerprint mismatch")
    tasks = {c["id"]: c for c in data[plan["split"]]}
    records = []
    expected = cases.digest(manifest)
    for path, job, arm in paths(directory, plan["jobs"]):
        if not path.is_file():
            raise ValueError("Incomplete run. Resume before scoring.")
        record = json.loads(path.read_text())
        if (
            record.get("plan_hash") != expected
            or record["case"] != job["case"]
            or record["arm"] != arm
            or record["repeat"] != job["repeat"]
            or record["profile"] != job["profile"]
            or record["blind_id"] != cases.digest([manifest["nonce"], path.name])[:24]
        ):
            raise ValueError(f"Trial identity mismatch in {path.name}")
        records.append(record)
    return plan, tasks, records
