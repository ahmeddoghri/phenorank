import copy
import unittest

from phenorank.core import DEMO, analyze


class ContradictionDirectionTest(unittest.TestCase):
    """The "contradictions" check previously flagged a disease as
    contradicted if EITHER the excluded term was an ancestor-or-self of the
    disease's predicted phenotype, OR the disease's predicted phenotype was
    an ancestor-or-self of the excluded term. Only the first direction is
    a genuine contradiction (the disease specifically predicts something
    within the excluded category). The second direction wrongly zeroed out
    any disease that merely predicted a BROADER category than the patient's
    specific excluded finding, even though the disease never claimed that
    specific finding and could manifest via a different, unexcluded
    phenotype under the same general term."""

    def test_disease_predicting_only_a_broader_category_is_not_falsely_contradicted(self):
        payload = copy.deepcopy(DEMO)
        # Patient specifically doesn't have seizures, but does have the
        # other two neurodevelopmental findings.
        payload["patient"] = {"observed": ["HP:0001249", "HP:0000252"], "excluded": ["HP:0001250"]}
        # This disease only commits to the broad "abnormality of the
        # nervous system" category, not specifically to seizures.
        payload["diseases"] = payload["diseases"] + [
            {"id": "MONDO:007", "label": "General neuro condition", "phenotypes": ["HP:0000707"]}
        ]
        result = analyze(payload)
        entry = next(item for item in result["ranking"] if item["id"] == "MONDO:007")
        self.assertEqual(entry["contradictions"], 0)
        self.assertGreater(entry["score"], 0.0)

    def test_disease_specifically_predicting_the_excluded_subtype_is_still_flagged(self):
        payload = copy.deepcopy(DEMO)
        payload["patient"] = {"observed": ["HP:0001249", "HP:0000252"], "excluded": ["HP:0000707"]}
        # This disease specifically predicts seizures, a descendant of the
        # broader excluded term -- a genuine contradiction.
        payload["diseases"] = payload["diseases"] + [
            {"id": "MONDO:008", "label": "Seizure-specific condition", "phenotypes": ["HP:0001250"]}
        ]
        result = analyze(payload)
        entry = next(item for item in result["ranking"] if item["id"] == "MONDO:008")
        self.assertEqual(entry["contradictions"], 1)
        self.assertEqual(entry["score"], 0.0)

    def test_demo_contradiction_case_is_unaffected(self):
        result = analyze(DEMO)
        heart = next(item for item in result["ranking"] if item["id"] == "MONDO:002")
        self.assertEqual(heart["contradictions"], 1)
        self.assertEqual(result["top_disease"]["id"], "MONDO:001")


if __name__ == "__main__":
    unittest.main()
