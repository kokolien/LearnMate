# LearnMate · AI 助教智能体系统

面向 IT 技术学习场景的多 Agent 学习助手：把「技术答疑、练习批改、简历诊断、模拟面试」四类学习任务，拆成由 LangGraph 编排的多个专业 Agent，由一个统一入口按用户意图自动路由。

仓库包含**智能问答、练习批改、简历诊断、模拟面试**四个 Agent。教师和管理员可复核练习、跟进问答中发现的知识缺口。

---

## 目录

- [功能状态](#功能状态)
- [技术栈](#技术栈)
- [系统架构](#系统架构)
- [请求时序](#请求时序)
- [核心实现流程](#核心实现流程)
  - [1. 统一入口的跨 Agent 路由](#1-统一入口的跨-agent-路由)
  - [2. QA Agent：三层意图识别 + 四种检索策略](#2-qa-agent三层意图识别--四种检索策略)
  - [3. 简历诊断 Agent：8 节点线性流水线](#3-简历诊断-agent8-节点线性流水线)
  - [4. 知识库构建：离线 ETL](#4-知识库构建离线-etl)
  - [5. 练习批改与教师复核](#5-练习批改与教师复核)
  - [6. 模拟面试](#6-模拟面试)
  - [7. 知识缺口处理](#7-知识缺口处理)
- [混合检索与精排细节](#混合检索与精排细节)
- [数据模型](#数据模型)
- [目录结构](#目录结构)
- [快速开始](#快速开始)
- [接口清单](#接口清单)
- [关键设计决策](#关键设计决策)
- [已知限制](#已知限制)
- [踩坑记录](#踩坑记录)

---

## 功能状态

| 模块 | 后端实现 | 前端页面 | 数据表 | 状态 |
|---|---|---|---|---|
| 统一 AI 助手（入口路由 + SSE） | `api/v1/unified_chat.py` | `UnifiedChatView` | — | ✅ 可用 |
| 智能问答（RAG） | `agents/qa`（10 节点） | `qa/QAChatView` | `qa_sessions`、`knowledge_pending_queue` | ✅ 可用 |
| 简历诊断 | `agents/resume`（8 节点） | `resume/*` | `resume_reviews` | ✅ 可用 |
| 练习批改 | `agents/exam`（9 节点） | `exam/*`、`teacher/ExamReviewView` | `exams`、`questions`、`scoring_points`、`exam_submissions`、`exam_reviews` | 已接入，待联调 |
| 模拟面试 | `agents/interview` | `interview/*` | `interview_questions`、`interview_sessions` | 已接入，待联调 |
| 知识缺口处理 | `api/v1/knowledge.py` | `teacher/KnowledgePendingView` | `knowledge_pending_queue` | 已接入，待联调 |

> 统一助手通过引导卡片打开练习、简历和面试页面。教师复核及知识缺口接口仅允许同租户的 `teacher`、`admin` 访问。

---

## 技术栈

| 层 | 选型 | 版本 | 用途 |
|---|---|---|---|
| 编排 | LangGraph | 1.0.9 | 状态图编排、条件边、Checkpointer |
| 编排 | LangChain | 1.2.10 | 消息抽象、工具、Prompt |
| 接口 | FastAPI | 0.110.0 | 异步 API、依赖注入、lifespan |
| 接口 | sse-starlette | 2.1.3 | 流式问答（SSE） |
| 接口 | uvicorn | 0.32.1 | ASGI Server |
| 大模型 | DeepSeek `deepseek-chat` | OpenAI 兼容接口 | 生成、路由、结构化抽取 |
| 嵌入 | BGE-M3（本地） | FlagEmbedding ≥1.2 | dense(1024) + sparse 双向量 |
| 精排 | BGE-Reranker（本地） | sentence-transformers 3.3 | CrossEncoder 相关性打分 |
| 分类 | MiniLM-L6-v2（微调） | transformers 4.51 | 通用/专业二分类 |
| 向量库 | Milvus | 2.4.0 standalone | Hybrid 检索（HNSW + SPARSE_INVERTED） |
| 关系库 | PostgreSQL | 15 | 用户、业务状态、会话摘要 |
| 驱动 | asyncpg + SQLAlchemy 2.0 | — | 异步 DB 访问 |
| 认证 | python-jose + passlib(bcrypt) | — | JWT 签发/校验、密码哈希 |
| 文档解析 | PyMuPDF / python-docx | — | PDF、Word 解析 |
| MCP | mcp（FastMCP） | 1.9.0 | 知识库检索、联网搜索暴露为 MCP 工具 |
| 前端 | Vue 3 + Vite 5 + Element Plus + Pinia | — | SPA、SSE 渲染 |
| 基础设施 | Docker Compose | — | PostgreSQL / Milvus / etcd / MinIO / Attu |

---

## 系统架构

六层，自上而下单向依赖：接入 → 接口 → 编排 → Agent → 能力 → 数据。

```mermaid
flowchart TB
    subgraph L1["接入层 · 浏览器"]
        A1["Vue 3 SPA<br/>统一助手 / 问答 / 简历 / 练习 / 面试"]
        A2["Axios 封装<br/>JWT 注入 · 401 跳登录"]
    end

    subgraph L2["接口层 · FastAPI"]
        B1["/api/v1 总路由<br/>auth · resume · qa · chat · exam · interview · knowledge"]
        B2["JWT 鉴权依赖<br/>get_current_user"]
        B3["SSE 流式响应"]
        B4["lifespan<br/>迁移 · 模型预热 · MCP 生命周期"]
        B5["/mcp/kb · /mcp/web-search<br/>MCP 子应用 mount"]
    end

    subgraph L3["编排层"]
        C1["统一入口路由<br/>规则拦截 → LLM 分类"]
        C2["Orchestrator<br/>single / pipeline / clarify"]
        C3["Agent 图懒加载注册表"]
        C4["with_retry<br/>重试 → 降级 → 兜底"]
    end

    subgraph L4["Agent 层 · LangGraph"]
        D1["QA Agent<br/>10 节点 · 3 组条件边"]
        D2["简历诊断 Agent<br/>8 节点线性链"]
        D3["练习批改 · 教师复核"]
        D4["模拟面试 · 评估报告"]
    end

    subgraph L5["能力层 · 进程内单例"]
        E1["LLM 工厂<br/>实例缓存"]
        E2["BGE-M3 嵌入"]
        E3["BGE-Reranker"]
        E4["MiniLM 分类器"]
        E5["MemorySaver<br/>按 Agent 隔离"]
    end

    subgraph L6["数据层 · Docker"]
        F1["PostgreSQL :5433"]
        F2["Milvus :19531"]
        F3["etcd + MinIO"]
        F4["Attu :30000"]
    end

    A1 --> A2 --> B1
    B1 --> B2 --> C1
    B1 --> B3
    B1 --> B4
    B1 --> B5
    C1 --> C2 --> C3 --> C4
    C4 --> D1
    C4 --> D2
    D1 --> E2 & E3 & E4 & E1 & E5
    D2 --> E1
    D1 --> F2
    D2 --> F1
    B1 --> D3 & D4
    B1 -->|知识缺口处理| F1
    D3 --> E1 & E5 & F1
    D4 --> E1 & F1
    E2 --> F2
    F2 --- F3
```

---

## 请求时序

一次提问的完整链路。注意三层筛子：**零 Token 规则拦截 → LLM 路由 → Agent 执行**。

```mermaid
sequenceDiagram
    autonumber
    participant U as 浏览器
    participant API as FastAPI<br/>/chat/stream
    participant R as 规则拦截<br/>_pre_filter
    participant L as LLM 路由<br/>_llm_route
    participant G as QA LangGraph
    participant DB as Milvus / PG

    U->>API: POST {session_id, message} + JWT
    API->>R: 五类社交/元场景精确匹配
    alt 命中（你好/谢谢/你是谁…）
        R-->>U: token(模板回复) + done（0 Token）
    else 未命中
        API->>L: DeepSeek 判定标签
        L-->>API: {label, reason}
        API-->>U: routing_decision（路由卡片）
        alt label = qa
            API->>G: astream_events(state, thread_id)
            G->>DB: 读会话摘要 / 混合检索
            DB-->>G: 候选 chunk + 精排分
            G-->>API: progress / token / meta
            API-->>U: SSE 逐字输出 + 引用来源
        else label = exam / resume / interview
            API-->>U: guidance（引导跳转卡片）
        else label = multi_agent
            API-->>U: pipeline_plan（简历→面试 两步计划）
        else clarify
            API-->>U: 追问提示
        end
        API-->>U: done
    end
```

SSE 事件类型：`routing_decision` / `progress` / `token` / `guidance` / `pipeline_plan` / `meta` / `done` / `error`。

---

## 核心实现流程

### 1. 统一入口的跨 Agent 路由

`backend/api/v1/unified_chat.py`，两级判定：

**第一级：规则前置拦截（零 Token）** — `_pre_filter()`

| 类别 | 匹配方式 | 回复 |
|---|---|---|
| 问候（你好/在吗/hi） | 去尾标点后精确匹配 | 功能清单模板 |
| 感谢（谢谢/辛苦了/太棒了） | 精确匹配 | 客套回复 |
| 道别（再见/拜拜/88） | 精确匹配 | 结束语 |
| 身份询问（你是谁/介绍你自己） | 正则 | 多 Agent 自我介绍 |
| 功能询问（你能做什么/怎么用） | 正则 | 能力说明 |

全部不调大模型，直接以 `token` 事件把模板文本推给前端。

**第二级：LLM 分类** — `_llm_route()`

让 DeepSeek 在 6 个标签里选一个并给出理由：`qa / exam / resume / interview / multi_agent / clarify`。要求返回严格 JSON（`{"label","reason"}`），解析失败或调用异常时**降级为 `qa`**，不中断 SSE 流。

> 这里刻意不用本地分类模型：跨 Agent 路由调用频率低，LLM 开销可接受；而本地 MiniLM 只服务 QA 内部的 4 分类，属于高频、必须快的场景。

**第三级：按标签分发**

- `qa` → 透传 QA Agent 的流式事件
- `exam` / `resume` / `interview` → 只回 `guidance` 引导卡片（这三个任务都要先上传文件或选岗位，前端对应页面才有入口）
- `multi_agent` → 回 `pipeline_plan`（简历诊断 → 模拟面试两步）
- `clarify` → 追问

**Orchestrator**（`backend/core/orchestrator.py`）负责真正执行：
- `single`：取（懒加载的）Agent 图，`ainvoke` 一次
- `pipeline`：按序串行执行多个 Agent，前一步的 `structured_output` 注入后一步 `context`；简历分 < 60 直接终止，不进面试
- 统一出口 `AgentResponse`，任何异常都转成失败响应，不向上抛

### 2. QA Agent：三层意图识别 + 四种检索策略

`backend/agents/qa/`（state / nodes / graph / prompts）

**意图识别分三层**（`classify_query_node`）：

1. **规则层**：闲聊/时间类直接判 `GENERAL`；含学习资料/项目信号词的直接判「专业」，跳过 MiniLM
2. **模型层**：MiniLM 二分类（通用 / 专业），CPU 推理走线程池避免阻塞事件循环
3. **策略层**：专业问题再定检索策略——先用规则快判（`有哪些/对比/梳理` → `BROAD`；短问句 + `原理/区别` → `VAGUE`），规则判为 VAGUE/BROAD 且问题 ≥18 字时再用 LLM 校正

**四种检索策略对应四条路径**：

| query_type | 预处理 | 召回数 | 说明 |
|---|---|---|---|
| `GENERAL` | 无 | — | 跳过 RAG，直接 LLM（可联网） |
| `PRECISE` | 无 | 8 | 原始问题直接检索 |
| `VAGUE` | HyDE 生成假答案，用它去检索 | 10 | 语义扩充，多召回 |
| `BROAD` | 拆 3 个子问题并行检索，按内容前 100 字去重取最高分 | 4 × 3 | 复杂问题 |

**状态机**（`build_qa_graph`）：10 节点、3 组条件边

```mermaid
flowchart LR
    S([START]) --> C[classify_query]
    C -->|GENERAL| GG[generate_general]
    C -->|GENERAL_WEB| WS[web_search]
    C -->|PRECISE| RT[retrieve]
    C -->|VAGUE| HD[hyde_generate] --> RT
    C -->|BROAD| MQ[multi_query_rewrite] --> RT
    RT -->|confidence ≥ 0.75| GR[generate_rag]
    RT -->|低置信 + 开联网| WS
    RT -->|低置信 + 不联网| GD[generate_direct]
    WS -->|query_type=GENERAL| GG
    WS -->|来自低置信| GD
    GR --> SM[save_memory]
    GG --> SM
    GD --> EP[enqueue_pending] --> SM
    SM --> E([END])
```

**三个收尾节点各自的意义**：

- `save_memory`：写 `qa_sessions.summary`（对话摘要落库，下轮 `classify_query` 读回来当上下文）
- `enqueue_pending`：低置信度/直答兜底的问题写入 `knowledge_pending_queue`，形成「知识库缺口清单」，供管理员端补充——把答不好的问题变成可运营的资产
- `fallback_used`：标记本次是否降级，透传到 `AgentResponse`

**记忆机制**（`core/memory.py`）：
- `MemorySaver` 按 Agent 类型隔离（不同 State schema 共用会 msgpack 冲突）
- `thread_id = student_{id}_session_{id}`，同学习者不同会话互不干扰
- 滑动窗口保留最近 10 轮；每满 10 轮用 LLM 做一次增量摘要压缩

### 3. 简历诊断 Agent：8 节点线性流水线

`backend/agents/resume/`，无分支，顺序依赖：

```
upload_to_minio → download_pdf → extract_text → extract_structured
→ run_six_dimensions → diagnose_issues → generate_summary → save_results
```

| 节点 | 做什么 | 写入 State |
|---|---|---|
| `upload_to_minio` | PDF 落对象存储 | `pdf_minio_path` |
| `download_pdf` | 取回本地临时文件 | `pdf_local_path` |
| `extract_text` | PyMuPDF 抽全文 | `raw_text` / `page_count` |
| `extract_structured` | LLM 结构化抽取（教育/项目/工作/技能/证书） | `structured` |
| `run_six_dimensions` | 六维度**并行**评审（`asyncio.gather`），加权汇总 | `dimension_scores` / `weighted_score` |
| `diagnose_issues` | 逐条问题诊断，带原文定位 | `issues` |
| `generate_summary` | 亮点 / 改进方向 / 匹配度 | `summary` |
| `save_results` | 落库 `resume_reviews` | — |

**六维度与权重**（`SIX_DIMENSIONS`，代码层固定，LLM 只给分）：

| 维度 | 权重 | 关注点 |
|---|---|---|
| 项目深度 | 0.30 | 量化数据、技术选型理由、个人贡献、难点解决 |
| 技术匹配度 | 0.25 | 与目标岗位匹配度、技能层次（熟练/掌握/了解） |
| 表达规范性 | 0.15 | 动词开头、STAR 结构、错别字、歧义 |
| 简历结构 | 0.15 | 模块完整性、排版逻辑、信息密度 |
| 量化程度 | 0.10 | 性能指标、用户量、优化幅度 |
| 真实可信度 | 0.05 | 是否夸大、技术深度与年限是否匹配 |

加权分 = Σ(维度分 × 权重)，权重和 1.0。`diagnose_issues` 额外输出 `location` 字段（如「项目经历-电商系统-第2句」），实现**带原文定位**的修改建议。

> 这张图编译时**没挂 checkpointer**（`builder.compile()`），简历诊断是独立任务，不需要多轮记忆。

### 4. 知识库构建：离线 ETL

`scripts/build_knowledge_base.py`（需先跑 `scripts/init_milvus.py` 建集合）

```
原始文档(.md/.pdf)
  → Step1 读取（TextLoader / PyPDFLoader）
  → Step2 智能分块（MarkdownHeaderTextSplitter 按标题 + RecursiveCharacterTextSplitter 兜底）
  → Step2.5 Contextual RAG：LLM 为每个 chunk 生成一句上下文描述，拼在正文前
  → Step3 BGE-M3 嵌入：一次推理同时产出 dense(1024) + sparse
  → Step4 幂等 upsert 写入 Milvus（chunk id = MD5(document_id + index + content[:50])）
```

Contextual RAG 是相对普通 RAG 的关键差异：切块后容易丢上下文（「上文说的这个方法」），入库前让 LLM 补一句语境，召回质量明显提升。该步骤失败会降级保留原始 chunk，不阻断建库。

---

### 5. 练习批改与教师复核

在项目根目录执行 `python -m scripts.seed_standard_exam` 可为 `tenant_default` 添加 Java 示例卷。练习编号为 `e0000001-0000-0000-0000-000000000001`，重复执行会跳过已有试卷。

学员输入编号并上传不超过 20 MB 的 `.docx`。每题用独立段落写题号（如「第1题」），下一段写答案（如「答：A」）。系统按题号匹配试卷，客观题比对答案，简答题按得分点评分，代码题由模型评审，不执行提交的代码。

批改流程从 `ai_processing` 进入 `pending_review`，在教师复核节点暂停。教师可以调整分数、填写批注或直接确认，发布后学员可查看逐题结果和薄弱点。批改失败时状态回到 `submitted`，允许重新交卷。

### 6. 模拟面试

选择目标岗位，可关联本人已完成的简历诊断。面试从自我介绍开始，依次进入技术基础、项目深挖和总结。模型参考同租户的岗位题和通用题，题库为空时根据岗位和对话提问。第六次回答后自动生成报告，也可点击「结束面试」提前结束。

会话历史和阶段保存在 `interview_sessions.summary`，可从列表继续。SSE 接口通过 `done` 事件返回整轮回复，失败时发送 `error`。报告包含总分、分项评价、优势、改进建议和复习主题。

### 7. 知识缺口处理

教师和管理员在「知识待补充」中按状态查看问题和置信度。补充资料并更新知识库后，将问题标记为已解决；重复或无关问题可以忽略。系统记录处理人和时间，标记操作本身不会修改 Milvus 索引。

---

## 混合检索与精排细节

`backend/core/reranker.py: retrieve()` —— 向量化 → 混合召回（粗排）→ 精排，调用方只传文本。

```
query → BGE-M3 encode_query → (dense, sparse)
      → Milvus hybrid_search：
            AnnSearchRequest#1  embedding  COSINE  HNSW(ef=64)     limit=top_k
            AnnSearchRequest#2  sparse     IP      SPARSE_INVERTED limit=top_k
            WeightedRanker(0.7, 0.3)  ← 语义 7 : 关键词 3
      → 候选（默认 10 条，带 source_name 等元数据）
      → BGEReranker.rerank_with_confidence：
            CrossEncoder.predict([(query, doc)]) → [0,1] 概率
            降序取 top3，top1 分数即 confidence
```

**置信度阈值 0.75** 是硬闸门：≥ 0.75 走 RAG 生成（带引用），< 0.75 走联网补充或 LLM 直答兜底。

> 实测（CPU，20 chunk 的小知识库）：提问「大模型微调的主要方式有哪些」→ top1 置信度 **0.9888**，命中对应章节，直接走 `generate_rag`。

**Milvus 索引**：dense → HNSW + COSINE（M=16, efConstruction=256）；sparse → SPARSE_INVERTED_INDEX + IP（drop_ratio_build=0.2）；`tenant_id`/`course_id` 建 INVERTED 标量索引加速过滤。

---

## 数据模型

**PostgreSQL**（12 张表，启动时由 `db/migrations.py` 幂等补丁字段）

| 域 | 表 |
|---|---|
| 用户 | `users`（tenant_id / username / email / password_hash / role / class_id / is_active） |
| 问答 | `qa_sessions`（thread_id 对齐 LangGraph）、`knowledge_pending_queue` |
| 简历 | `resume_reviews`（六维度分数、加权分、issues JSONB、summary） |
| 练习 | `exams` → `questions` → `scoring_points`、`exam_submissions`（weak_points JSONB）、`exam_reviews` |
| 面试 | `interview_questions`（题库）、`interview_sessions` |
| 其他 | `test`（调试遗留） |

**Milvus**：单集合 `knowledge_domain`

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | VARCHAR(64) PK | MD5 内容哈希，幂等 upsert |
| `embedding` | FLOAT_VECTOR(1024) | BGE-M3 dense |
| `sparse_embedding` | SPARSE_FLOAT_VECTOR | BGE-M3 lexical weights |
| `content` / `source_name` | VARCHAR | 正文、来源标注（如「Java讲义 > 第3章 > 3.1 IOC」） |
| `tenant_id` / `course_id` | VARCHAR | 多租户 / 知识范围过滤 |
| `chunk_index` / `document_id` / `chunk_type` / `version` / `updated_at` | — | 定位与版本 |

> 多租户采用**单集合 + tenant_id 过滤**，而不是一租户一集合。代价是过滤字段必须建索引，收益是集合数量可控、运维简单。

---

## 目录结构

```
learnmate/
├── backend/
│   ├── main.py                 # FastAPI 入口：lifespan（迁移/模型预热/MCP）、CORS、mount
│   ├── config.py               # pydantic-settings，读 .env.local，单例
│   ├── dependencies.py         # DB 会话、JWT 鉴权依赖
│   ├── api/
│   │   ├── router.py           # /api/v1 总路由
│   │   └── v1/                 # auth · resume · qa · unified_chat · exam · interview · knowledge
│   ├── agents/
│   │   ├── qa/                 # state · nodes(834 行) · graph · prompts
│   │   ├── exam/               # Word 解析、三类题型批改、教师复核
│   │   ├── interview/          # 阶段推进、提问、评估
│   │   └── resume/             # state · nodes · graph · prompts
│   ├── core/
│   │   ├── orchestrator.py     # 单 Agent / Pipeline 编排
│   │   ├── knowledge_base.py   # BGE-M3 单例 + Milvus 客户端 + Hybrid 检索
│   │   ├── reranker.py         # BGE-Reranker + retrieve() 一体化
│   │   ├── query_classifier.py # MiniLM 意图分类
│   │   ├── llm_factory.py      # 模型唯一入口（Agent→模型路由表 + 实例缓存）
│   │   ├── memory.py           # Checkpointer / 滑动窗口 / 摘要压缩
│   │   ├── retry.py            # 三层兜底装饰器
│   │   └── logger.py / exceptions.py
│   ├── mcp_code/               # 知识库、联网搜索两个 MCP Server + 客户端
│   └── db/migrations.py        # 幂等 DDL 补丁
├── frontend/
│   └── src/                    # views / components / api / stores / composables(useSSEChat)
├── scripts/
│   ├── init_milvus.py          # 建集合 + 索引
│   ├── build_knowledge_base.py # 建库 ETL
│   ├── init_pg_db.sql          # 建表
│   ├── seed_standard_exam.py   # Java 示例卷和得分点
│   └── seed_data.py            # 种子数据
├── models/                     # 本地模型权重（classifier / my_minilm）
├── files/                      # 待入库的原始文档
├── docs/                       # 架构图册、启动说明
├── docker-compose.yml          # PG / Milvus / etcd / MinIO / Attu
└── requirements.txt
```

---

## 快速开始

### 0. 前置

- Windows / macOS / Linux，Python 3.10+，Node 18+，Docker Desktop
- 本地模型权重：`bge-m3`、`bge-reranker-large`、微调后的 `my_minilm`
- DeepSeek API Key

> **模型权重不随仓库提供**（合计约 4.7GB，已加入 `.gitignore`）。请自行从 HuggingFace / ModelScope 下载后放到 `models/` 下：
>
> | 目录 | 模型 |
> |---|---|
> | `models/bge-m3` | [BAAI/bge-m3](https://huggingface.co/BAAI/bge-m3) |
> | `models/bge-reranker-large` | [BAAI/bge-reranker-large](https://huggingface.co/BAAI/bge-reranker-large) |
> | `models/classifier/all-MiniLM-L6-v2` | 基座分类模型 |
> | `models/my_minilm` | 本项目微调后的意图分类模型（可用 `scripts/` 下的训练脚本重新生成） |
>
> 路径写在 `.env.local` 的 `BGE_M3_MODEL_PATH` 等变量里，支持绝对路径或相对项目根（如 `./models/bge-m3`）。

### 1. 基础设施

```bash
docker compose --env-file .env.local up -d
```

| 服务 | 端口 | 说明 |
|---|---|---|
| PostgreSQL | 5433 | 避开本机 5432 |
| Milvus | 19531 | 避开本机 19530 |
| Attu | 30000 | 向量库可视化 |
| etcd / MinIO | 内部 | Milvus 依赖，不对外暴露 |

### 2. 配置 `.env.local`

仓库不包含任何真实凭据，先复制模板再填自己的值：

```bash
cp .env.example .env.local
```

```ini
DB_HOST=localhost
DB_PORT=5433
DB_NAME=eduagent
DB_USER=<db_user>
DB_PASSWORD=<db_password>

MILVUS_HOST=localhost
MILVUS_PORT=19531

# 大模型密钥：不填则路由与回答生成都会失败
DEEPSEEK_API_KEY=<your_api_key>
DEEPSEEK_BASE_URL=https://api.deepseek.com/v1

# 登录令牌签名密钥，换成随机长字符串
JWT_SECRET_KEY=<random_long_secret>
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=10080

# 本地模型路径：支持绝对路径，或相对项目根（如 ./models/bge-m3）
BGE_M3_MODEL_PATH=./models/bge-m3
RERANKER_MODEL_PATH=./models/bge-reranker-large
CLASSIFIER_MODEL_PATH=./models/classifier/all-MiniLM-L6-v2
FINETUNED_CLASSIFIER_PATH=./models/my_minilm

DATA_PATH=./files/training_data.jsonl
MODEL_OUTPUT_DIR=./models/my_minilm
```

> 键名大小写不敏感（`pydantic-settings` 配置了 `case_sensitive=False`），这里用大写是为了和 `docker compose` 的变量名保持一致。`DATA_PATH`、`MODEL_OUTPUT_DIR` 对应 MiniLM 微调脚本的样本目录与输出目录。

### 3. 依赖与建库

```bash
python -m venv .venv && .venv/Scripts/activate    # Windows
pip install -r requirements.txt

# 建 Milvus 集合（会 drop 旧集合并重建索引）
PYTHONPATH=. python scripts/init_milvus.py

# 导入文档（注意 Step2.5 Contextual RAG 需要可用的 API Key）
cd scripts && python build_knowledge_base.py
```

### 4. 启动后端

```bash
uvicorn backend.main:app --host 0.0.0.0 --port 8000
# 首次启动会自动执行 DB 迁移 + 并行预热 3 个本地模型（约 20~40s）
```

- Swagger：http://127.0.0.1:8000/docs
- 健康检查：http://127.0.0.1:8000/health

### 5. 启动前端

```bash
cd frontend
npm install
npm run dev        # http://127.0.0.1:3000
```

`frontend/.env.local` 里 `VITE_API_BASE_URL` **留空**即可（走同源 `/api/v1` + vite proxy），这样换 IP 不用改前端。

### 6. 登录

库里默认没有账号，需手动插入（bcrypt 哈希）：

```sql
INSERT INTO users (tenant_id, username, email, password_hash, role)
VALUES ('tenant_default','<username>','<username>@example.local','<bcrypt-hash>','student');
```

---

## 接口清单

统一前缀 `/api/v1`，除登录外均需 `Authorization: Bearer <token>`。

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/auth/login` | 登录（支持用户名或邮箱），返回 JWT |
| GET | `/auth/me` | 校验 Token，返回 `{user_id, role, tenant_id}` |
| POST | `/chat/stream` | **统一入口**（SSE），自动路由到对应 Agent |
| POST | `/qa/chat` | QA 非流式问答 |
| POST | `/qa/chat/stream` | QA 流式问答 |
| GET | `/qa/sessions/{session_id}/history` | 会话历史 |
| POST | `/resume/upload` | 上传 PDF 简历（202 + 后台跑图） |
| GET | `/resume/reviews/{review_id}` | 查询单份诊断报告 |
| GET | `/resume/reviews` | 当前用户诊断列表 |
| DELETE | `/resume/reviews/{review_id}` | 删除诊断记录 |
| POST | `/exam/submit` | 提交练习，返回 202 和提交编号 |
| GET | `/exam/my-submissions`、`/exam/my-submissions/{submission_id}` | 本人提交列表和批改结果 |
| GET | `/exam/pending-reviews`、`/exam/submissions/{submission_id}/review` | 教师待复核列表和详情 |
| POST | `/exam/submissions/{submission_id}/confirm` | 确认或修改后发布 |
| POST / GET | `/interview/sessions` | 新建面试 / 查看本人会话 |
| GET | `/interview/sessions/{session_id}` | 恢复面试历史和当前阶段 |
| POST | `/interview/sessions/{session_id}/chat`、`/interview/sessions/{session_id}/chat/stream` | 提交回答，返回 JSON 或 SSE |
| GET | `/interview/sessions/{session_id}/report` | 查看面试报告 |
| GET | `/knowledge/pending` | 按 status、page、size 查询知识缺口 |
| PATCH | `/knowledge/pending/{item_id}` | 将待处理问题标记为 resolved 或 dismissed |
| GET | `/health` | 健康检查 |
| POST | `/mcp/kb/mcp/` | MCP：知识库检索工具 `search_knowledge_base`（无鉴权，同进程内网调用） |
| POST | `/mcp/web-search/mcp/` | MCP：联网搜索工具 `web_search`（Tavily 优先，DuckDuckGo 兜底） |

> MCP 路径看起来是两层：`/mcp/kb` 是 `app.mount()` 的挂载点，`/mcp` 是 FastMCP 的默认 streamable-http 路径，所以完整地址是 `/mcp/kb/mcp/`。客户端封装在 `backend/mcp_code/client.py`。

---

## 关键设计决策

| 决策 | 理由 |
|---|---|
| **统一入口 + 引导卡片**，而不是让入口直接执行所有 Agent | 练习/简历/面试都需要先选文件或岗位，硬塞进对话框体验差；用 `guidance` 把用户导到专用页面，职责更清晰 |
| **跨 Agent 路由用 LLM，Agent 内意图用 MiniLM** | 前者低频、标签空间大，LLM 更准；后者每轮都跑，必须本地、毫秒级 |
| **规则 → 关键词 → 模型 → LLM 四级降级** | 能不用模型就不用，成本与延迟都省；规则误判时再用 LLM 兜 |
| **Hybrid 检索 0.7/0.3** | BGE-M3 的 dense 抓语义、sparse 抓专有名词（如「Spring IOC」），技术问答里术语精确匹配很重要 |
| **精排后取 top1 分数当置信度** | CrossEncoder 输出就是 [0,1] 概率，天然可比，不需要额外归一化；0.75 是实测的经验阈值 |
| **低置信度入 `knowledge_pending_queue`** | 把「答不出来的问题」变成知识库运营任务，形成闭环 |
| **单集合 + tenant_id 过滤** | 租户数不确定，多集合难运维；标量索引足够快 |
| **每个 Agent 独立 MemorySaver** | 不同 State schema 共用同一个 saver 会在 msgpack 序列化时字段冲突 |
| **Agent 图懒加载** | 启动只加载模型，不 build 全部图；首次调用才编译，冷启动更快 |
| **模型预热 + 失败不阻断启动** | 本地模型首次加载 5~15s，放在 lifespan 里并行预热；失败只告警，保证服务能起来（配置错误时至少能看日志、调文档） |
| **Contextual RAG** | 切块必然丢上下文，入库前补一句语境，召回质量提升显著 |

---

## 已知限制

| 项 | 现状 | 影响 |
|---|---|---|
| 练习复核 | 未发布的批改依赖进程内检查点 | 单进程使用，重启后可能无法继续复核；已发布成绩存入 PostgreSQL |
| 记忆持久化 | `MemorySaver` 进程内内存，重启即丢 | 生产需换 `AsyncPostgresSaver`（依赖已预装） |
| CORS | `allow_origins=["*"]` + `allow_credentials=True` | 生产必须收敛到白名单 |
| JWT | 有效期 7 天，无 refresh token、无黑名单 | 无法主动踢人下线 |
| MCP Server | 无鉴权，依赖同进程内网访问 | 对外暴露会有风险 |
| 可观测性 | 仅结构化日志，无 trace / metrics | 排障靠日志关键词 |
| 并发 | 本地模型 CPU 推理是瓶颈，BGE-M3 单次 query 约 100~200ms | 高并发需 GPU 或独立 embedding 服务 |
| 部署 | compose 只覆盖中间件，应用需手工起 | 无 CI/CD、无镜像 |
| 代码 | `agents/qa/nodes.py` 830+ 行、`unified_chat.py` 460 行 | 可继续按职责拆分 |

**后续计划**：补齐 exam / interview Agent → 接 `AsyncPostgresSaver` → 加 OpenTelemetry 链路追踪 → 应用容器化 + CI。

---

## 踩坑记录

实跑时最容易卡住的四处，都是环境/配置问题，不是代码问题：

| 现象 | 原因 | 处理 |
|---|---|---|
| 启动报 `Incorrect path_or_model_id`，随后尝试联网下载模型 | `.env.local` 里 BGE-M3 / Reranker 路径是别人机器的绝对路径 | 改成自己机器上的真实目录；离线环境加 `HF_HUB_OFFLINE=1` 避免无意义重试 |
| 点登录一直提示「用户名或密码错误」，后端日志里**没有任何 login 请求** | 前端两处写死了一个不可达的局域网 IP：`frontend/.env.local` 的 `VITE_API_BASE_URL` 和 `vite.config.ts` 的 proxy target | `VITE_API_BASE_URL=` 留空走同源 + proxy；后端绑 `0.0.0.0` |
| 迁移全部告警 `WinError 1225 远程计算机拒绝网络连接` | 启动时 5433 还没有 Postgres 监听 | 先起容器再起后端；迁移是幂等 DDL，失败不阻断启动 |
| Docker 起不来，backend crashed / `Access is denied` | 受限会话无法覆盖 `~/.docker/daemon.json` | 手动启动 Docker Desktop |
| 查询返回空、问答降级 | Milvus 里没有数据 | 先 `init_milvus.py` 再 `build_knowledge_base.py` |
| `users` 表 0 行导致 401 | 只建了表没塞数据 | 手动插入账号 |

排查小技巧：不想翻 `.env` 的时候，直接问 Vite 要转换后的模块，能看到注入的真实环境变量值：

```bash
curl -s http://127.0.0.1:3000/src/api/client.ts | head -1
```

---

## 文档

- [`docs/LearnMate_架构与数据流图册.html`](docs/LearnMate_架构与数据流图册.html)：6 张 SVG 图（分层架构 / 请求时序 / QA 状态机 / 简历流水线 / 知识库构建 / 数据模型）+ 实跑记录
- [`docs/本地启动说明.md`](docs/本地启动说明.md)：命令、端口、演示账号速查
