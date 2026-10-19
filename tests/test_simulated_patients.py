import unittest

from phenorank.simulate import run


class SimulatedPatientTest(unittest.TestCase):
    def test_clean_patients_are_ranked_perfectly(self):
        result = run(dropout=0.0, imprecise=0.0, noise=0)
        self.assertEqual(result["top1_accuracy"], 1.0)

    def test_realistic_noise_still_beats_chance_but_not_by_much(self):
        result = run()
        self.assertGreater(result["top1_accuracy"], result["chance_accuracy"])
        self.assertLess(result["top1_accuracy"], 0.8)

    def test_harsh_noise_degrades_to_chance(self):
        # Documented, not patched: with this toy ontology, heavy dropout plus
        # imprecise recording plus unrelated findings leaves nothing to rank on.
        result = run(dropout=0.4, imprecise=0.5, noise=2, seed=7)
        self.assertLess(result["top1_accuracy"], result["chance_accuracy"] + 0.1)

    def test_the_margin_is_not_a_confidence_signal(self):
        # Random phenotype sets produce margins as large as real patients do,
        # so top2_margin must not be read as "how sure the ranker is".
        result = run()
        self.assertGreater(
            result["mean_margin_random_phenotypes"],
            result["mean_margin_real_patients"] * 0.8,
        )


if __name__ == "__main__":
    unittest.main()
