"""AI insights routes (trigger-based only)."""

from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from src.api.routes_auth import require_role
from src.services.ai_insights import generate_ai_insights

router = APIRouter()


class AIInsightsRequest(BaseModel):
    module_name: str
    module_title: str
    user_prompt: Optional[str] = ""
    context: Dict[str, Any] = {}


@router.post("/insights")
async def get_ai_insights(
    req: AIInsightsRequest,
    _: dict = Depends(require_role("super_admin", "admin", "it_admin", "doctor", "nurse")),
):
    return await generate_ai_insights(
        module_name=req.module_name,
        module_title=req.module_title,
        user_prompt=req.user_prompt or "",
        context=req.context or {},
    )
