# /// script
# requires-python = ">=3.11"
# dependencies = ["duckdb==2.0.1"]
# ///
"""Offline checks for the expert set: wrong answers must fail, and the engine must confirm every prediction."""

import json
import sys
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
HARD = ROOT / "evals" / "paired" / "expert"
sys.path.insert(0, str(ROOT / "scripts"))

from _lib.behavior import cases
from _lib.behavior.sql_check import MOTHERDUCK_DEFAULTS


def read(name):
    return json.loads((HARD / f"{name}.json").read_text())


CASES = {case["id"]: case for split in ("dev", "holdout") for case in read(split)}


def play(case, path):
    """Follow a list of actions until the simulation ends."""
    history = []
    for name in path.split():
        outcome, _ = cases.transition(case, history, json.dumps({"action": name}))
        if outcome:
            return outcome
    return "unfinished"


def judge(job):
    case, miss = job
    if case["track"] == "episode":
        return play(case, miss["answer"])
    if case["track"] == "sql":
        return cases.sql_grade(case, miss["answer"])
    return cases.grade(case, miss["answer"], [])[0]


def rows(setup, statements, settings):
    """Run statements one by one in autocommit mode. A failed one leaves None and the client goes on."""
    out = []
    with duckdb.connect(config=settings) as con:
        con.execute(setup)
        for sql in statements:
            try:
                out.append(con.execute(sql).fetchall())
            except duckdb.Error:
                out.append(None)
    return out


def observed(mode, setup, field):
    settings = MOTHERDUCK_DEFAULTS
    if mode == "compare":
        where, field = field.split(": ", 1)
        settings = {"MotherDuck": MOTHERDUCK_DEFAULTS, "Plain DuckDB": {}}[where]
    one = mode in ("runs", "value")
    result = rows(setup, [field] if one else field.split("; "), settings)[-1]
    if mode == "runs":
        return result is not None
    if result is None:
        return "ERROR"
    value = result[0][0]
    if value is None:
        return "NULL"
    if isinstance(value, (bool, str)):
        return value
    return int(value) if value == int(value) else float(value)


class HardCases(unittest.TestCase):
    def test_every_near_miss_is_rejected(self):
        jobs = [
            (CASES[key], miss)
            for key, misses in read("near_misses").items()
            for miss in misses
        ]
        # Slow queries stop after 2 seconds each, so grade a few at a time.
        with ThreadPoolExecutor(3) as pool:
            outcomes = list(pool.map(judge, jobs))
        for (case, miss), outcome in zip(jobs, outcomes, strict=True):
            with self.subTest(case=case["id"], trap=miss["trap"]):
                self.assertNotIn(outcome, ("correct", "unfinished"))

    def test_checkable_cases_have_near_misses(self):
        checkable = {
            key
            for key, case in CASES.items()
            if case["track"] in ("sql", "contract", "episode")
        }
        self.assertEqual(checkable, set(read("near_misses")))

    def test_engine_confirms_every_prediction(self):
        checks = read("engine_checks")
        self.assertEqual(
            {key for key in CASES if key.startswith("hard-predict-")}, set(checks)
        )
        for key, check in checks.items():
            for name, field in CASES[key]["fields"].items():
                with self.subTest(case=key, field=field):
                    got = observed(check["mode"], check["setup"], field)
                    want = CASES[key]["expected"][name]
                    self.assertEqual((type(got), got), (type(want), want))


if __name__ == "__main__":
    unittest.main()
