import json
import unittest
from pathlib import Path
from strategy import evaluate


class StrategyTest(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(Path(__file__).with_name("example.json").read_text())

    def test_example(self):
        self.assertEqual(evaluate(self.data)["policy"], "linked")

    def test_budget(self):
        self.data["budget"] = 10
        self.assertIsNone(evaluate(self.data)["policy"])

    def test_provenance(self):
        r = evaluate(self.data)
        self.assertEqual(len(r["evidence"]), r["characters"])
        self.assertIn("Design note p.4", r["evidence"])
        self.assertNotIn("Cable length", r["evidence"])

    def test_query_leakage(self):
        self.data["query"] = "schedule"
        with self.assertRaises(ValueError):
            evaluate(self.data)

    def test_never_show_just_one_position(self):
        for budget in range(1, 201):
            self.data["budget"] = budget
            ids = evaluate(self.data)["ids"]
            self.assertEqual("limit" in ids, "update" in ids)

    def test_competing_claims(self):
        self.assertEqual(evaluate(self.data)["disputes"], ["maximum load"])
        self.data["budget"] = 100
        r = evaluate(self.data)
        self.assertIn("maximum load", r["suppressed"])
        self.assertNotIn("limit", r["ids"])
        self.assertIn("Abstain", r["directive"])

    def test_issue_requires_position(self):
        del self.data["facts"][1]["position"]
        with self.assertRaises(ValueError):
            evaluate(self.data)
