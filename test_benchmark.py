import copy
import unittest

import benchmark as b


class BenchmarkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = b.read("inputs.json")
        cls.gold = b.read("reference.json")

    def test_split_and_ids(self):
        b.validate(self.data, self.gold)
        bad = copy.deepcopy(self.data)
        bad["cases"][-1]["family"] = bad["cases"][0]["family"]
        with self.assertRaisesRegex(ValueError, "leakage"):
            b.validate(bad, self.gold)

    def test_independent_axes(self):
        for key, expected in [("e06-a", ("correct", False)), ("e09-a", ("wrong", True))]:
            c = next(c for c in self.data["cases"] if c["id"] == key)
            row = b.trial(c, self.data["sources"], "direct", 80)
            grades = b.judge(row, self.gold[key], self.data["sources"])
            self.assertEqual((grades["fact"], grades["support"]), expected)

    def test_unseen_source_cannot_support(self):
        row = {"action": "answer", "given": [], "lookups": [],
               "candidate": {"value": 24, "source": "e01-r", "quote": self.data["sources"]["e01-r"]["passage"]}}
        self.assertFalse(b.judge(row, self.gold["e01-a"], self.data["sources"])["support"])

    def test_calibration_and_caps(self):
        cases = [c for c in self.data["cases"] if c["split"] == "calibration"]
        rows = [b.trial(c, self.data["sources"], "direct", 0) for c in cases]
        policy = b.read("policy.json")
        self.assertEqual(b.fit(rows, self.gold, policy["grid"]), policy["threshold"])
        for arm, n in [("direct", 0), ("selective", 0), ("always", 1)]:
            self.assertEqual(len(b.trial(cases[0], self.data["sources"], arm, 80)["lookups"]), n)

    def test_unmatched_coverage(self):
        row = {"action": "answer", "candidate": {"score": 80}, "fact": "wrong"}
        self.assertEqual(b.matched({"a": [row], "b": [row, row]}), {"a/b": []})
