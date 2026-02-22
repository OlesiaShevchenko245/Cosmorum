import os
from passlib.context import CryptContext
from jose import JWTError, jwt
from datetime import datetime, timedelta
from fastapi import Depends, HTTPException, status, Body, APIRouter
from fastapi.security import OAuth2PasswordBearer
from api.db import db
from bson import ObjectId
from uuid import uuid4
from api.utils.reset_email import send_reset_email
from pymongo.collection import Collection
from pydantic import BaseModel, EmailStr
from typing import Any, Optional

router = APIRouter()

def env_required(name: str) -> str:
    v = os.getenv(name)
    if not v:
        raise ValueError(f"{name} is not set in environment variables")
    return v

SECRET_KEY: str = env_required("JWT_SECRET")

ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_HOURS = int(os.getenv("ACCESS_TOKEN_EXPIRE_HOURS", "2"))
RESET_TOKEN_EXPIRE_MINUTES = int(os.getenv("RESET_TOKEN_EXPIRE_MINUTES", "30"))

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/users/login")

pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")

reset_tokens: Collection = db.reset_tokens

print("JWT_SECRET loaded:", bool(SECRET_KEY), "len=", len(SECRET_KEY))
print("ALGORITHM:", ALGORITHM)

class EmailRequest(BaseModel):
    email: EmailStr


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(user_id: str, expires_delta: Optional[timedelta] = None) -> str:
    to_encode: dict[str, Any] = {"sub": user_id}
    expire = datetime.utcnow() + (expires_delta or timedelta(hours=ACCESS_TOKEN_EXPIRE_HOURS))
    to_encode["exp"] = expire  
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

async def get_current_user(token: str = Depends(oauth2_scheme)) -> dict:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
    )
    print("TOKEN RECEIVED:", token[:20], "...")
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str | None = payload.get("sub")
        print("DECODED SUB:", user_id)
        print("DB NAME:", db.name)
        print("USERS COUNT:", db.users.count_documents({}))
        if not user_id:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    try:
        user = db.users.find_one({"_id": ObjectId(user_id)})
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid user ID format")

    if user is None:
        raise credentials_exception

    user["id"] = str(user["_id"])
    user.pop("_id", None)
    user.pop("password", None)
    return user


@router.post("/request-password-reset")
async def request_password_reset(data: EmailRequest):
    user = db.users.find_one({"email": data.email})
    if not user:
        return {"message": "If that email exists, a link has been sent."}

    token = str(uuid4())
    expires_at = datetime.utcnow() + timedelta(minutes=RESET_TOKEN_EXPIRE_MINUTES)

    reset_tokens.insert_one(
        {
            "token": token,
            "user_id": user["_id"],
            "expires_at": expires_at,
            "created_at": datetime.utcnow(),
        }
    )

    send_reset_email(data.email, token)
    return {"message": "Reset link sent."}


@router.post("/reset-password")
async def reset_password(token: str = Body(...), password: str = Body(...)):
    record = reset_tokens.find_one({"token": token})
    if not record:
        raise HTTPException(status_code=400, detail="Invalid token")

    if record["expires_at"] < datetime.utcnow():
        raise HTTPException(status_code=400, detail="Token expired")

    hashed = hash_password(password)
    db.users.update_one({"_id": record["user_id"]}, {"$set": {"password": hashed}})
    reset_tokens.delete_one({"_id": record["_id"]})

    return {"message": "Password updated"}