"""Password hashing, token hashing, and secure helpers."""

import hashlib
import hmac
import secrets
from typing import Optional

PBKDF2_ITERATIONS = 310_000


def hash_password(plain: str, salt: Optional[str] = None, iterations: int = PBKDF2_ITERATIONS) -> str:
    salt = salt or secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", plain.encode("utf-8"), salt.encode("utf-8"), iterations)
    return f"pbkdf2${iterations}${salt}${dk.hex()}"


def verify_password(plain: str, stored: str) -> bool:
    if not stored or not plain:
        return False
    # Support legacy salt:hex format (600k rounds) from v1
    if stored.startswith("pbkdf2$"):
        parts = stored.split("$")
        if len(parts) != 4:
            return False
        _, iters_str, salt, _ = parts
        try:
            iters = int(iters_str)
        except ValueError:
            return False
        candidate = hash_password(plain, salt=salt, iterations=iters)
        return hmac.compare_digest(stored, candidate)
    if ":" in stored:
        salt, hex_hash = stored.split(":", 1)
        dk = hashlib.pbkdf2_hmac("sha256", plain.encode("utf-8"), salt.encode("utf-8"), 600_000).hex()
        return hmac.compare_digest(hex_hash, dk)
    return False


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def generate_token(nbytes: int = 32) -> str:
    return secrets.token_urlsafe(nbytes)


def generate_join_code(length: int = 6) -> str:
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    return "".join(secrets.choice(alphabet) for _ in range(length))


def sanitize_csv_cell(value: object) -> str:
    """Prevent CSV formula injection in Excel exports."""
    s = "" if value is None else str(value)
    if s and s[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + s
    return s
