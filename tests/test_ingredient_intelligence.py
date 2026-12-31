import unittest

from ingredient_intelligence import analyze_ingredients


class IngredientIntelligenceTests(unittest.TestCase):
    def test_recognises_common_ingredients_and_functions(self):
        result = analyze_ingredients("Water, Glycerin, Niacinamide, Ceramide NP")
        names = {item["name"] for item in result["matched"]}
        self.assertEqual(names, {"water", "glycerin", "niacinamide", "ceramide np"})
        self.assertEqual(result["recognised_count"], 4)

    def test_sensitive_profile_gets_fragrance_caution(self):
        result = analyze_ingredients("Aqua, Parfum, Glycerin", {"skin_type": "Sensitive"})
        self.assertTrue(any("fragrance" in note.lower() for note in result["cautions"]))
        self.assertIn("water", {item["name"] for item in result["matched"]})

    def test_fatty_alcohol_is_not_flagged_as_drying_alcohol(self):
        result = analyze_ingredients("Cetearyl Alcohol, Cetyl Alcohol", {"skin_type": "Dry"})
        self.assertFalse(result["cautions"])
        self.assertEqual(result["recognised_count"], 2)

    def test_multiple_exfoliating_acids_are_flagged(self):
        result = analyze_ingredients("Salicylic Acid, Glycolic Acid")
        self.assertTrue(any("More than one exfoliating acid" in note for note in result["cautions"]))

    def test_unknown_ingredients_are_not_guessed(self):
        result = analyze_ingredients("Mystery Botanical Extract")
        self.assertEqual(result["matched"], [])
        self.assertEqual(result["unknown"], ["mystery botanical extract"])

    def test_recognises_ingredients_from_minimalist_moisturizer_example(self):
        ingredients = (
            "Water / Aqua, Cyclopentasiloxane, Panthenol, PPG-18/18 Dimethicone, "
            "Glycerin, Hydrogenated Polyisobutene, Betaine, Sodium Hyaluronate, "
            "Allantoin, Copper Gluconate, Dimethicone Crosspolymer, Xylitylglucoside, "
            "Anhydroxylitol, Xylitol, Magnesium Aspartate, Zinc Gluconate, Pentylene Glycol, "
            "Magnesium Sulfate Heptahydrate, Phenoxyethanol, "
            "Hydroxyethyl Acrylate/Sodium Acryloyldimethyl Taurate Copolymer, Carbomer"
        )
        result = analyze_ingredients(ingredients)
        names = {item["name"] for item in result["matched"]}
        self.assertGreaterEqual(len(names), 18)
        self.assertIn("water", names)
        self.assertIn("phenoxyethanol", names)
        self.assertIn("carbomer", names)
        self.assertIn("hydrogenated polyisobutene", result["unknown"])

    def test_aliases_resolve_to_canonical_names(self):
        result = analyze_ingredients("Aqua, Vitamin B5, Pro-vitamin B5")
        names = [item["name"] for item in result["matched"]]
        self.assertEqual(names, ["water", "panthenol"])


if __name__ == "__main__":
    unittest.main()
