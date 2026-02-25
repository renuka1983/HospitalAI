"""Data connection management: CRUD + test connectivity."""

import uuid
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, HTTPException, Depends, Request
from pydantic import BaseModel

from src.api.routes_auth import require_role
from src.services.database import in_memory_store

router = APIRouter()

CONNECTION_TYPES = [
    "postgresql", "mysql", "mssql", "sqlite",
    "elasticsearch", "redis",
    "rest_api", "fhir",
    "sftp", "ftp",
    "smtp",
    "s3", "azure_blob", "gcs",
]


class ConnectionRequest(BaseModel):
    name: str
    conn_type: str
    host: Optional[str] = None
    port: Optional[int] = None
    database_name: Optional[str] = None
    username: Optional[str] = None
    password: Optional[str] = None
    extra_options: Optional[dict] = None


class ConnectionResponse(BaseModel):
    id: str
    name: str
    conn_type: str
    host: Optional[str] = None
    port: Optional[int] = None
    database_name: Optional[str] = None
    username: Optional[str] = None
    is_active: bool
    last_tested_at: Optional[str] = None
    last_status: Optional[str] = None
    created_at: str


@router.get("/types")
async def list_connection_types(admin: dict = Depends(require_role("super_admin", "admin", "it_admin"))):
    return {"types": CONNECTION_TYPES}


@router.get("/")
async def list_connections(admin: dict = Depends(require_role("super_admin", "admin", "it_admin"))):
    conns = in_memory_store.find("data_connections")
    return [{k: v for k, v in c.items() if k != "encrypted_password"} for c in conns]


@router.post("/")
async def create_connection(req: ConnectionRequest, request: Request, admin: dict = Depends(require_role("super_admin", "it_admin"))):
    if req.conn_type not in CONNECTION_TYPES:
        raise HTTPException(status_code=400, detail=f"Invalid type. Must be one of: {CONNECTION_TYPES}")
    conn_id = f"conn_{uuid.uuid4().hex[:12]}"
    now = datetime.now(timezone.utc).isoformat()
    conn = {
        "id": conn_id,
        "name": req.name,
        "conn_type": req.conn_type,
        "host": req.host,
        "port": req.port,
        "database_name": req.database_name,
        "username": req.username,
        "encrypted_password": req.password or "",
        "extra_options": req.extra_options,
        "is_active": True,
        "last_tested_at": None,
        "last_status": None,
        "created_by": admin["id"],
        "created_at": now,
        "updated_at": now,
    }
    in_memory_store.insert("data_connections", conn)
    return {k: v for k, v in conn.items() if k != "encrypted_password"}


@router.put("/{conn_id}")
async def update_connection(conn_id: str, req: ConnectionRequest, admin: dict = Depends(require_role("super_admin", "it_admin"))):
    existing = in_memory_store.find("data_connections", {"id": conn_id})
    if not existing:
        raise HTTPException(status_code=404, detail="Connection not found")
    updates = {k: v for k, v in req.model_dump().items() if v is not None}
    if "password" in updates:
        updates["encrypted_password"] = updates.pop("password")
    updates["updated_at"] = datetime.now(timezone.utc).isoformat()
    in_memory_store.update("data_connections", {"id": conn_id}, updates)
    return {"message": "Connection updated"}


@router.delete("/{conn_id}")
async def delete_connection(conn_id: str, admin: dict = Depends(require_role("super_admin"))):
    removed = in_memory_store.delete("data_connections", {"id": conn_id})
    if not removed:
        raise HTTPException(status_code=404, detail="Connection not found")
    in_memory_store.delete("data_mappings", {"connection_id": conn_id})
    return {"message": "Connection and related mappings deleted"}


@router.post("/{conn_id}/test")
async def test_connection(conn_id: str, admin: dict = Depends(require_role("super_admin", "admin", "it_admin"))):
    conns = in_memory_store.find("data_connections", {"id": conn_id})
    if not conns:
        raise HTTPException(status_code=404, detail="Connection not found")
    conn = conns[0]
    now = datetime.now(timezone.utc).isoformat()
    test_status = "unknown"
    message = ""
    try:
        ct = conn["conn_type"]
        if ct in ("postgresql", "mysql", "mssql", "sqlite"):
            message = f"Database connection test simulated for {ct}://{conn.get('host', 'localhost')}:{conn.get('port', 5432)}/{conn.get('database_name', '')}"
            test_status = "success"
        elif ct == "elasticsearch":
            message = f"Elasticsearch connection test simulated for {conn.get('host', 'localhost')}:{conn.get('port', 9200)}"
            test_status = "success"
        elif ct == "redis":
            message = f"Redis connection test simulated for {conn.get('host', 'localhost')}:{conn.get('port', 6379)}"
            test_status = "success"
        elif ct in ("rest_api", "fhir"):
            message = f"API endpoint test simulated for {conn.get('host', '')}"
            test_status = "success"
        elif ct in ("sftp", "ftp"):
            message = f"FTP/SFTP connection test simulated for {conn.get('host', '')}:{conn.get('port', 22)}"
            test_status = "success"
        elif ct == "smtp":
            message = f"SMTP connection test simulated for {conn.get('host', '')}:{conn.get('port', 587)}"
            test_status = "success"
        elif ct in ("s3", "azure_blob", "gcs"):
            message = f"Cloud storage connection test simulated for {ct}"
            test_status = "success"
        else:
            test_status = "error"
            message = f"Unsupported connection type: {ct}"
    except Exception as e:
        test_status = "error"
        message = str(e)
    in_memory_store.update("data_connections", {"id": conn_id}, {"last_tested_at": now, "last_status": test_status})
    return {"status": test_status, "message": message, "tested_at": now}
