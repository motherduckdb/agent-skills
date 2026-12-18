#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["duckdb==2.0.1"]
# ///
"""Paired skill evals. Plan first. Only run and judge consume model calls."""

from __future__ import annotations

import argparse
import fcntl
import json
import os
import sys
from pathlib import Path

from _lib.behavior import agents, cases, report, review, run
from _lib.repo import ROOT

PROFILES = ROOT / "evals/paired/profiles.json"


def positive(value):
    v = int(value)
    if v < 1:
        raise argparse.ArgumentTypeError("Use a positive integer")
    return v


def parse():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--dataset", type=Path, help="Directory holding the dev and holdout JSON files")
    cli.add_argument("--profiles", type=Path, default=PROFILES)
    sub = cli.add_subparsers(dest="op", required=True)
    sub.add_parser("validate")
    freeze = sub.add_parser("freeze", help="Validate a new dataset and create its manifest")
    freeze.add_argument("--version", required=True)
    for action in ("plan", "run"):
        cmd = sub.add_parser(action)
        cmd.add_argument("--models", nargs="+", required=True)
        cmd.add_argument("--split", choices=cases.SPLITS, default="dev")
        cmd.add_argument("--tasks", nargs="+")
        cmd.add_argument("--tracks", nargs="+", choices=cases.TRACKS)
        cmd.add_argument("--candidate", type=Path, default=ROOT)
        cmd.add_argument("--against", type=Path, help="Baseline checkout instead of an empty catalog")
        cmd.add_argument("--repeats", type=positive, default=3)
        cmd.add_argument("--seed", type=int, default=271828)
        cmd.add_argument("--timeout", type=positive, default=240)
        if action == "run":
            cmd.add_argument("--out", type=Path, required=True)
            cmd.add_argument("--max-calls", type=positive, required=True)
            cmd.add_argument("--workers", type=positive, default=1)
    for action in ("blind", "judge", "report", "calibrate"):
        cmd = sub.add_parser(action)
        cmd.add_argument("directory", type=Path)
        if action == "blind":
            cmd.add_argument("--out", type=Path, required=True)
        if action == "judge":
            cmd.add_argument("--reviewer", required=True)
            cmd.add_argument("--max-calls", type=positive, required=True)
            cmd.add_argument("--workers", type=positive, default=1)
            cmd.add_argument("--timeout", type=positive, default=180)
        if action == "report":
            cmd.add_argument("--manual", type=Path)
            cmd.add_argument("--replay", action="store_true")
        if action == "calibrate":
            cmd.add_argument("--manual", type=Path, required=True)
    cmd = sub.add_parser("compare")
    cmd.add_argument("old", type=Path)
    cmd.add_argument("new", type=Path)
    return cli.parse_args()


def cli():
    os.umask(0o077)
    args = parse()
    if args.op == "freeze":
        if not args.dataset:
            raise ValueError("Specify the new directory with --dataset before freeze")
        cases.validate(args.dataset, version=args.version)
        return 0
    if not args.dataset:
        args.dataset = cases.PRIVATE if cases.PRIVATE.is_dir() else cases.EXAMPLES
        if args.op != "compare":
            print(f"Using dataset {args.dataset}", file=sys.stderr)
    if args.op == "validate":
        cases.validate(args.dataset)
        return 0
    if args.op == "compare":
        reports = [json.loads((p / "report.json").read_text()) for p in (args.old, args.new)]
        print(json.dumps(report.compare(*reports), indent=2))
        return 0
    data = cases.load(args.dataset)
    profiles = json.loads(args.profiles.read_text())
    if args.op in ("plan", "run"):
        if args.split == "holdout" and (args.tasks or args.tracks):
            raise ValueError("Run the holdout as a complete split")
        tasks = {
            c["id"]: c
            for c in data[args.split]
            if (not args.tasks or c["id"] in args.tasks) and (not args.tracks or c["track"] in args.tracks)
        }
        if not tasks or (args.tasks and set(args.tasks) != tasks.keys()):
            raise ValueError("Empty selection or requested cases outside the selected split/tracks")
        args.dataset_hash = cases.digest(data)
        files, names, candidate = agents.snapshot(args.candidate)
        against = agents.snapshot(args.against) if args.against else None
        if any(not cases.SLUG.fullmatch(name) or name not in profiles for name in args.models):
            raise ValueError("Unknown or invalid model profile")
        models = {n: agents.resolve(profiles[n]) for n in args.models}
        plan = run.make_plan(args, tasks, models, candidate)
        if against:
            plan["against"] = against[2]
        print(
            json.dumps(
                {
                    "split": args.split,
                    "cases": len(tasks),
                    "profiles": models,
                    "candidate": candidate,
                    "against": plan.get("against"),
                    "dataset": plan["dataset"],
                    "paired_trials": len(plan["jobs"]),
                    "max_model_calls": plan["max_calls"],
                    "extra_judge_calls": sum(c["track"] == "advice" for c in tasks.values())
                    * len(models)
                    * 2
                    * args.repeats,
                },
                indent=2,
            ),
            flush=True,
        )
        if args.op == "plan":
            return 0
        if plan["max_calls"] > args.max_calls:
            raise ValueError("Worst-case calls exceed --max-calls. Reduce the selection or repetitions.")
        directory = args.out
    else:
        directory = args.directory
        if not (directory / "manifest.json").is_file():
            raise ValueError("Missing run manifest")
    directory.mkdir(parents=True, mode=0o700, exist_ok=True)
    with (directory / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if args.op == "run":
            run.execute(plan, directory, tasks, files, names, args.workers, against=against)
        plan, tasks, records = run.read_run(directory, data)
        if args.op == "report" and args.replay:
            run.replay(tasks, records)
        items = review.review_packets(records, tasks)
        if args.op == "run":
            unavailable = sum(row["outcome"] == "unavailable" for row in records)
            print(f"{len(items)} blind reviews required. {unavailable} infrastructure failures.")
            return 2 if unavailable else 0
        if args.op == "blind":
            review.export(args.out, items)
            print(f"Exported {len(items)} shuffled items. Keep this file private.")
            return 0
        if args.op == "judge":
            reviewer = agents.resolve(profiles[args.reviewer])
            if len(items) > args.max_calls:
                raise ValueError("Judging exceeds --max-calls")
            review.auto(
                directory,
                items,
                reviewer,
                set(json.loads((ROOT / "skills/catalog.json").read_text())),
                args.workers,
                args.timeout,
            )
            print(f"{len(items)} automated assessments. Calibrate with human labels before promotion.")
            return 0
        if args.op == "calibrate":
            print(json.dumps(review.agreement(directory, items, args.manual), indent=2))
            return 0
        labels, reviewers = review.reviewed(directory, items, args.manual)
        result = report.summarize(plan, tasks, records, labels, reviewers)
        if args.replay:
            result["replayed_by"] = run.implementation_hash()
        cases.save(directory / "report.json", result)
        markdown = report.display(result)
        (directory / "report.md").write_text(markdown)
        print(markdown)
        return 2 if any(m["incomplete_cases"] for m in result["models"].values()) else 0


if __name__ == "__main__":
    try:
        sys.exit(cli())
    except (ValueError, KeyError, OSError, agents.InfrastructureError) as err:
        sys.exit(f"Evaluation stopped. {err}")
