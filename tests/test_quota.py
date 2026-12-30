"""Regression cases for quota."""

import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

import permitgridforge as tool

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def load(name="quota"):
    return json.loads((EXAMPLES / (name + ".json")).read_text(encoding="utf8"))


def check(**changes):
    return tool.analyze({**load(), **changes}, EXAMPLES)


class QuotaTest(unittest.TestCase):
    def test_example_and_cli(self):
        payload = load()
        expected = load("quota.report")
        self.assertEqual(tool.analyze(payload, EXAMPLES), expected)
        self.assertEqual(payload, load())
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(tool.main([str(EXAMPLES / "quota.json"), "--json"]), 1)
        self.assertEqual(json.loads(output.getvalue()), expected)

    def test_unrepresentable_input(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "input.json"
            for invalid in ("1e999", "[" * 10000 + "0" + "]" * 10000):
                path.write_text(
                    json.dumps(load())[:-1] + ', "extra":' + invalid + "}", encoding="utf8"
                )
                stderr, stdout = io.StringIO(), io.StringIO()
                with redirect_stdout(stdout), redirect_stderr(stderr):
                    self.assertEqual(tool.main([str(path), "--json"]), 2)
                self.assertFalse(stdout.getvalue())
                self.assertIn("input error:", stderr.getvalue())

    def test_denial_classification(self):
        calls = check()["details"]["calls"]
        self.assertEqual(
            [(c["reason"], c["remaining"]) for c in calls],
            [(None, 0), ("quota_exhausted", 0), ("no_grant", None)],
        )

    def test_actor_isolation_and_unlimited_grant(self):
        grant = load()["grants"][0]
        calls = load()["calls"][:2]
        actors = [grant, dict(grant, actor="other"), dict(load("clean")["grants"][0], actor="free")]
        calls += [dict(calls[0], actor="other", id="next")]
        calls += [dict(calls[0], actor="free", id=str(i)) for i in range(3)]
        result = check(grants=actors, calls=calls)
        self.assertEqual(result["summary"]["denied"], 1)
        self.assertEqual(result["summary"]["unused_grants"], 0)
        self.assertIsNone(result["details"]["calls"][-1]["remaining"])

    def test_zero_budget_is_unused(self):
        grant = load()["grants"][0]
        result = check(grants=[dict(grant, max_calls=0)])
        self.assertEqual(result["summary"]["quota_denials"], 2)
        self.assertEqual(result["summary"]["unused_grants"], 1)

    def test_duplicate_and_bad_limits(self):
        grant = load()["grants"][0]
        with self.assertRaisesRegex(ValueError, "duplicate"):
            check(grants=[grant, dict(grant, max_calls=2)])
        for limit in (True, -1, 1.1, 10**9 + 1, None):
            with self.assertRaises(ValueError):
                check(grants=[dict(grant, max_calls=limit)])
