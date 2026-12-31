import os
import tempfile
import unittest
from datetime import date

_DB_FILE = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_DB_FILE.close()
os.environ["DATABASE_URL"] = "sqlite:///" + _DB_FILE.name

import database as db


class DatabaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        db.init_db()
        cls.user_a = db.create_user("a@example.com", "hash-a")
        cls.user_b = db.create_user("b@example.com", "hash-b")

    def test_profile_is_scoped_to_user(self):
        db.save_profile(self.user_a, {"name": "A", "skin_type": "Oily", "skin_concerns": ["Oiliness"]})
        self.assertEqual(db.load_profile(self.user_a)["name"], "A")
        self.assertEqual(db.load_profile(self.user_b)["name"], "")

    def test_routine_is_scoped_to_user(self):
        today = date.today()
        db.set_routine_task(self.user_a, today, "Morning cleanse", True)
        self.assertTrue(db.get_routine(self.user_a, today)["Morning cleanse"])
        self.assertNotIn("Morning cleanse", db.get_routine(self.user_b, today))

    def test_blueprint_is_persisted_and_scoped(self):
        profile = {"skin_type":"Dry", "skin_concerns":["Dryness"], "hair_type":"Wavy"}
        plan = {"title":"A plan", "sections":[{"title":"Skin"}]}
        db.save_grooming_blueprint(self.user_a, profile, plan)
        saved = db.get_grooming_blueprint(self.user_a)
        self.assertEqual(saved["profile_snapshot"], profile)
        self.assertEqual(saved["blueprint"], plan)
        self.assertIsNone(db.get_grooming_blueprint(self.user_b))

    def test_saved_product_and_chat_are_scoped(self):
        db.save_product(self.user_a, {"id": "p-1", "name": "Cleanser", "platform": "Nykaa", "price": 299})
        self.assertEqual(len(db.get_saved_products(self.user_a)), 1)
        self.assertEqual(len(db.get_saved_products(self.user_b)), 0)
        db.add_chat_message(self.user_a, "user", "Hello")
        self.assertEqual(db.get_chat_history(self.user_a)[0]["content"], "Hello")
        self.assertEqual(db.get_chat_history(self.user_b), [])


if __name__ == "__main__":
    unittest.main()
