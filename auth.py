"""Password hashing and basic account validation."""
import base64
import hashlib
import hmac
import re
import secrets

ITERATIONS = 390_000
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

def validate_credentials(email, password):
    email = email.strip().lower()
    if not EMAIL_RE.match(email):
        return "Enter a valid email address."
    if len(password) < 10:
        return "Use a password with at least 10 characters."
    if len(password) > 256:
        return "Password is too long."
    return None

def hash_password(password):
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, ITERATIONS)
    salt_text = base64.urlsafe_b64encode(salt).decode("ascii")
    digest_text = base64.urlsafe_b64encode(digest).decode("ascii")
    return "pbkdf2_sha256$" + str(ITERATIONS) + "$" + salt_text + "$" + digest_text

def verify_password(password, stored_hash):
    try:
        algorithm, rounds, salt_text, digest_text = stored_hash.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False
        salt = base64.urlsafe_b64decode(salt_text.encode("ascii"))
        expected = base64.urlsafe_b64decode(digest_text.encode("ascii"))
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, int(rounds))
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False
