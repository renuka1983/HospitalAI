"""Admin routes: user CRUD, doctor profiles, audit log."""

import uuid
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, HTTPException, Depends, Request
from pydantic import BaseModel

from src.api.routes_auth import get_current_user, require_role
from src.services.auth import hash_password, ROLES
from src.services.database import in_memory_store

router = APIRouter()


def _audit(user_id: str, action: str, entity_type: str, entity_id: str = None, details: dict = None, ip: str = None):
    in_memory_store.insert("audit_log", {
        "id": f"aud_{uuid.uuid4().hex[:12]}",
        "user_id": user_id,
        "action": action,
        "entity_type": entity_type,
        "entity_id": entity_id,
        "details": details,
        "ip_address": ip,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    })


# ── User Management ───────────────────────────────────────────────────

class CreateUserRequest(BaseModel):
    email: str
    password: str
    full_name: str
    role: str = "doctor"


class UpdateUserRequest(BaseModel):
    email: Optional[str] = None
    full_name: Optional[str] = None
    role: Optional[str] = None
    is_active: Optional[bool] = None


@router.get("/users")
async def list_users(admin: dict = Depends(require_role("super_admin", "admin"))):
    users = in_memory_store.find("users")
    return [
        {k: v for k, v in u.items() if k != "password_hash"}
        for u in users
    ]


@router.post("/users")
async def create_user(req: CreateUserRequest, request: Request, admin: dict = Depends(require_role("super_admin", "admin"))):
    if req.role not in ROLES:
        raise HTTPException(status_code=400, detail=f"Invalid role. Must be one of: {ROLES}")
    if req.role == "super_admin" and admin["role"] != "super_admin":
        raise HTTPException(status_code=403, detail="Only super_admin can create super_admin accounts")
    existing = in_memory_store.find("users", {"email": req.email})
    if existing:
        raise HTTPException(status_code=409, detail="Email already registered")
    user_id = f"usr_{uuid.uuid4().hex[:12]}"
    now = datetime.now(timezone.utc).isoformat()
    user = {
        "id": user_id,
        "email": req.email,
        "password_hash": hash_password(req.password),
        "full_name": req.full_name,
        "role": req.role,
        "is_active": True,
        "created_at": now,
        "updated_at": now,
    }
    in_memory_store.insert("users", user)
    _audit(admin["id"], "create_user", "user", user_id, {"email": req.email, "role": req.role}, request.client.host if request.client else None)
    return {k: v for k, v in user.items() if k != "password_hash"}


@router.put("/users/{user_id}")
async def update_user(user_id: str, req: UpdateUserRequest, request: Request, admin: dict = Depends(require_role("super_admin", "admin"))):
    users = in_memory_store.find("users", {"id": user_id})
    if not users:
        raise HTTPException(status_code=404, detail="User not found")
    updates = {k: v for k, v in req.model_dump().items() if v is not None}
    if "role" in updates and updates["role"] not in ROLES:
        raise HTTPException(status_code=400, detail=f"Invalid role. Must be one of: {ROLES}")
    if "role" in updates and updates["role"] == "super_admin" and admin["role"] != "super_admin":
        raise HTTPException(status_code=403, detail="Only super_admin can assign super_admin role")
    updates["updated_at"] = datetime.now(timezone.utc).isoformat()
    in_memory_store.update("users", {"id": user_id}, updates)
    _audit(admin["id"], "update_user", "user", user_id, updates, request.client.host if request.client else None)
    return {"message": "User updated", "user_id": user_id}


@router.delete("/users/{user_id}")
async def delete_user(user_id: str, request: Request, admin: dict = Depends(require_role("super_admin"))):
    if user_id == admin["id"]:
        raise HTTPException(status_code=400, detail="Cannot delete your own account")
    removed = in_memory_store.delete("users", {"id": user_id})
    if not removed:
        raise HTTPException(status_code=404, detail="User not found")
    in_memory_store.delete("doctor_profiles", {"user_id": user_id})
    _audit(admin["id"], "delete_user", "user", user_id, ip=request.client.host if request.client else None)
    return {"message": "User deleted"}


# ── Doctor Profiles ───────────────────────────────────────────────────

class DoctorProfileRequest(BaseModel):
    user_id: str
    specialty: str
    license_number: str
    npi: str = ""
    department: str = ""
    phone: str = ""


@router.get("/doctors")
async def list_doctors(admin: dict = Depends(require_role("super_admin", "admin"))):
    profiles = in_memory_store.find("doctor_profiles")
    for p in profiles:
        users = in_memory_store.find("users", {"id": p.get("user_id")})
        p["user_name"] = users[0]["full_name"] if users else "Unknown"
        p["user_email"] = users[0]["email"] if users else ""
    return profiles


@router.post("/doctors")
async def create_doctor_profile(req: DoctorProfileRequest, request: Request, admin: dict = Depends(require_role("super_admin", "admin"))):
    users = in_memory_store.find("users", {"id": req.user_id})
    if not users:
        raise HTTPException(status_code=404, detail="User not found")
    existing = in_memory_store.find("doctor_profiles", {"user_id": req.user_id})
    if existing:
        raise HTTPException(status_code=409, detail="Profile already exists for this user")
    profile_id = f"doc_{uuid.uuid4().hex[:12]}"
    now = datetime.now(timezone.utc).isoformat()
    profile = {"id": profile_id, **req.model_dump(), "created_at": now, "updated_at": now}
    in_memory_store.insert("doctor_profiles", profile)
    _audit(admin["id"], "create_doctor_profile", "doctor_profile", profile_id, ip=request.client.host if request.client else None)
    return profile


@router.put("/doctors/{profile_id}")
async def update_doctor_profile(profile_id: str, req: DoctorProfileRequest, request: Request, admin: dict = Depends(require_role("super_admin", "admin"))):
    profiles = in_memory_store.find("doctor_profiles", {"id": profile_id})
    if not profiles:
        raise HTTPException(status_code=404, detail="Profile not found")
    updates = req.model_dump()
    updates["updated_at"] = datetime.now(timezone.utc).isoformat()
    in_memory_store.update("doctor_profiles", {"id": profile_id}, updates)
    _audit(admin["id"], "update_doctor_profile", "doctor_profile", profile_id, ip=request.client.host if request.client else None)
    return {"message": "Profile updated"}


@router.delete("/doctors/{profile_id}")
async def delete_doctor_profile(profile_id: str, request: Request, admin: dict = Depends(require_role("super_admin"))):
    removed = in_memory_store.delete("doctor_profiles", {"id": profile_id})
    if not removed:
        raise HTTPException(status_code=404, detail="Profile not found")
    _audit(admin["id"], "delete_doctor_profile", "doctor_profile", profile_id, ip=request.client.host if request.client else None)
    return {"message": "Profile deleted"}


# ── Audit Log ─────────────────────────────────────────────────────────

@router.get("/audit-log")
async def get_audit_log(limit: int = 100, admin: dict = Depends(require_role("super_admin", "admin"))):
    logs = in_memory_store.find("audit_log")
    logs.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
    return logs[:limit]
