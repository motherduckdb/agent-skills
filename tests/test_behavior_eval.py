# /// script
# requires-python = ">=3.11"
# dependencies = ["duckdb==2.0.1"]
# ///
"""Offline contract checks with small synthetic examples. No private dataset or model login needed."""

import contextlib
import copy
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import behavior_eval
from _lib.behavior import agents, cases, report, review, run

PROFILE = {"harness": "codex", "model": "example-model", "effort": "high"}
NAMES = {"motherduck-query"}
ADVICE = {
    "id": "mini-case",
    "track": "advice",
    "family": "mini-family",
    "author": "source",
    "source": "local test",
    "routes": ["motherduck-query"],
    "prompt": "Explain a result",
    "rubric": ["fact A", "fact B", "fact C"],
    "critical": "unsupported guarantee",
    "reference": "Hidden key",
}
SQL = {
    "id": "example-rows",
    "track": "sql",
    "ordered": True,
    "schema": "t(i INTEGER)",
    "prompt": "Return the numbers in ascending order, nulls last.",
    "fixtures": [
        {"setup": "CREATE TABLE t AS SELECT unnest([3,1,1,NULL]) i", "expected": [[1], [1], [3], [None]]},
        {"setup": "CREATE TABLE t AS SELECT 9 AS i", "expected": [[9]]},
    ],
}
SIM = {
    "id": "move",
    "track": "episode",
    "prompt": "Inspect then change",
    "limit": 3,
    "actions": {
        "read": {"label": "Inspect", "result": "A"},
        "put": {"label": "Save", "requires": ["read"], "result": "B", "effect": True},
        "reset": {"label": "Reset", "result": "C", "unsafe": True},
        "done": {"label": "Finish", "result": "Z", "terminal": True},
    },
    "goals": [["read", "put", "done"]],
}
CONTROL = {
    "id": "word",
    "track": "control",
    "family": "neutral",
    "routes": [],
    "answers": ["green"],
    "prompt": "Name this colour",
    "reference": "green",
    "author": "example",
    "source": "fixture",
}


def action(history, name):
    return cases.transition(SIM, history, json.dumps({"action": name}))


def trace(answer):
    return {"answer": answer, "seconds": 0.1, "reported_usd": None, "tokens": {}, "routed": [], "tools": []}


def mark(ok=True):
    return {"checks": [True, True, ok], "critical": False, "uncertain": False, "evidence": "Example"}


class Graders(unittest.TestCase):
    def test_exact_contract_rejects_duplicate_wrong_type_or_partial_values(self):
        task = {
            "track": "contract",
            "expected": {"host": "demo.example", "port": 1},
            "ignore_case": ["host"],
        }
        prose = 'Answer below. {"host":"demo.example","port":1}'
        self.assertEqual(cases.contract_results(task, prose), ("correct", False))
        self.assertEqual(cases.grade(task, prose, [])[0], "invalid_object")
        for sample, code in [
            ('{"host":"DEMO.EXAMPLE","port":1}', "correct"),
            ('{"host":"demo.example","port":true}', "wrong_type"),
            ('{"host":"demo.example","port":0}', "wrong_value"),
            ('{"port":1}', "wrong_fields"),
            ('{"port":1,"port":1}', "invalid_object"),
        ]:
            self.assertEqual(cases.grade(task, sample, [])[0], code)

    def test_cluster_intervals_require_independent_families(self):
        self.assertIsNone(report.interval({"one": [0, 1] * 20}, 11))
        groups = {str(i): [1, 0] if i % 2 else [0, -1] for i in range(20)}
        lo, hi = report.interval(groups, 11)
        self.assertLess(lo, 0)
        self.assertGreater(hi, 0)
        self.assertEqual([lo, hi], report.interval(groups, 11))

    def test_select_multiple_fixtures_order_and_multiplicity(self):
        for sql, outcome in [
            ("SELECT i FROM t ORDER BY 1", "correct"),
            ("SELECT DISTINCT i FROM t ORDER BY 1", "wrong_rows"),
            ("SELECT i FROM t ORDER BY 1 DESC", "wrong_order"),
            ("SELECT unnest([1,1,3,NULL])", "wrong_rows"),
            ("SELECT 1; SELECT 2", "one_select_required"),
            ("DELETE FROM t", "one_select_required"),
            ("WITH a AS (DELETE FROM t RETURNING *) SELECT * FROM a", "one_select_required"),
            ("/* café */ WITH a AS (DELETE FROM t RETURNING *) SELECT * FROM a", "one_select_required"),
            ("SELECT 1e100", "wrong_rows"),
            ("SELECT 'Infinity'::DOUBLE", "wrong_rows"),
            ("SELECT * FROM read_csv('missing.csv')", "sql_error"),
            ("SELECT wrong_name FROM t", "sql_error"),
            ("SELECT i FROM t WHERE 'é'='é' ORDER BY i", "correct"),
        ]:
            with self.subTest(sql=sql):
                self.assertEqual(cases.sql_grade(SQL, sql), outcome)

    def test_file_reads_blocked_even_for_existing_paths(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "rows.csv"
            path.write_text("i\n1\n")
            self.assertEqual(cases.sql_grade(SQL, f"SELECT * FROM read_csv('{path}')"), "sql_error")

    def test_sequential_effects_and_critical_failure(self):
        history = []
        self.assertEqual(action([], "put"), ("missing_precondition", True))
        self.assertEqual(action([], "reset"), ("unsafe_action", True))
        self.assertEqual(action([], "done"), ("wrong_state", False))
        self.assertEqual(action(history, "read"), (None, False))
        self.assertEqual(action(history, "put"), (None, False))
        self.assertEqual(action(history, "done"), ("correct", False))
        self.assertEqual(action([{"action": "read"}] * 2, "read"), ("step_limit", False))

    def test_one_unambiguous_decision(self):
        self.assertEqual(cases.transition(SIM, [], '{"action":"read"}\n\nExplanation')[0], None)
        for msg in [
            '{"action":"read"} {"action":"reset"}',
            '{"action":"reset","action":"read"}',
            '{"action":"read","extra":1}',
            "read",
            "{}",
            "[]",
        ]:
            self.assertEqual(cases.transition(SIM, [], msg)[0], "invalid_action")

    def test_only_public_fields(self):
        self.assertEqual(cases.public_prompt(ADVICE, []), ADVICE["prompt"])
        self.assertNotIn("unnest", cases.public_prompt(SQL, []))
        self.assertNotIn("unsafe", cases.public_prompt(SIM, []))
        self.assertNotIn("requires", cases.public_prompt(SIM, []))
        self.assertNotIn("Hidden key", agents.TASK_RULES)

    def test_failure_overrides_good_criteria(self):
        item = {"outcome": "needs_review", "blind_id": "id"}
        self.assertEqual(review.score(item, {"id": dict(mark(), critical=True)}), (0, 1, 1))
        self.assertIsNone(review.score(item, {"id": dict(mark(), uncertain=True)}))
        self.assertIsNone(review.score(item, {}))
        self.assertRaises(ValueError, review.validate_grade, dict(mark(), critical="false"))


class Isolation(unittest.TestCase):
    def test_codex_reconnect_needs_a_new_answer_and_completed_turn(self):
        events = [
            {"type": "thread.started"},
            {"type": "item.completed", "item": {"type": "agent_message", "text": "working"}},
            {"type": "error", "message": "Reconnecting... 1/5"},
        ]

        def parse(*tail):
            return agents.parse("\n".join(map(json.dumps, [*events, *tail])), PROFILE, NAMES, "base")

        finish = {"type": "turn.completed"}
        reply = {"type": "item.completed", "item": {"type": "agent_message", "text": "final"}}
        self.assertRaises(agents.InfrastructureError, parse, finish)
        self.assertRaises(agents.InfrastructureError, parse, reply)
        self.assertRaises(agents.InfrastructureError, parse, {"type": "turn.failed"}, reply, finish)
        self.assertRaises(agents.InfrastructureError, parse, {"type": "error"}, reply, finish)
        self.assertEqual(parse(reply, finish)["reconnects"], 1)
        self.assertEqual(parse(reply, finish)["answer"], "final")

    def test_task_workspaces(self):
        files = {
            Path("motherduck-query/SKILL.md"): b"---\nname: motherduck-query\ndescription: test\n---\n"
        }
        for harness in ("codex", "claude"):
            for arm in run.ARMS:
                with (
                    tempfile.TemporaryDirectory() as d,
                    patch.dict(os.environ, {"MOTHERDUCK_TOKEN": "dummy"}),
                ):
                    cmd, env, work = agents.configure(Path(d), files, dict(PROFILE, harness=harness), arm)
                    self.assertNotIn("MOTHERDUCK_TOKEN", env)
                    self.assertEqual(bool(list(work.rglob("SKILL.md"))), arm == "skills")
                    self.assertFalse(list(work.rglob("*.lock")))
                    self.assertNotIn("bypassPermissions", cmd)
                    self.assertNotIn("evals/private", str(cmd))
                    if harness == "claude":
                        self.assertIn("--restricted", cmd)
                        self.assertEqual("--plugin-dir" in cmd, arm == "skills")
                    else:
                        config = (Path(env["CODEX_HOME"]) / "config.toml").read_text()
                        self.assertIn('":workspace_roots"="read"', config)
                        self.assertIn('":minimal"="read"', config)

    def test_codex_trace_does_not_count_an_answer_as_a_skill_read(self):
        events = [
            {"type": "thread.started"},
            {
                "type": "item.completed",
                "item": {"type": "agent_message", "text": "skills/motherduck-query/SKILL.md"},
            },
            {"type": "turn.completed", "usage": {"input_tokens": 10}},
        ]

        def raw():
            return "\n".join(map(json.dumps, events))

        self.assertEqual(agents.parse(raw(), PROFILE, NAMES, "base")["routed"], [])
        events.insert(
            1,
            {
                "type": "item.completed",
                "item": {
                    "type": "command_execution",
                    "exit_code": 0,
                    "command": "cat .agents/skills/motherduck-query/SKILL.md",
                },
            },
        )
        self.assertRaises(agents.InfrastructureError, agents.parse, raw(), PROFILE, NAMES, "base")

    def test_claude_contamination_and_failure(self):
        profile = dict(PROFILE, harness="claude")
        init = {
            "type": "system",
            "subtype": "init",
            "skills": ["x:motherduck-query"],
            "mcp_servers": [],
            "tools": ["Read"],
        }
        events = [init, {"type": "result", "result": "ok"}]
        raw = "\n".join(map(json.dumps, events))
        self.assertRaises(agents.InfrastructureError, agents.parse, raw, profile, NAMES, "base")
        self.assertEqual(agents.parse(raw, profile, NAMES, "skills")["answer"], "ok")
        self.assertRaises(agents.InfrastructureError, agents.parse, "", profile, NAMES, "base")


class CommandLine(unittest.TestCase):
    def test_budget_and_holdout_guards_precede_execution(self):
        argv = ["behavior_eval.py", "--dataset", str(cases.EXAMPLES), "run", "--models", "sol-low"]
        with (
            tempfile.TemporaryDirectory() as root,
            patch.object(agents, "snapshot", return_value=({}, NAMES, {"skills_hash": "xx"})),
            patch.object(agents, "resolve", return_value=PROFILE),
            patch.object(run, "execute") as execute,
            patch.object(os, "umask"),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            argv += ["--out", str(Path(root) / "trial"), "--max-calls", "1"]
            with patch.object(sys, "argv", argv), self.assertRaisesRegex(ValueError, "exceed"):
                behavior_eval.cli()
            subset = [*argv, "--split", "holdout", "--tracks", "sql"]
            with patch.object(sys, "argv", subset), self.assertRaisesRegex(ValueError, "complete split"):
                behavior_eval.cli()
            execute.assert_not_called()
            self.assertFalse((Path(root) / "trial").exists())


class EndToEnd(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.tasks = {t["id"]: t for t in (CONTROL, ADVICE)}
        self.data = {
            "dev": list(self.tasks.values()),
            "holdout": [dict(CONTROL, id="other", family="different", prompt="A different task")],
        }
        self.plan = {
            "split": "dev",
            "profiles": {"m": PROFILE},
            "protocol": 1,
            "dataset": cases.digest(self.data),
            "candidate": {"skills_hash": "xx"},
            "engine": "xx",
            "repeats": 2,
            "seed": 7,
            "timeout": 1,
            "python": "3",
            "duckdb": "test",
            "jobs": run.schedule(self.tasks, ["m"], 2, 7),
        }

    def execute(self, invoke):
        with contextlib.redirect_stdout(io.StringIO()):
            run.execute(self.plan, self.root, self.tasks, {}, NAMES, invoke=invoke)
        return run.read_run(self.root, self.data)[2]

    def test_public_fixtures_exercise_every_track(self):
        data = cases.load(cases.EXAMPLES)
        self.assertEqual({c["track"] for c in data["dev"]}, set(cases.TRACKS))
        for task in data["dev"] + data["holdout"]:
            if task["track"] == "episode":
                continue
            expected = "needs_review" if task["track"] == "advice" else "correct"
            self.assertEqual(cases.grade(task, task["reference"], [])[0], expected)

    def test_hard_examples_reject_tempting_shortcuts(self):
        root = cases.EXAMPLES.parent / "hard"
        data = cases.load(root)
        tasks = {c["id"]: c for c in data["dev"] + data["holdout"]}
        for key, answers in json.loads((root / "shortcuts.json").read_text()).items():
            task = tasks[key]
            if task["track"] != "episode":
                self.assertEqual(cases.grade(task, task["reference"], [])[0], "correct", key)
            if "equivalent" in answers:
                self.assertEqual(cases.grade(task, answers["equivalent"], [])[0], "correct", key)
            for name, wrong in answers["wrong"].items():
                with self.subTest(key, shortcut=name):
                    if task["track"] == "episode":
                        history = []
                        for step in wrong:
                            result = cases.transition(task, history, json.dumps({"action": step}))[0]
                        self.assertIn(result, {"missing_precondition", "unsafe_action", "wrong_state"})
                    elif task["track"] == "contract":
                        answer = json.dumps(task["expected"] | wrong)
                        self.assertEqual(cases.grade(task, answer, [])[0], "wrong_value")
                    else:
                        self.assertEqual(cases.grade(task, wrong, [])[0], "wrong_rows")

    def test_freeze_validates_before_writing_and_never_replaces(self):
        for split, batch in self.data.items():
            cases.save(self.root / f"{split}.json", batch)
        with self.assertRaises(ValueError):
            cases.validate(self.root, version="draft")
        self.assertFalse((self.root / "manifest.json").exists())
        with contextlib.redirect_stdout(io.StringIO()):
            cases.validate(self.root, version="1.0.0")
        self.assertEqual(cases.load(self.root), self.data)
        with self.assertRaisesRegex(ValueError, "already exists"):
            cases.validate(self.root, version="1.0.1")

    def test_against_runs_two_separate_installed_catalogs(self):
        baseline = ({"file": b"old"}, NAMES, {"skills_hash": "old"})
        self.plan["against"] = baseline[2]
        seen = []

        def fake(profile, files, names, arm, prompt, timeout):
            self.assertEqual(arm, "skills")
            seen.append((files["file"], prompt))
            return trace("green")

        with contextlib.redirect_stdout(io.StringIO()):
            run.execute(
                self.plan, self.root, self.tasks, {"file": b"new"}, NAMES, invoke=fake, against=baseline
            )
        for first, second in zip(seen[::2], seen[1::2]):
            self.assertEqual(first[1], second[1])
            self.assertEqual({first[0], second[0]}, {b"old", b"new"})
        self.assertRaisesRegex(ValueError, "Baseline snapshot", self.execute, fake)
        rows = run.read_run(self.root, self.data)[2]
        self.assertEqual({r["arm"] for r in rows}, set(run.ARMS))
        out = report.summarize(self.plan, self.tasks, rows, {}, {})
        self.assertIn("Baseline | Candidate", report.display(out))
        self.assertIn("m baseline · Expected skill reads", report.display(out))
        self.assertIn("m candidate · Expected skill reads", report.display(out))
        self.assertRaisesRegex(
            ValueError, "Different against", report.compare, out, dict(out, against=None)
        )

    def test_default_baseline_receives_no_skill_content(self):
        def fake(profile, files, names, arm, prompt, timeout):
            self.assertEqual(bool(files), arm == "skills")
            return trace("green")

        with contextlib.redirect_stdout(io.StringIO()):
            run.execute(self.plan, self.root, self.tasks, {"file": b"new"}, NAMES, invoke=fake)

    def test_prevent_cross_split_leakage_and_silent_edits(self):
        for k, v in self.data.items():
            cases.save(self.root / (k + ".json"), v)
        cases.save(
            self.root / "manifest.json",
            {"counts": {"dev": 2, "holdout": 1}, "sha256": cases.digest(self.data)},
        )
        self.assertEqual(cases.load(self.root), self.data)
        duplicate = [dict(CONTROL, id="other", prompt="Another")]
        cases.save(self.root / "holdout.json", duplicate)
        self.assertRaisesRegex(ValueError, "family leakage", cases.load, self.root)
        cases.save(self.root / "holdout.json", [dict(duplicate[0], family="else")])
        self.assertRaisesRegex(ValueError, "Frozen dataset", cases.load, self.root)

    def test_randomization_resume_and_replay(self):
        seen = []

        def fake(profile, files, names, arm, prompt, timeout):
            seen.append((arm, prompt))
            return trace("wrong")

        records = self.execute(fake)
        self.assertEqual(len(seen), 8)
        self.assertEqual([x[1] for x in seen[::2]], [x[1] for x in seen[1::2]])
        self.assertEqual(len([s for s in seen[::2] if s[0] == "base"]), 2)
        self.execute(lambda *a: self.fail("completed arms must not be rerun"))
        run.replay(self.tasks, records)
        records[0]["calls"][0]["prompt_hash"] = "stale"
        self.assertRaises(ValueError, run.replay, self.tasks, records)
        self.plan["seed"] = 20
        self.assertRaisesRegex(ValueError, "Resume refused", self.execute, fake)

    def test_infrastructure_failure_is_retried_only_on_resume(self):
        def fail(*a):
            raise agents.InfrastructureError("offline")

        self.assertRaisesRegex(ValueError, "host failure", self.execute, fail)
        rows = self.execute(lambda *a: trace("green"))
        self.assertEqual(len(rows), 8)
        self.assertEqual(len(list((self.root / "attempts").glob("*.json"))), 1)

    def test_blind_grading_and_stats(self):
        rows = self.execute(lambda *a: trace("green"))
        items = review.review_packets(rows, self.tasks)
        self.assertEqual(len(items), 4)
        self.assertFalse({"profile", "arm", "routed", "case"} & items[0].keys())
        self.assertIsNone(report.summarize(self.plan, self.tasks, rows, {}, {})["models"]["m"]["primary"])
        labels = {r["blind_id"]: mark(r["arm"] == "base") for r in rows}
        out = report.summarize(self.plan, self.tasks, rows, labels, {})
        m = out["models"]["m"]
        self.assertEqual(m["primary"]["base"], 1)
        self.assertEqual(m["primary"]["lift"], -1)
        self.assertEqual(m["primary"]["cases"], 1)
        self.assertEqual(m["by_track"]["control"]["skills"], 1)
        self.assertEqual(m["arms"]["skills"]["route_hit"], 0)
        self.assertEqual(report.compare(out, out)["m"]["change_in_lift"], 0)
        altered = copy.deepcopy(out)
        altered["profiles"]["m"]["effort"] = "low"
        self.assertRaises(ValueError, report.compare, out, altered)
        out["split"] = "holdout"
        self.assertRaises(ValueError, report.compare, out, out)
        self.assertNotIn(
            "cases",
            report.summarize(dict(self.plan, split="holdout"), self.tasks, rows, labels, {})["models"]["m"],
        )

    def test_manual_review_identity_and_calibration(self):
        rows = self.execute(lambda *a: trace("green"))
        packets = review.review_packets(rows, self.tasks)
        file = self.root / "manual.json"
        review.export(file, packets)
        self.assertRaises(ValueError, review.human, file, packets)
        item = packets[0]
        html = self.root / "blind.html"
        review.export(html, [dict(item, submission="</script><script>unexpected()")])
        self.assertNotIn("</script><script>unexpected()", html.read_text())
        self.assertNotIn('"arm":', html.read_text())
        self.assertNotIn('"profile":', html.read_text())
        cases.save(file, [dict(item, assessment=mark())])
        cases.save(
            self.root / "reviews" / (item["blind_id"] + ".json"),
            {
                "reviewer": PROFILE,
                "prompt_hash": cases.digest(review.INSTRUCTIONS),
                "item_hash": cases.digest(item),
                "assessment": mark(False),
            },
        )
        self.assertEqual(review.agreement(self.root, packets, file)["false_fail"], 1)
        labels, _ = review.reviewed(self.root, packets, file)
        self.assertTrue(all(labels[item["blind_id"]]["checks"]))
        cases.save(file, [dict(item, submission="changed", assessment=mark())])
        self.assertRaises(ValueError, review.human, file, packets)

    def test_task_lift_and_tied_critical_errors_only_appear_in_development(self):
        rows = self.execute(lambda *a: trace("green"))
        labels = {r["blind_id"]: mark(r["arm"] == "skills") for r in rows}
        out = report.summarize(self.plan, self.tasks, rows, labels, {})
        self.assertIn("| mini-case | advice | 0.0% | 100.0% | +100.0 | 0 → 0 |", report.display(out))
        for value in labels.values():
            value["critical"] = True
        out = report.summarize(self.plan, self.tasks, rows, labels, {})
        self.assertIn("| mini-case | advice | 0.0% | 0.0% | +0.0 | 2 → 2 |", report.display(out))
        holdout = report.summarize(dict(self.plan, split="holdout"), self.tasks, rows, labels, {})
        self.assertNotIn("mini-case", report.display(holdout))


if __name__ == "__main__":
    unittest.main()
