import unittest

from blueprint import build_blueprint


class BlueprintTests(unittest.TestCase):
    def test_blueprint_covers_complete_grooming(self):
        plan = build_blueprint({
            "skin_type": "Dry", "skin_concerns": ["Dryness"],
            "hair_type": "Wavy", "hair_concern": "Frizz",
            "budget": "₹500–₹1,500"
        })
        titles = [section["title"] for section in plan["sections"]]
        self.assertEqual(titles, ["Skin", "Hair & scalp", "Beard & body care", "Personal style & finishing touches"])
        self.assertEqual(plan["budget"], "₹500–₹1,500")
        self.assertEqual(len(plan["shopping_priorities"]), 5)

    def test_sensitive_skin_guidance_is_cautious(self):
        plan = build_blueprint({"skin_type": "Sensitive", "skin_concerns": ["Sensitivity"]})
        skin = plan["sections"][0]
        self.assertIn("fragrance-free", skin["guidance"])
        self.assertTrue(any("patch-test" in item for item in skin["morning"]))

    def test_missing_profile_details_are_flagged(self):
        plan = build_blueprint({})
        self.assertIn("skin type", plan["profile_gaps"])
        self.assertIn("hair type", plan["profile_gaps"])
        self.assertTrue(any("PIN code" in item for item in plan["profile_gaps"]))


if __name__ == "__main__":
    unittest.main()
