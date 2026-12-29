"""供教师和管理员处理 QA 写入的知识缺口。"""
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import text

from backend.dependencies import AsyncSessionLocal, require_teacher

router = APIRouter()


class Decision(BaseModel):
    status: Literal["resolved", "dismissed"]


@router.get("/pending")
async def list_questions(status: Literal["pending", "resolved", "dismissed"] = "pending",
                         page: int = Query(1, ge=1), size: int = Query(20, ge=1, le=100),
                         user: dict = Depends(require_teacher)):
    filters = {"tenant": user["tenant_id"], "status": status}
    async with AsyncSessionLocal() as db:
        total = await db.scalar(text("""
            SELECT count(*) FROM knowledge_pending_queue
            WHERE tenant_id = :tenant AND status = :status
        """), filters)
        rows = (await db.execute(text("""
            SELECT q.id, q.question, q.confidence, q.status, q.created_at, q.resolved_at,
                   u.username AS reviewer
            FROM knowledge_pending_queue q
            LEFT JOIN users u ON u.id = q.resolved_by AND u.tenant_id = q.tenant_id
            WHERE q.tenant_id = :tenant AND q.status = :status
            ORDER BY q.created_at DESC, q.id LIMIT :size OFFSET :offset
        """), {**filters, "size": size, "offset": (page - 1) * size})).mappings().all()
    return {"items": [dict(row) for row in rows], "total": total}


@router.patch("/pending/{item_id}")
async def decide(item_id: UUID, decision: Decision, user: dict = Depends(require_teacher)):
    async with AsyncSessionLocal.begin() as db:
        updated = await db.scalar(text("""
            UPDATE knowledge_pending_queue
            SET status = :status, resolved_by = :reviewer, resolved_at = NOW()
            WHERE id = :id AND tenant_id = :tenant AND status = 'pending'
            RETURNING id
        """), {"id": item_id, "tenant": user["tenant_id"], "reviewer": user["user_id"],
               "status": decision.status})
        if not updated:
            raise HTTPException(409, "记录已处理或不存在，请刷新列表")
    return {"id": updated, "status": decision.status}
