import secrets
from datetime import datetime, timezone
from fastapi import Depends, Header, HTTPException, status

from .database import db_session, hash_password


def create_session_token(user_id: int) -> str:
    token = secrets.token_urlsafe(32)
    with db_session() as conn:
        conn.execute(
            "INSERT INTO sessions (token, user_id, created_at) VALUES (?, ?, ?)",
            (token, user_id, datetime.now(timezone.utc).isoformat()),
        )
    return token


def authenticate_user(username: str, password: str):
    pw_hash = hash_password(password)
    with db_session() as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE username = ? AND password_hash = ?",
            (username, pw_hash),
        ).fetchone()
        return dict(row) if row else None


def _lookup_user_by_token(token: str):
    with db_session() as conn:
        row = conn.execute(
            """
            SELECT u.* FROM sessions s
            JOIN users u ON u.id = s.user_id
            WHERE s.token = ?
            """,
            (token,),
        ).fetchone()
    if not row:
        return None
    user = dict(row)
    user.pop("password_hash", None)
    return user


def get_current_user(authorization: str | None = Header(default=None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid Bearer token",
        )
    token = authorization.removeprefix("Bearer ").strip()
    user = _lookup_user_by_token(token)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session token expired or invalid",
        )
    return user


def get_optional_user(authorization: str | None = Header(default=None)):
    """Resolve logged-in user if token is valid, otherwise fall back gracefully to default public farmer profile."""
    if authorization and authorization.startswith("Bearer "):
        token = authorization.removeprefix("Bearer ").strip()
        user = _lookup_user_by_token(token)
        if user:
            return user

    with db_session() as conn:
        row = conn.execute("SELECT * FROM users WHERE role = 'farmer' ORDER BY id ASC LIMIT 1").fetchone()
        if row:
            user = dict(row)
            user.pop("password_hash", None)
            return user
    return {"id": 1, "username": "guest", "full_name": "Guest Farmer", "role": "farmer"}


def require_role(*roles: str):
    def _checker(user=Depends(get_current_user)):
        if user["role"] not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{user['role']}' does not have access; required: {', '.join(roles)}",
            )
        return user

    return _checker
