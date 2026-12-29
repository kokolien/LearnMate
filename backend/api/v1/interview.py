import json
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from langchain_core.messages import AIMessage, HumanMessage
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import text

from backend.agents.interview.graph import build_interview_graph
from backend.core.logger import get_logger
from backend.core.memory import build_thread_id
from backend.dependencies import AsyncSessionLocal, get_current_user

router = APIRouter()
graph = build_interview_graph()
logger = get_logger(__name__)


class StartSession(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    target_position: str = Field(min_length=1, max_length=128)
    resume_review_id: UUID | None = None


class Chat(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    message: str = Field(min_length=1, max_length=4000)


def owner(user):
    return {"student": user["user_id"], "tenant": user["tenant_id"]}


@router.post("/sessions")
async def start(req: StartSession, user: dict = Depends(get_current_user)):
    sid = str(uuid4())
    opening = f"欢迎参加{req.target_position}岗位面试。请先介绍自己，并说说与岗位最相关的一段经历。"
    history = {"messages": [{"role": "assistant", "content": opening}],
               "current_stage": "warmup", "total_turns": 0}
    async with AsyncSessionLocal.begin() as db:
        if req.resume_review_id and not await db.scalar(text("""
            SELECT id FROM resume_reviews WHERE id = :rid AND student_id = :student
            AND tenant_id = :tenant AND status = 'done'
        """), {**owner(user), "rid": req.resume_review_id}):
            raise HTTPException(404, "未找到可用的简历报告")
        await db.execute(text("""
            INSERT INTO interview_sessions
                (session_id, thread_id, student_id, tenant_id, target_position, resume_review_id, summary)
            VALUES (:sid, :thread, :student, :tenant, :position, :rid, :history)
        """), {**owner(user), "sid": sid, "thread": build_thread_id(user["user_id"], sid),
               "position": req.target_position, "rid": req.resume_review_id,
               "history": json.dumps(history, ensure_ascii=False)})
    return {"session_id": sid, "message": opening, "status": "in_progress",
            "target_position": req.target_position}


@router.get("/sessions")
async def sessions(user: dict = Depends(get_current_user)):
    async with AsyncSessionLocal() as db:
        rows = (await db.execute(text("""
            SELECT session_id, target_position, status, overall_score, created_at, finished_at
            FROM interview_sessions WHERE student_id = :student AND tenant_id = :tenant
            ORDER BY created_at DESC
        """), owner(user))).mappings().all()
    return {"items": [dict(row) for row in rows], "total": len(rows)}


async def load_session(sid, user):
    async with AsyncSessionLocal() as db:
        row = (await db.execute(text("""
            SELECT i.*, r.summary AS resume_summary
            FROM interview_sessions i LEFT JOIN resume_reviews r ON r.id = i.resume_review_id
                AND r.student_id = i.student_id AND r.tenant_id = i.tenant_id
            WHERE i.session_id = :sid AND i.student_id = :student AND i.tenant_id = :tenant
        """), {**owner(user), "sid": sid})).mappings().first()
    if not row:
        raise HTTPException(404, "面试会话不存在")
    return row


@router.get("/sessions/{session_id}")
async def history(session_id: str, user: dict = Depends(get_current_user)):
    row = await load_session(session_id, user)
    return {**json.loads(row["summary"]), "status": row["status"]}


@router.get("/sessions/{session_id}/report")
async def report(session_id: str, user: dict = Depends(get_current_user)):
    row = await load_session(session_id, user)
    if row["status"] != "finished":
        raise HTTPException(409, "面试尚未结束")
    return row["report"]


async def run_turn(row, message):
    if row["status"] == "finished":
        raise HTTPException(409, "面试已结束")
    history = json.loads(row["summary"])
    messages = history["messages"]
    messages.append({"role": "user", "content": message})
    async with AsyncSessionLocal() as db:
        questions = (await db.scalars(text("""
            SELECT content FROM interview_questions WHERE tenant_id = :tenant AND is_active
            AND target_position IN (:position, 'general')
            ORDER BY (target_position = :position) DESC, id LIMIT 8
        """), {"tenant": row["tenant_id"], "position": row["target_position"]})).all()
    state = await graph.ainvoke({
        "messages": [HumanMessage(content=m["content"]) if m["role"] == "user"
                     else AIMessage(content=m["content"]) for m in messages],
        "target_position": row["target_position"], "questions": list(questions),
        "resume_result": row["resume_summary"], "total_turns": history["total_turns"],
    })
    reply = state["messages"][-1].content
    messages.append({"role": "assistant", "content": reply})
    history.update(current_stage=state["current_stage"], total_turns=state["total_turns"])
    result = {"session_id": row["session_id"], "reply": reply, "current_stage": state["current_stage"],
              "total_turns": state["total_turns"], "is_finished": state["current_stage"] == "finished"}
    assessment = None
    if result["is_finished"]:
        assessment = {**state["structured_output"], "session_id": row["session_id"],
                      "target_position": row["target_position"]}
        result["report_summary"] = {k: assessment[k] for k in ("overall_score", "strengths", "improvements")}

    # 模型请求期间不占用行锁，写回时拒绝覆盖并发请求已保存的轮次。
    async with AsyncSessionLocal.begin() as db:
        saved = await db.scalar(text("""
            UPDATE interview_sessions SET summary = :history, updated_at = NOW(),
                status = :status, report = CAST(:report AS jsonb), overall_score = :score,
                finished_at = CASE WHEN :finished THEN NOW() ELSE NULL END
            WHERE id = :id AND summary = :previous AND status = 'in_progress'
            RETURNING id
        """), {"history": json.dumps(history, ensure_ascii=False), "previous": row["summary"],
               "status": "finished" if assessment else "in_progress", "finished": bool(assessment),
               "report": json.dumps(assessment, ensure_ascii=False) if assessment else None,
               "score": assessment["overall_score"] if assessment else None, "id": row["id"]})
        if not saved:
            raise HTTPException(409, "面试记录已更新，请刷新页面")
    return result


@router.post("/sessions/{session_id}/chat")
async def chat(session_id: str, req: Chat, user: dict = Depends(get_current_user)):
    return await run_turn(await load_session(session_id, user), req.message)


@router.post("/sessions/{session_id}/chat/stream")
async def stream(session_id: str, req: Chat, user: dict = Depends(get_current_user)):
    row = await load_session(session_id, user)

    async def events():
        try:
            payload = {"type": "done", **await run_turn(row, req.message)}
        except HTTPException as exc:
            payload = {"type": "error", "message": exc.detail}
        except Exception:
            logger.error("interview.turn_failed", session_id=session_id)
            payload = {"type": "error", "message": "面试生成失败，请重试"}
        yield "data: " + json.dumps(payload, ensure_ascii=False) + "\n\n"

    return StreamingResponse(events(), media_type="text/event-stream")
