"""Optional HTTP Basic authentication using PBKDF2, with no external auth service."""

import hashlib
import hmac
import os
import secrets

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials


basic_security = HTTPBasic(auto_error=False)


def auth_enabled() -> bool:
    return os.getenv("MICROSLEUTH_AUTH_ENABLED", "").lower() in {"1", "true", "yes"}


def hash_password(password: str, salt: bytes | None = None) -> str:
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 390_000)
    return f"pbkdf2_sha256${salt.hex()}${digest.hex()}"


def verify_password(password: str, encoded: str) -> bool:
    try:
        scheme, salt_hex, digest_hex = encoded.split("$", 2)
        if scheme != "pbkdf2_sha256":
            return False
        candidate = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt_hex), 390_000).hex()
        return hmac.compare_digest(candidate, digest_hex)
    except (ValueError, TypeError):
        return False


def require_auth(credentials: HTTPBasicCredentials | None = Depends(basic_security)):
    if not auth_enabled():
        return {"username": "anonymous", "role": "viewer"}
    if credentials is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Authentication required", headers={"WWW-Authenticate": "Basic"})

    expected_user = os.getenv("MICROSLEUTH_ADMIN_USER", "admin")
    password_hash = os.getenv("MICROSLEUTH_PASSWORD_HASH")
    password = os.getenv("MICROSLEUTH_ADMIN_PASSWORD")
    valid = verify_password(credentials.password, password_hash) if password_hash else hmac.compare_digest(password or "", credentials.password)
    if credentials.username != expected_user or not valid:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid credentials", headers={"WWW-Authenticate": "Basic"})
    return {"username": credentials.username, "role": "admin"}
