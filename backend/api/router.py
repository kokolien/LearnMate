# backend/api/router.py
# API 路由总入口

from fastapi import APIRouter
from backend.api.v1 import auth, exam, interview, knowledge, qa, resume, unified_chat

api_router = APIRouter()                              # 总路由

# 把每个子 router 带前缀 + 标签聚合进来
api_router.include_router(auth.router,          prefix="/auth",      tags=["认证"])
api_router.include_router(resume.router,        prefix="/resume",    tags=["简历审查"])  # 第 4 章
api_router.include_router(qa.router,            prefix="/qa",        tags=["QA问答系统"])  # 第 5 章
api_router.include_router(unified_chat.router,  prefix="/chat",      tags=["AI助手"])   # 本章统一入口
api_router.include_router(exam.router, prefix="/exam", tags=["练习批改"])
api_router.include_router(interview.router, prefix="/interview", tags=["模拟面试"])
api_router.include_router(knowledge.router, prefix="/knowledge", tags=["知识缺口"])
