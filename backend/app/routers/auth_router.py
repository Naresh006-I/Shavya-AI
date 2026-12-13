from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from ..auth import authenticate_user, create_session_token, get_current_user
from ..database import db_session, hash_password

router = APIRouter(prefix="/api/auth", tags=["auth"])


class LoginRequest(BaseModel):
    username: str
    password: str


class RegisterRequest(BaseModel):
    username: str
    password: str
    full_name: str
    role: str = "farmer"
    phone: str | None = "+919800000000"
    language: str = "en"
    village: str = "Niphad"
    district: str = "Nashik"
    lat: float = 20.0772
    lon: float = 74.1077


@router.post("/login")
def login(payload: LoginRequest):
    user = authenticate_user(payload.username, payload.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )
    token = create_session_token(user["id"])
    user.pop("password_hash", None)
    return {"token": token, "user": user}


@router.post("/register")
def register(payload: RegisterRequest):
    if payload.role not in ("farmer", "expert", "official"):
        raise HTTPException(status_code=400, detail="Role must be farmer, expert, or official")
    with db_session() as conn:
        existing = conn.execute("SELECT id FROM users WHERE username = ?", (payload.username,)).fetchone()
        if existing:
            raise HTTPException(status_code=409, detail="Username already exists")
        now = datetime.now(timezone.utc).isoformat()
        cur = conn.execute(
            """
            INSERT INTO users (username, password_hash, full_name, role, phone, language, village, district, lat, lon, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payload.username,
                hash_password(payload.password),
                payload.full_name,
                payload.role,
                payload.phone,
                payload.language,
                payload.village,
                payload.district,
                payload.lat,
                payload.lon,
                now,
            ),
        )
        user_id = cur.lastrowid
        user = dict(conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone())
    token = create_session_token(user_id)
    user.pop("password_hash", None)
    return {"token": token, "user": user}


@router.get("/me")
def me(user=Depends(get_current_user)):
    return {"user": user}
