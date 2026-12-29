# backend/api/v1/exam.py

import asyncio
import os
import json
import tempfile
import uuid

from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, status
from pydantic import BaseModel
from langgraph.types import Command
from sqlalchemy import text

from backend.agents.exam.graph import build_exam_graph
from backend.dependencies import get_current_user, AsyncSessionLocal, require_teacher
from backend.core.memory import build_config, build_thread_id
from backend.core.logger import get_logger

router = APIRouter()
logger = get_logger(__name__)

# 模块级编译图（只执行一次，避免每次请求重新编译）
_graph = build_exam_graph()

# 持有 background task 引用，防止 asyncio GC 回收未完成的任务
_background_tasks: set[asyncio.Task] = set()

@router.post("/submit", status_code=202)
async def submit_exam(
    exam_id: uuid.UUID = Form(...),
    file:    UploadFile = File(...),
    current_user: dict = Depends(get_current_user),
):
    """
    学员提交作答 Word 试卷，触发 AI 三轨批改（异步后台）。
    立即返回 202 和 submission_id，批改在后台异步完成。
    """
    if not (file.filename or "").lower().endswith(".docx"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="仅支持 .docx 格式",
        )

    exam_id = str(exam_id)
    submission_id = str(uuid.uuid4())
    student_id    = current_user["user_id"]
    tmp_path      = os.path.join(tempfile.gettempdir(), f"{submission_id}.docx")

    # ── 验证试卷 ID 是否存在 ─────────────────────────────────────
    async with AsyncSessionLocal() as session:
        exam_row = (await session.execute(
            text("SELECT id FROM exams WHERE id = :exam_id AND tenant_id = :tenant_id AND is_active"),
            {"exam_id": exam_id, "tenant_id": current_user["tenant_id"]},
        )).fetchone()

    if not exam_row:
        raise HTTPException(404, "试卷不存在或已停用")

    content = await file.read(20 * 1024 * 1024 + 1)
    if len(content) > 20 * 1024 * 1024:
        raise HTTPException(413, "文件不能超过 20 MB")

    # 仅允许覆盖批改失败的提交，避免并发交卷覆盖教师已确认的结果。
    with open(tmp_path, "xb") as f:
        f.write(content)
    try:
        async with AsyncSessionLocal.begin() as session:
            inserted = await session.scalar(text("""
                INSERT INTO exam_submissions (id, tenant_id, exam_id, student_id, status)
                VALUES (:id, :tenant, :exam, :student, 'ai_processing')
                ON CONFLICT (exam_id, student_id) DO UPDATE
                SET id = EXCLUDED.id, status = 'ai_processing', submitted_at = NOW(), updated_at = NOW()
                WHERE exam_submissions.status = 'submitted'
                RETURNING id
            """), {"id": submission_id, "tenant": current_user["tenant_id"],
                   "exam": exam_id, "student": student_id})
            if not inserted:
                raise HTTPException(409, "该试卷已提交，请查看批改进度")
    except Exception:
        os.remove(tmp_path)
        raise

    config = build_config(current_user["user_id"], submission_id)

    initial_state = {
        "messages":           [],
        "student_id":         current_user["user_id"],
        "tenant_id":          current_user["tenant_id"],
        "session_id":         submission_id,
        "exam_id":            exam_id,
        "submission_id":      submission_id,
        "word_file_path":     tmp_path,
        "parsed_questions":   [],
        "objective_results":  [],
        "subjective_results": [],
        "code_results":       [],
        "pre_review_summary": {},
        "weak_points":        [],
        "weak_points_summary": "",
        "teacher_decision":   None,
        "final_results":      [],
        "structured_output":  None,
        "fallback_used":      False,
        "teacher_notified":   False,
        "published":          False,
    }

    # ── 后台任务的 done callback ──────────────────────────────
    def _on_task_done(t: asyncio.Task):
        _background_tasks.discard(t)   # 从 set 移除，允许 GC
        task_failed = not t.cancelled() and t.exception() is not None

        if task_failed:
            logger.error(
                "exam.background_task_failed",
                submission_id=submission_id,
                error=str(t.exception()),
                exc_info=t.exception(),
            )

        async def _cleanup():
            if task_failed:
                # 批改失败时，把状态回滚为 submitted，允许学员重新提交
                try:
                    async with AsyncSessionLocal() as db_sess:
                        async with db_sess.begin():
                            await db_sess.execute(
                                text("""
                                    UPDATE exam_submissions
                                    SET status = 'submitted', updated_at = NOW()
                                    WHERE id = :sid AND status = 'ai_processing'
                                """),
                                {"sid": submission_id},
                            )
                except Exception as db_err:
                    logger.warning(
                        "exam.status_reset_failed",
                        submission_id=submission_id,
                        error=str(db_err),
                    )
            # 无论成败都清理临时文件
            if os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass

        cleanup_task = asyncio.ensure_future(_cleanup())
        _background_tasks.add(cleanup_task)
        cleanup_task.add_done_callback(_background_tasks.discard)

    # ── 启动后台批改任务 ──────────────────────────────────────
    # graph.ainvoke 会在 teacher_review_node 处 interrupt，自动返回
    # 此时 task 完成，_on_task_done 被调用；图状态存在 MemorySaver 里等待恢复
    task = asyncio.create_task(_graph.ainvoke(initial_state, config=config))
    _background_tasks.add(task)
    task.add_done_callback(_on_task_done)

    logger.info(
        "exam.submitted",
        submission_id=submission_id,
        student_id=current_user["user_id"],
        exam_id=exam_id,
    )

    return {
        "submission_id": submission_id,
        "status":        "ai_processing",
        "message":       "试卷已提交，AI 正在批改中，完成后等待教师确认。",
    }


@router.get("/my-submissions")
async def list_my_submissions(
    current_user: dict = Depends(get_current_user),
):
    """学员查询自己所有的试卷提交记录"""
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            text("""
                SELECT es.id AS submission_id, e.title AS exam_title,
                       es.exam_id, es.status, es.submitted_at
                FROM exam_submissions es
                LEFT JOIN exams e ON e.id = es.exam_id
                WHERE es.student_id = :student_id AND es.tenant_id = :tenant_id
                ORDER BY es.submitted_at DESC
                LIMIT 20
            """),
            {"student_id": current_user["user_id"], "tenant_id": current_user["tenant_id"]},
        )
        rows = result.mappings().all()

    return {
        "items": [
            {
                "submission_id": str(r["submission_id"]),
                "exam_id":       str(r["exam_id"]),
                "exam_title":    r["exam_title"] or "",
                "status":        r["status"],
                "submitted_at":  r["submitted_at"].isoformat() if r["submitted_at"] else None,
            }
            for r in rows
        ]
    }


@router.get("/my-submissions/{submission_id}")
async def get_my_submission(
    submission_id: str,
    current_user:  dict = Depends(get_current_user),
):
    """
    学员查询批改状态与结果。
    - 未发布（ai_processing / pending_review）：只返回状态，等待
    - 已发布（published）：返回完整批改结果（逐题 + 薄弱点）
    """
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            text("""
                SELECT id, status, weak_points, weak_points_summary
                FROM exam_submissions
                WHERE id = :sid AND student_id = :student_id AND tenant_id = :tenant_id
            """),
            {"sid": submission_id, "student_id": current_user["user_id"], "tenant_id": current_user["tenant_id"]},
        )
        row = result.mappings().fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="提交记录不存在")

    # 未发布：只返回状态，让学员继续轮询
    if row["status"] != "published":
        return {"submission_id": submission_id, "status": row["status"]}

    # 已发布：从 exam_reviews 读取完整结果
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            text("""
                SELECT er.question_id, er.question_type, er.knowledge_tag,
                       er.student_answer, er.ai_score, er.ai_feedback,
                       er.teacher_score, er.teacher_comment, er.final_score,
                       er.needs_review, er.ai_raw_result,
                       q.question_no, q.content, q.correct_answer, q.score AS full_score
                FROM exam_reviews er
                JOIN questions q ON q.id = er.question_id
                WHERE er.submission_id = :sid
                ORDER BY q.question_no
            """),
            {"sid": submission_id},
        )
        reviews = result.mappings().all()
    by_question      = []
    total_score      = 0
    full_score_total = 0

    for r in reviews:

        raw = r["ai_raw_result"] or {}
        if isinstance(raw, str):
            try:
                raw = json.loads(raw)
            except Exception:
                raw = {}
        final = r["final_score"] if r["final_score"] is not None else r["ai_score"]
        by_question.append({
            "question_id":       str(r["question_id"]),
            "question_no":       r["question_no"],
            "question_type":     r["question_type"],
            "full_score":        r["full_score"],
            "score":             r["ai_score"],
            "final_score":       final,
            "student_answer":    r["student_answer"] or "",
            "correct_answer":    r["correct_answer"] or "",
            "ai_feedback":       r["ai_feedback"] or "",
            "teacher_comment":   r["teacher_comment"] or "",
            "needs_review":      r["needs_review"],
            "point_results":     raw.get("point_results", []),
            "quality_feedback":  raw.get("quality_feedback", []),
        })
        total_score      += final or 0
        full_score_total += r["full_score"] or 0

    weak_points         = row["weak_points"] if isinstance(row["weak_points"], list) else []
    weak_points_summary = row["weak_points_summary"] or ""

    return {
        "submission_id": submission_id,
        "status":        "published",
        "pre_review_summary": {
            "total_score": total_score,
            "full_score":  full_score_total,
            "score_rate":  round(total_score / full_score_total, 4) if full_score_total else 0,
            "by_question": by_question,
        },
        "weak_points":         weak_points,
        "weak_points_summary": weak_points_summary,
    }

@router.get("/pending-reviews")
async def get_pending_reviews(
    current_user: dict = Depends(require_teacher),
):
    """教师获取所有待确认的提交（status=pending_review）"""
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            text("""
                SELECT
                    es.id           AS submission_id,
                    es.student_id,
                    u.username      AS student_name,
                    e.title         AS exam_title,
                    es.submitted_at
                FROM exam_submissions es
                JOIN users u ON u.id = es.student_id
                JOIN exams e ON e.id = es.exam_id
                WHERE es.tenant_id = :tenant_id
                  AND es.status    = 'pending_review'
                ORDER BY es.submitted_at DESC
            """),
            {"tenant_id": current_user["tenant_id"]},
        )
        rows = result.mappings().all()

    items = []
    for row in rows:
        submission_id = str(row["submission_id"])
        pre_review    = {"total_score": 0, "full_score": 0, "needs_review_count": 0}
        weak_points   = []

        # 从 MemorySaver 读取 AI 预批改结果（图暂停时保存的 State）
        try:
            thread_id = build_thread_id(str(row["student_id"]), submission_id)
            config    = {"configurable": {"thread_id": thread_id}}
            snapshot  = await _graph.aget_state(config)
            if snapshot and snapshot.values:
                sv         = snapshot.values
                summary    = sv.get("pre_review_summary", {})
                pre_review = {
                    "total_score":        summary.get("total_score", 0),
                    "full_score":         summary.get("full_score", 0),
                    "needs_review_count": summary.get("needs_review_count", 0),
                }
                weak_points = sv.get("weak_points", [])
        except Exception as _e:
            logger.warning("exam.pending_review_state_read_failed",
                           submission_id=submission_id, error=str(_e))

        items.append({
            "submission_id": submission_id,
            "student_name":  row["student_name"],
            "exam_title":    row["exam_title"],
            "submitted_at":  row["submitted_at"].isoformat() if row["submitted_at"] else None,
            "pre_review":    pre_review,
            "weak_points":   weak_points[:3],  # 列表只显示前3条
        })

    return {"items": items, "total": len(items)}


@router.get("/submissions/{submission_id}/review")
async def get_submission_review(
    submission_id: str,
    current_user:  dict = Depends(require_teacher),
):
    """教师获取 AI 预批改详情（从 MemorySaver 读取图暂停时的 State）"""
    config = {"configurable": {"thread_id": await _get_thread_id(submission_id, current_user["tenant_id"])}}

    try:
        state_snapshot = await _graph.aget_state(config)
    except Exception as exc:
        raise HTTPException(404, "找不到批改状态") from exc

    if not state_snapshot or not state_snapshot.values:
        raise HTTPException(status_code=404, detail="批改尚未完成或记录不存在")

    sv = state_snapshot.values
    return {
        "submission_id":       submission_id,
        "student_id":          sv.get("student_id", ""),
        "pre_review_summary":  sv.get("pre_review_summary", {}),
        "weak_points":         sv.get("weak_points", []),
        "weak_points_summary": sv.get("weak_points_summary", ""),
    }


# ── 辅助函数：从 DB 获取 thread_id ───────────────────────────

async def _get_thread_id(submission_id: str, tenant_id: str) -> str:
    async with AsyncSessionLocal() as session:
        student = await session.scalar(text("""
            SELECT student_id FROM exam_submissions
            WHERE id = :sid AND tenant_id = :tenant AND status = 'pending_review'
        """), {"sid": submission_id, "tenant": tenant_id})
    if not student:
        raise HTTPException(404, "没有该待复核记录")
    return build_thread_id(str(student), submission_id)


class ConfirmRequest(BaseModel):
    action:        str
    modifications: list[dict] = []


@router.post("/submissions/{submission_id}/confirm")
async def confirm_review(
    submission_id: str,
    req:           ConfirmRequest,
    current_user:  dict = Depends(require_teacher),
):
    """
    教师确认批改结果，恢复 interrupt，触发 apply_teacher_decision → publish_results。
    """
    if req.action not in ("approve", "modify"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="action 只能为 approve 或 modify",
        )

    thread_id = await _get_thread_id(submission_id, current_user["tenant_id"])
    config    = {"configurable": {"thread_id": thread_id}}

    snapshot = await _graph.aget_state(config)
    if not snapshot.next or not snapshot.values.get("pre_review_summary"):
        raise HTTPException(409, "复核检查点不可用，请检查批改服务")
    limits = {q["question_id"]: q["full_score"] for q in snapshot.values["pre_review_summary"]["by_question"]}
    for change in req.modifications:
        qid = change.get("question_id")
        score = change.get("new_score", 0)
        if (not isinstance(qid, str) or qid not in limits or type(score) is not int
                or not 0 <= score <= limits[qid] or not isinstance(change.get("comment", ""), str)):
            raise HTTPException(422, "请检查题号、得分范围和评语")

    decision = {
        "action":        req.action,
        "modifications": req.modifications,
        "teacher_id":    current_user["user_id"],
    }

    try:
        # Command(resume=decision) 让图从 teacher_review_node 的 interrupt() 处继续
        result = await _graph.ainvoke(Command(resume=decision), config=config)
    except Exception as e:
        logger.error("exam.confirm_failed", submission_id=submission_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="发布失败，请检查批改状态",
        )

    if not result or not result.get("published"):
        raise HTTPException(409, "批改未发布")
    structured = result.get("structured_output", {}) or {}

    logger.info(
        "exam.published",
        submission_id=submission_id,
        teacher_id=current_user["user_id"],
        final_score=structured.get("final_score", 0),
    )

    return {
        "submission_id":       submission_id,
        "status":              "published",
        "final_score":         structured.get("final_score", 0),
        "full_score":          structured.get("full_score", 0),
        "score_rate":          structured.get("score_rate", 0),
        "weak_points":         structured.get("weak_points", []),
        "weak_points_summary": structured.get("weak_points_summary", ""),
    }
