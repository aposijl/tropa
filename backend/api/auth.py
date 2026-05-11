import os
from datetime import datetime, timedelta, timezone

from dotenv import load_dotenv
from fastapi import APIRouter, Depends, HTTPException, status
from jose import jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from models.base import get_db
from models.user import User
from schemas import TokenResponse, UserLogin, UserRegister

load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

_SECRET_KEY = os.getenv("SECRET_KEY", "")
_ALGORITHM = "HS256"
_TOKEN_EXPIRY_HOURS = 24

_pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")

router = APIRouter()


def _make_token(user_id: str) -> str:
    payload = {
        "sub": user_id,
        "exp": datetime.now(timezone.utc) + timedelta(hours=_TOKEN_EXPIRY_HOURS),
    }
    return jwt.encode(payload, _SECRET_KEY, algorithm=_ALGORITHM)


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(body: UserRegister, db: Session = Depends(get_db)):
    if db.query(User).filter(User.email == body.email).first():
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="Email already registered.")

    user = User(
        email=body.email,
        password_hash=_pwd.hash(body.password),
        created_at=datetime.now(timezone.utc),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"message": "Registration successful.", "user_id": str(user.id)}


@router.post("/login", response_model=TokenResponse)
def login(body: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == body.email).first()
    if not user or not _pwd.verify(body.password, user.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")

    return TokenResponse(access_token=_make_token(str(user.id)))
