import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional, Tuple
import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, VerificationError

from app.core.config import settings

# Initialize Argon2id password hasher with parameters from SPEC §6
# Memory cost 65536 KiB, time cost 3, parallelism 4
pwd_hasher = PasswordHasher(
    time_cost=3,
    memory_cost=65536,
    parallelism=4,
    hash_len=32,
    salt_len=16,
)


def hash_password(password: str) -> str:
    """Hash password using Argon2id."""
    return pwd_hasher.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify password against Argon2id hash."""
    try:
        return pwd_hasher.verify(hashed_password, plain_password)
    except (VerifyMismatchError, VerificationError, Exception):
        return False


def create_access_token(subject: str, role: str, expires_delta: Optional[timedelta] = None) -> str:
    """Generate short-lived access JWT."""
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=settings.JWT_ACCESS_MINUTES)
    to_encode: Dict[str, Any] = {
        "sub": str(subject),
        "role": role,
        "type": "access",
        "exp": expire,
        "iat": datetime.now(timezone.utc),
    }
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return encoded_jwt


def create_refresh_token(subject: str, role: str, expires_delta: Optional[timedelta] = None) -> Tuple[str, str]:
    """
    Generate rotating refresh token.
    Returns (token_string, token_hash)
    """
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(days=settings.JWT_REFRESH_DAYS)
    
    # Generate unique jti to support revocation and reuse detection
    jti = secrets.token_hex(16)
    to_encode: Dict[str, Any] = {
        "sub": str(subject),
        "role": role,
        "jti": jti,
        "type": "refresh",
        "exp": expire,
        "iat": datetime.now(timezone.utc),
    }
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    token_hash = hashlib.sha256(encoded_jwt.encode()).hexdigest()
    return encoded_jwt, token_hash


def decode_token(token: str) -> Optional[Dict[str, Any]]:
    """Decode and validate a JWT token."""
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        return payload
    except Exception:
        return None


decode_access_token = decode_token



def generate_activation_code() -> Tuple[str, str]:
    """
    Generate an 8-character secure alphanumeric activation code (e.g. 7X9K2M4P).
    Returns (plain_code, hashed_code).
    The plain code is given ONCE to admin; the hashed code is stored in the database.
    """
    # Exclude ambiguous characters (0, O, I, 1)
    alphabet = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"
    code = "".join(secrets.choice(alphabet) for _ in range(8))
    code_hash = hashlib.sha256(code.encode()).hexdigest()
    return code, code_hash


def verify_activation_code(plain_code: str, stored_hash: str) -> bool:
    """Verify candidate's activation code against stored SHA-256 hash."""
    computed = hashlib.sha256(plain_code.strip().upper().encode()).hexdigest()
    return hmac.compare_digest(computed, stored_hash)


def generate_csrf_token() -> str:
    """Generate a random 32-byte hex CSRF token."""
    return secrets.token_hex(32)
