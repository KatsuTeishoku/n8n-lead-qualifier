import json
import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "app")))
import scorer

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
LABELED = os.path.join(ROOT, "samples", "labeled-leads.json")


class ScorerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(LABELED, encoding="utf-8") as handle:
            cls.rows = json.load(handle)

    def test_labeled_leads_match_the_published_rubric(self):
        self.assertGreaterEqual(len(self.rows), 18)
        for row in self.rows:
            result = scorer.score_lead(row["lead"])
            self.assertTrue(result["ok"], row["id"])
            self.assertEqual(result["score"], row["expected_score"], f"{row['id']} {result['factors']} {result['penalties']}")
            self.assertEqual(result["tier"], row["expected_tier"], row["id"])

    def test_employees_do_not_change_the_score(self):
        lead = dict(self.rows[0]["lead"])
        with_employees = scorer.score_lead(lead)
        lead.pop("employees", None)
        without = scorer.score_lead(lead)
        self.assertEqual(with_employees["score"], without["score"])

    def test_internal_director_is_not_an_intern(self):
        points, label, low = scorer.authority("Internal Communications Director")
        self.assertEqual((points, label, low), (25, "decision", False))

    def test_budget_boundaries(self):
        self.assertEqual(scorer.parse_budget(24999)[0], 18)
        self.assertEqual(scorer.parse_budget(25000)[0], 25)
        self.assertEqual(scorer.parse_budget(1999)[0], 6)
        self.assertEqual(scorer.parse_budget(2000)[0], 12)
        self.assertEqual(scorer.parse_budget("8k")[0], 18)
        self.assertEqual(scorer.parse_budget("no budget")[0], 0)
        self.assertEqual(scorer.parse_budget("")[0], 5)
        self.assertEqual(scorer.parse_budget(None)[0], 5)

    def test_invalid_leads_have_no_tier(self):
        missing = scorer.score_lead({"name": "Ana", "email": ""})
        bad = scorer.score_lead({"name": "Ana", "email": "not-an-email"})
        short = scorer.score_lead({"name": "A", "email": "a@b.co"})
        self.assertFalse(missing["ok"])
        self.assertFalse(bad["ok"])
        self.assertFalse(short["ok"])
        self.assertNotIn("tier", missing)

    def test_tiers(self):
        self.assertEqual(scorer.tier_for(75), "hot")
        self.assertEqual(scorer.tier_for(74), "warm")
        self.assertEqual(scorer.tier_for(45), "warm")
        self.assertEqual(scorer.tier_for(44), "cold")

    def test_llm_inside_tolerance_can_change_the_tier(self):
        accepted = scorer.accept(70, 80, True, tolerance=15)
        self.assertEqual(accepted, {"score": 80, "tier": "hot", "source": "llm", "review_required": False})

    def test_llm_outside_tolerance_cannot_invent_a_hot_lead(self):
        accepted = scorer.accept(10, 100, True, tolerance=15)
        self.assertEqual(accepted["source"], "rubric")
        self.assertEqual(accepted["score"], 10)
        self.assertEqual(accepted["tier"], "cold")
        self.assertTrue(accepted["review_required"])

    def test_garbage_llm_score_falls_back(self):
        accepted = scorer.accept(63, "hot", True, tolerance=15)
        self.assertEqual(accepted["source"], "rubric")
        self.assertEqual(accepted["score"], 63)
        self.assertTrue(accepted["review_required"])

    def test_llm_down_is_not_a_review(self):
        accepted = scorer.accept(63, None, False, tolerance=15)
        self.assertFalse(accepted["review_required"])
        self.assertEqual(accepted["source"], "rubric")


if __name__ == "__main__":
    unittest.main()
