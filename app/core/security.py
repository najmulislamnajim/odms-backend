import jwt, hashlib, secrets
from enum import StrEnum
from pwdlib import PasswordHash
from datetime import datetime, timedelta, timezone 

from dataclasses import dataclass

from app.core.config import settings 

# Initialize the hashing helper
password_hash = PasswordHash.recommended()

class TokenType(StrEnum):
    """Who a token belongs to. DA and Panel share one secret, so this claim keeps them apart."""
    DA = "da"
    PANEL = "panel"
    
@dataclass(frozen=True)
class AccessTokenClaims:
    """What a valid access token tells us: who it is, and which login session."""
    subject: str 
    session_id: int
    must_reset: bool 

def hash_password(password: str) -> str:
    """Hash a plain text password securely."""
    return password_hash.hash(password)

# Checked when the account doesn't exist, so an unknown username takes as long as a
# wrong password and response time doesn't reveal which accounts exist
DUMMY_PASSWORD_HASH = hash_password("timing-safe-dummy-password")

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plain password against its hashed version."""
    return password_hash.verify(plain_password, hashed_password)

def create_access_token(subject: str, token_type: TokenType, session_id: int, must_reset: bool) -> str:
    """Create a signed JWT. subject = da_code for DA, str(user.id) for panel."""
    now = datetime.now(timezone.utc)
    payload = {
        "sub": subject,
        "type": token_type.value,
        "sid": session_id,
        "rst": must_reset,
        "iat": now, 
        "exp": now + timedelta(minutes=settings.JWT_EXPIRE_MINUTES)
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)

def decode_access_token(token: str, expected_type: TokenType) -> AccessTokenClaims | None: 
    """Return the claims if the token is valid AND of the expected type, else None."""
    try: 
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY, 
            algorithms=[settings.JWT_ALGORITHM],
            # Reject tokens missing these, e.g. old tokens made before "type" existed
            options={"require": ["exp", "sub", "type", "sid", "rst"]},
        ) 
    except jwt.InvalidTokenError:
        return None
    
    if payload["type"] != expected_type:
        return None
    return AccessTokenClaims(subject=payload["sub"], session_id=payload["sid"], must_reset=payload["rst"])
    
def generate_refresh_token() -> str:
    """Generate a cryptographically secure random refresh token."""
    return secrets.token_urlsafe(48)


def hash_refresh_token(token: str) -> str:
    """Hash a refresh token using SHA-256 for secure storage and fast lookup."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
