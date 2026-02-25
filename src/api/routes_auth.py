"""Authentication routes: login, profile, password change."""

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, status, Depends
from pydantic import BaseModel

from src.services.auth import (
    hash_password, verify_password, create_access_token,
    decode_token, oauth2_scheme, ROLES,
)
from src.services.database import in_memory_store

router = APIRouter()


class LoginRequest(BaseModel):
    email: str
    password: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: dict


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str


def get_current_user(token: str = Depends(oauth2_scheme)):
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    payload = decode_token(token)
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid token")
    users = in_memory_store.find("users", {"id": user_id})
    if not users:
        raise HTTPException(status_code=401, detail="User not found")
    user = users[0]
    if not user.get("is_active", True):
        raise HTTPException(status_code=403, detail="Account disabled")
    return user


def require_role(*roles):
    def dependency(current_user: dict = Depends(get_current_user)):
        if current_user["role"] not in roles:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        return current_user
    return dependency


def _seed_super_admin():
    """Create default super admin if no users exist."""
    if in_memory_store.count("users") == 0:
        now = datetime.now(timezone.utc).isoformat()
        in_memory_store.insert("users", {
            "id": "usr_superadmin",
            "email": "admin@hospital.ai",
            "password_hash": hash_password("admin123"),
            "full_name": "Super Administrator",
            "role": "super_admin",
            "is_active": True,
            "created_at": now,
            "updated_at": now,
        })


_seed_super_admin()


@router.post("/login", response_model=LoginResponse)
async def login(req: LoginRequest):
    users = in_memory_store.find("users", {"email": req.email})
    if not users or not verify_password(req.password, users[0]["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    user = users[0]
    if not user.get("is_active", True):
        raise HTTPException(status_code=403, detail="Account disabled")
    token = create_access_token({"sub": user["id"], "role": user["role"]})
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {k: v for k, v in user.items() if k != "password_hash"},
    }


@router.get("/me")
async def get_profile(current_user: dict = Depends(get_current_user)):
    return {k: v for k, v in current_user.items() if k != "password_hash"}


@router.post("/change-password")
async def change_password(req: ChangePasswordRequest, current_user: dict = Depends(get_current_user)):
    if not verify_password(req.current_password, current_user["password_hash"]):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    in_memory_store.update("users", {"id": current_user["id"]}, {
        "password_hash": hash_password(req.new_password),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    })
    return {"message": "Password changed successfully"}
