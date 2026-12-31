import unittest

import auth


class AuthTests(unittest.TestCase):
    def test_password_hash_round_trip(self):
        password = "A-strong-test-password-123"
        stored = auth.hash_password(password)
        self.assertNotEqual(stored, password)
        self.assertTrue(auth.verify_password(password, stored))
        self.assertFalse(auth.verify_password("incorrect-password", stored))

    def test_email_and_password_validation(self):
        self.assertIsNone(auth.validate_credentials("person@example.com", "A-strong-password"))
        self.assertIsNotNone(auth.validate_credentials("not-an-email", "A-strong-password"))
        self.assertIsNotNone(auth.validate_credentials("person@example.com", "short"))


if __name__ == "__main__":
    unittest.main()
