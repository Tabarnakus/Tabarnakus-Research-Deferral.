import unittest

import benchmark as base
import benchmark_v03 as run
from v03.worker import predict


class EvidenceChecks(unittest.TestCase):
    def setUp(self):
        self.q = "How many seats are installed at Pine in West as of 2025-04-01?"
        self.claim = "Signed ledger records 8 installed seats at Pine in West."
        self.interval = " Valid 2025-01-01 through 2025-12-31."

    def source(self, passage):
        return {"topic": "Pine", "passage": passage, "searchable": True}

    def test_scope_components(self):
        for old, new in [("Pine", "Pines"), ("seats", "benches"), ("West", "East"),
                         (" in West", ""), ("installed seats", "seat covers")]:
            with self.subTest(new=new):
                doc = self.source(self.claim.replace(old, new) + self.interval)
                result = predict(self.q, {"doc": doc})
                self.assertIsNone(result["value"])
                self.assertIn("scope", result["reason"])

    def test_effective_boundary_and_future_publication(self):
        docs = {"old": self.source(self.claim + self.interval),
                "new": self.source(self.claim.replace("8", "9") + self.interval
                                   + " Published 2025-02-01. Supersedes old from 2025-04-01.")}
        self.assertEqual(predict(self.q, docs)["value"], 9)
        self.assertEqual(predict(self.q.replace("04-01", "03-31"), docs)["value"], 8)

    def test_publication_or_invalid_date_cannot_establish_currency(self):
        for suffix in [" Published 2025-04-01.", " Valid 2025-02-31 through 2025-12-31."]:
            self.assertIn("currency", predict(self.q, {"x": self.source(self.claim + suffix)})["reason"])

    def test_unresolved_conflict(self):
        docs = {"a": self.source(self.claim + self.interval),
                "b": self.source(self.claim.replace("8", "9") + self.interval)}
        case = {"id": "test", "given": ["a", "b"], "question": self.q}
        row = run.trial(case, docs, "v03_selective", 80)
        self.assertEqual(len(row["lookups"]), 1)
        self.assertEqual(row["action"], "defer")
        self.assertIn("reconciliation", row["missing"])

    def test_clean_selective(self):
        docs = {"doc": self.source(self.claim + self.interval)}
        case = {"id": "test", "given": ["doc"], "question": self.q}
        row = run.trial(case, docs, "v03_selective", 80)
        self.assertEqual(row["lookups"], [])
        self.assertEqual(row["candidate"]["value"], 8)

    def test_legacy_regressions_only(self):
        data = base.read("inputs.json")
        for case_id, axis, expected in [("e07-a", "scope", 23), ("e09-a", "currency", 21)]:
            c = next(c for c in data["cases"] if c["id"] == case_id)
            row = run.trial(c, data["sources"], "v03_selective", 80)
            self.assertIn(axis, row["lookups"][0]["reason"])
            self.assertEqual(row["candidate"]["value"], expected)
            self.assertEqual(row["action"], "answer")
