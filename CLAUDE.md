# CLAUDE.md — insurance-advisor

保险顾问 AI 助手（子项目说明）。工作区通用规范见根目录 `CLAUDE.md`。

## 技术栈

- 后端：FastAPI + Pydantic v2 + SQLAlchemy 2 async + PostgreSQL（asyncpg）+ Milvus（pymilvus）
- 编排：LangChain + LangGraph Supervisor 式多 Agent（子图嵌套隔离）
- 模型：DeepSeek（对话）、硅基流动 BGE-M3（向量）、BGE-Reranker（重排）——全部经 `.env` 配置
- 文档解析：MinerU（Docker CPU 镜像，`POST /file_parse`）→ 回退 PyPDFLoader；DOCX/PPTX 专用 loader
- 前端：Vite + Vue3 + TS（strict）+ Element Plus + Pinia

## 分层架构（必须遵守）

`Router → Service → Repository → Models`，依赖通过 FastAPI 依赖注入传递：

- **Router** 只做参数校验与响应包装，不写业务逻辑
- **Service** 承载业务规则，可跨多个 Repository
- **Repository** 只做数据访问，不包含业务判断
- **Models** 为 SQLAlchemy 2.x `Mapped` 风格 ORM；运行时 DDL 由启动时 `create_all` 完成
- LangGraph checkpoint 表由 `AsyncPostgresSaver.setup()` 自动创建，属框架表

## 知识库设计（不要退化）

- 父子块：子块入 Milvus（负责召回），父块入 PG `parent_chunks`（负责还原上下文）
- 按险种 4 个 Collection：`insurance_life` / `insurance_critical` / `insurance_medical` / `insurance_accident`
- 混合检索：稠密 BGE-M3 + BM25 稀疏（Milvus 服务端 Function）→ RRF → BGE-Reranker
- 检索过滤：`is_active == true`，只召回现行有效条款

## 编排与记忆

- 主图：槽位抽取 → 意图识别（product_advice / clause_query / product_compare / claims / underwriting / chitchat / unknown）→ 子图 → 合规 → 汇总
- 寒暄与无法识别输入不进入检索子图
- 客户画像槽位存 `customer_profiles`，按会话增量合并，跨会话生效

## 认证与用户隔离

- JWT（HS256，PyJWT）+ PBKDF2 密码哈希，见 `core/security.py`
- 公开：商品、健康检查；需登录：聊天、会话、订单、资料管理
- `sessions.user_id` / `orders.user_id` 按用户过滤；客户画像 `profile_key = user:{id}`
- 首个注册用户接管 `user_id IS NULL` 的历史会话（登录体系上线前的数据）
- 新增表结构时注意：既有库通过 lifespan 中的 `ALTER TABLE ... IF NOT EXISTS` 轻量迁移

## 预处理与检索策略

- `preprocess` 节点一次 LLM 调用输出：意图、险种、槽位、search_query、needs_clause
- `needs_clause=false` 时产品咨询子图跳过检索，直接用商品库回答（不引用条款）
- 结论类问题（能否承保/理赔）在 `preprocess` 后直接短路到合规节点

## 流式与合规

- 生成使用流式 LLM；`services/streaming_compliance.py` 按句校验后逐句输出
- 图执行完成后合规节点复核完整回答；若改写/阻断，通过 SSE `replace` 事件纠正前端展示
- 不得绕过按句校验直接转发模型 token
- 实时链路（意图/槽位/生成）使用 `LLM_FAST_MODEL`（默认 deepseek-chat）；推理型模型会显著增加延迟
- 生成看门狗：首 token 8s 超时重试一次，空闲 15s / 总共 25s 超时失败

## 延迟优化约定

- 常见问法走 `preprocess.fast_preprocess` 关键词快路径，跳过预处理 LLM
- 产品信息类问题（needs_clause=false）不检索条款
- 回答长度控制在 220 字左右；`format_context` 单条父块截断 1000 字
- 检索入口改写不再单独调用 LLM（已在预处理中完成）

## 商城与投保订单

- `products` 表：4 款演示商品（种子数据，价格由 `premium_rates` 最低费率 × 10 万保额计算）
- `orders` 表：完整投保流程（投保人信息 + 健康告知问卷），订单状态固定 `submitted`
- 健康告知有异常答案时 `needs_review=true`，提示转人工核保——**不下核保结论**
- 前端：/shop 商品列表、/shop/:id 详情与投保、/orders 订单列表；问答页支持 `/chat?ask=` 预填提问

## 合规红线（硬性）

- 任何候选回答必须经过 `agents/nodes/compliance.py`，校验通过才可输出
- 禁语/绝对化表述：规则判定，LLM 只用于改写，不允许仅靠提示词
- 「能否承保 / 能否理赔」类问题：固定话术，禁止模型给出结论
- 检索不到必须回答“资料库中未查询到相关资料”，严禁编造

## 常用命令

```bash
# 启动后端（backend 目录下；run.py 在 Windows 下用 Selector 事件循环，psycopg 异步依赖）
.venv/Scripts/python.exe run.py

# 测试（项目根目录）
backend/.venv/Scripts/python.exe -m pytest

# 生成 / 上传演示条款
backend/.venv/Scripts/python.exe scripts/generate_demo_clauses.py
backend/.venv/Scripts/python.exe scripts/upload_demo_clauses.py

# 前端
cd frontend && npm run dev

# 依赖服务
docker compose up -d
```

## 端口

- 后端 8000；前端 5173；PostgreSQL 5433；Milvus 19530；MinerU 8080；MinIO 控制台 9001

## 注意事项

- `.env`、`demo_data/*.pdf`、`backend/data/`、`node_modules/` 不入库
- 演示条款是虚构数据，UI 与文档需保留“演示数据”标识
- 新增险种需同步 `InsuranceType`、`INSURANCE_COLLECTIONS` 与前端选项
