"""Access tokens: what we sign must come back, and anything forged, expired or mixed up must not."""
from datetime import datetime, timedelta, timezone 

import jwt 

from app.core.config import settings 
from app.core.security import TokenType, create_access_token, decode_access_token 

def _encode(payload: dict, secret: str | None = None) -> str:
    return jwt.encode(
        payload, secret or settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM
    )
    
    
def _payload(**changes) -> dict:
    """A valid DA payload; pass keyword argument to break one part of it."""
    payload = {
        "sub": "D1234", "type": "da", "sid": 1, "rst": False,
        "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
    }
    payload.update(changes)
    return payload


def test_token_round_trip():
    token = create_access_token("D1234", TokenType.DA, 42, True)
    claims = decode_access_token(token, TokenType.DA)
    assert claims is not None 
    assert (claims.subject, claims.session_id, claims.must_reset) == ("D1234", 42, True)


def test_da_token_is_rejected_by_panel():
    token = create_access_token("17", TokenType.DA, 1, False)
    assert decode_access_token(token, TokenType.PANEL) is None 
    
    
def test_token_signed_with_another_secret_is_rejected():
    wrong_secret = "another-secret-key-at-least-32-bytes-long!"
    assert decode_access_token(_encode(_payload(), secret=wrong_secret), TokenType.DA) is None 
    
    
def test_expired_token_is_rejected():
    expired = _payload(exp=datetime.now(timezone.utc) - timedelta(minutes=1))
    assert decode_access_token(_encode(expired), TokenType.DA) is None 
    
    
def test_token_without_session_id_is_rejected():
    payload = _payload()
    del payload["sid"]
    assert decode_access_token(_encode(payload), TokenType.DA) is None 