# 保险顾问（insurance-advisor）

面向保险顾问场景的 AI 助手：条款解读、产品咨询与对比、理赔流程、核保规则、保费测算，并提供**保险商城**（商品展示 + 完整投保流程）与 DeepSeek 风格问答界面。

> 内置的保险条款与商品均为**演示数据**，非真实保险产品，仅用于开发与测试。

## 界面预览

> 以下为演示数据下的实际运行界面。

同一个输入框，不同问题会走到不同子图。三个问答截图里，第 1 步（理解问题）与后两步（合规校验、整理回答）完全一致，**只有第 2 步随意图变化**——这就是意图路由在界面上的可见证据。

| 场景 | 第 2 步显示 | 走的子图 |
|---|---|---|
| 条款问答 | 检索条款 | 检索子图（附条款引用） |
| 产品对比 | 对比产品 | 检索子图（多险种 Collection） |
| 保费测算 | 产品咨询与测算 | 产品顾问子图（调用测算工具，不引用条款） |

### 1. 条款问答：回答可溯源

![条款问答：流式回答内联条款编号，底部给出引用条款原文](docs/screenshots/01-clause-qa.png)

回答正文内联条款编号与版本（`AX-CI-2024-002，2024 版，第七条`），底部卡片给出来源条款的原文、条款编号与生效日期，可逐条核对。检索→生成之间不做无依据扩写。

### 2. 产品对比：检索不足时如实说明

![产品对比：横向对比表，缺失数据明确标注未查询到](docs/screenshots/02-product-compare.png)

对比表按维度拉平，检索到的产品填具体条款，未覆盖的部分直接标注「资料库中未查询到完整免责条款」，不做推测性补全。**RAG 的主要风险是「检索不到还硬答」，这里选择显式降级。**

### 3. 保费测算：算不出来就说算不出来

![保费测算：未命中时说明原因，并标注演示费率](docs/screenshots/03-premium-quote.png)

问「50 万保额医疗险多少钱」，商品库里只有按保额分档的演示费率，因而回答先说明「资料库中未查询到该保额的测算结果」，再给出可用数据并标注「演示费率，实际以保险公司报价为准」，同时指出医疗险通常按固定保额设计、不支持自定义保额。

### 4. 保险商城

![保险商城：按险种筛选，展示起价与保障责任标签](docs/screenshots/04-product-mall.png)

按险种筛选，商品卡展示起价、保障责任标签与保额测算口径（10 万保额示例）。每张卡同时提供「查看详情」与「AI 咨询」，把商城和顾问 Agent 串成一条链路。

### 5. 投保流程

![投保流程：保障责任与健康告知同屏，异常项转人工核保](docs/screenshots/05-policy-form.png)

左侧为保障责任、产品亮点、投保提示与条款编号；右侧表单含健康告知四项，任一异常即标记 `needs_review=true` 并提示转人工核保，**系统不输出任何承保结论**。

## 技术栈

- 后端：Python 3.11 + FastAPI + Pydantic v2 + SQLAlchemy 2（async）+ PostgreSQL
- 编排：LangChain + LangGraph（Supervisor 式多 Agent，子图嵌套隔离业务域）
- 知识库：父子块切分；Milvus（按险种分 Collection，稠密 BGE-M3 + BM25 稀疏 → RRF → BGE-Reranker）
- 模型：对话 DeepSeek（OpenAI 兼容）；向量/重排 硅基流动 BGE-M3 / BGE-Reranker
- 文档解析：MinerU（CPU 版 Docker 镜像，PIPELINE backend；不可用时回退 PyPDFLoader）
- 前端：Vite + Vue3 + TypeScript + Element Plus + Pinia
- 流式：SSE

## 架构

```
Router → Service → Repository → Models（+ 依赖注入）
                      ↓
        LangGraph Supervisor 主图
        槽位抽取 → 意图路由 → 五个业务子图 → 合规校验 → 汇总
                 ├── clause_query    条款查询（检索）
                 ├── claims          理赔流程（检索）
                 ├── underwriting    核保规则（检索）
                 ├── product_compare 产品对比（检索）
                 └── product_advice  产品咨询（检索 + 保费测算 + MCP）
```

- **父子块**：子块（滑窗）向量化入 Milvus 负责召回；父块（完整条款）存 PostgreSQL 负责还原上下文。
- **混合检索**：Milvus 内稠密 + BM25 稀疏双路并行，RRF 融合后 BGE-Reranker 重排；按险种 Collection 与 `is_active` 过滤。
- **长期记忆**：LangGraph AsyncPostgresSaver 按会话持久化 checkpoint；客户画像槽位（年龄/家庭结构/预算/已购保单）增量抽取并落库。
- **合规硬拦截**：所有子图输出经合规节点——禁语/绝对化表述检测；「能否承保/能否理赔」类问题统一固定话术，不输出模型判断；校验通过后才流式输出。

### 多 Agent 执行流

![多 Agent 执行流](docs/screenshots/agent-flow.png)

<details>
<summary>流程图源码（Mermaid）</summary>

```
flowchart TD
    Q([用户提问]) --> P["预处理<br/>意图识别 · 槽位抽取 · 查询改写 · needs_clause"]
    P --> A1["条款查询子图"]
    P --> A2["理赔流程子图"]
    P --> A3["核保规则子图"]
    P --> A4["产品对比子图"]
    P --> A5["产品顾问子图<br/>商品库 + 保费测算 MCP"]
    P -.->|能否承保 / 能否理赔| BLK["固定话术短路"]
    CP["合规校验<br/>禁语检测 · 改写 · 拦截"]
    A1 --> CP
    A2 --> CP
    A3 --> CP
    A4 --> CP
    A5 --> CP
    CP --> S["汇总"]
    S --> OUT([流式输出 + 条款来源])
    BLK --> OUT
```

</details>

五个子图共用同一套检索骨架（Milvus 稠密 + BM25 稀疏 → RRF → BGE-Reranker → 相关性判定 → 父块还原），差异在系统提示词与工具集：`product_advice` 额外挂载保费测算工具，且 `needs_clause` 为假时跳过检索。子图内部节点不向顶层暴露，因此界面上的「思考步骤」只显示子图级别的分派结果。

## 快速开始

### 1. 启动依赖（Docker）

```bash
docker compose up -d
```

包含：PostgreSQL（本机 5433）、Milvus standalone（19530）、MinerU（本机 8080）。
MinerU 为 CPU 自建镜像，首次构建需下载依赖与模型，耗时较长。

### 2. 配置环境变量

```bash
cp .env.example .env
```

编辑 `.env`，至少填写：

- `LLM_API_KEY`（DeepSeek）
- `EMBEDDING_API_KEY` / `RERANK_API_KEY`（硅基流动）

> 实时链路默认使用低延迟模型 `LLM_FAST_MODEL=deepseek-chat`（可配置，留空回退 `LLM_MODEL`）。
> 若将推理型模型（如 `deepseek-v4-pro`）用于生成，长上下文下响应可能增加数十秒。

### 3. 后端

```bash
# Python 3.11（本机为 uv 管理的 3.11）
"C:/Users/LENOVO/AppData/Roaming/uv/python/cpython-3.11.15-windows-x86_64-none/python.exe" -m venv backend/.venv
backend/.venv/Scripts/python.exe -m pip install -r requirements-dev.txt

# 启动（在 backend 目录下；run.py 在 Windows 下使用 Selector 事件循环，Checkpointer 依赖）
cd backend
.venv/Scripts/python.exe run.py
```

- API 文档：http://localhost:8000/docs
- 健康检查：http://localhost:8000/api/health

### 4. 生成并导入演示条款

```bash
backend/.venv/Scripts/python.exe scripts/generate_demo_clauses.py
backend/.venv/Scripts/python.exe scripts/upload_demo_clauses.py
```

或在页面「资料管理」中手动上传（需填写险种等元数据），后台自动完成解析、切块、向量化。

### 5. 前端

```bash
cd frontend
npm install
npm run dev
```

访问 http://localhost:5173（开发代理 `/api` → `http://localhost:8000`）。

## 测试

```bash
backend/.venv/Scripts/python.exe -m pytest
```

## 环境说明（国内网络）

- Docker Hub 直连可能超时；镜像源不可用时可将镜像地址替换为镜像站前缀（如 `docker.m.daocloud.io/`），或先 `docker pull` 后重新打 tag。
- MinerU 为 CPU 自建镜像（本机无 NVIDIA GPU），首次构建需下载 PyTorch 等依赖；首次解析会下载模型，缓存在 `mineru_cache` 卷中，之后解析较快。
- `backend/run.py` 在 Windows 下使用 SelectorEventLoop，psycopg 异步连接（LangGraph Checkpointer）依赖此设置；不要改用 `uvicorn` CLI 直接启动。

## API 概览

| 方法与路径 | 说明 |
|---|---|
| GET `/api/health` | 健康检查（PG / Milvus / MinerU） |
| POST `/api/auth/register` | 注册（返回 JWT） |
| POST `/api/auth/login` | 登录（返回 JWT） |
| GET `/api/auth/me` | 当前用户 |
| POST `/api/documents` | 上传条款（multipart + 元数据），后台入库 |
| GET `/api/documents` | 文档列表（含状态） |
| DELETE `/api/documents/{id}` | 删除文档及向量 |
| POST `/api/sessions` | 创建会话 |
| GET `/api/sessions` | 会话列表 |
| GET `/api/sessions/{id}/messages` | 会话消息 |
| POST `/api/chat` | 对话（SSE：node/token/sources/done/error） |
| GET `/api/products` | 商城商品列表（可按险种筛选） |
| GET `/api/products/{id}` | 商品详情 |
| POST `/api/orders` | 创建投保订单（校验健康告知） |
| GET `/api/orders` | 订单列表 |

> 投保订单为演示流程：健康告知存在异常项时标记 `needs_review=true` 并提示转人工核保，**不输出任何承保结论**。

## 账号与数据隔离

- 商品可免登录浏览；聊天、历史会话、订单、资料管理需登录
- 注册/登录使用 Bearer JWT（默认 7 天有效）；聊天记录、订单、客户画像按用户隔离
- 首个注册用户会接管登录体系上线前的历史会话
- 生产环境请通过 `AUTH_SECRET` 覆盖默认开发密钥

## 检索与流式策略

- 预处理节点一次 LLM 调用完成意图识别、槽位抽取、检索改写与 `needs_clause` 判断
- 涉及条款内容才检索条款并附引用；仅产品信息类问题直接使用商品库回答，不引用条款
- 结论类问题（能否承保/理赔）提前短路，直接返回合规固定话术
- 常见问法命中关键词时跳过预处理 LLM；生成使用低延迟模型并限制回答长度
- 生成阶段按句做合规校验后逐句 SSE 输出；图完成后完整合规节点复核，如需改写/拦截通过 `replace` 事件纠正展示
- 生成看门狗：首 token 8 秒超时重试一次；空闲 15 秒 / 单次生成 25 秒超时返回“回答生成超时，请重试”

非 SSE 接口统一返回 `{ success, data, error: { code, message } }`。

## 目录

```
backend/app/
├── core/        配置、异常、响应、依赖注入
├── models/      SQLAlchemy ORM
├── repositories/ 数据访问
├── services/    业务逻辑（含入库流水线、对话服务）
├── routers/     API 路由
├── rag/         解析、父子块切分、向量化、Milvus、重排
├── agents/      LangGraph Supervisor、子图、节点、合规、工具
└── llm/         DeepSeek 客户端封装
frontend/        Vue3 前端
scripts/         演示条款生成与上传
tests/           pytest
```
