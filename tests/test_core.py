import unittest

from phenorank.core import DEMO, analyze


class PhenoRankTests(unittest.TestCase):
    def test_demo_ranks_matching_disease_first(self):
        result = analyze(DEMO)
        self.assertEqual(result["top_disease"]["id"], "MONDO:001")
        self.assertEqual(result["candidate_diseases"], 5)
        self.assertGreater(result["top2_margin"], 0)

    def test_leave_one_out_reports_every_observation(self):
        result = analyze(DEMO)
        self.assertEqual(len(result["leave_one_out"]), 3)
        self.assertEqual(result["leave_one_out_top1"], "3/3")

    def test_excluded_phenotype_penalizes_contradiction(self):
        result = analyze(DEMO)
        heart = next(item for item in result["ranking"] if item["id"] == "MONDO:002")
        self.assertEqual(heart["contradictions"], 1)

    def test_empty_observed_fails(self):
        payload = {**DEMO, "patient": {"observed": [], "excluded": []}}
        with self.assertRaisesRegex(ValueError, "observed"):
            analyze(payload)


if __name__ == "__main__":
    unittest.main()
