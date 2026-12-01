<div align="center">

<img src="docs/assets/nexusagent-logo.svg" alt="NexusAgent 标志" width="150" height="150" />

# NexusAgent

### 企业级自主多智能体决策平台

**简体中文** · [售后项目首页](README.md) · [English](README.en.md)

**以证据为依据的混合检索增强生成（RAG） × 通过 MCP 将自然语言转为 SQL（NL2SQL） × LangGraph 工作流编排**

*把企业制度和经营数据用作决策依据，让每条建议都有据可查。*

<p align="center">
  <a href="https://github.com/tant66758-droid/after-sales-policy-order-agent/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/tant66758-droid/after-sales-policy-order-agent/ci.yml?branch=main&style=flat-square&label=CI&logo=githubactions&logoColor=white" alt="CI" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-Apache%202.0-F59E0B?style=flat-square&logo=apache&logoColor=white" alt="Apache 2.0" /></a>
  <a href="#local-quickstart"><img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.11+" /></a>
  <a href="#cloud-deployment"><img src="https://img.shields.io/badge/Cloud-Release%20Gated-8B5CF6?style=flat-square&logo=googlecloud&logoColor=white" alt="云端发布前须通过验收" /></a>
</p>
<p align="center">
  <a href="#system-architecture"><img src="https://img.shields.io/badge/LangGraph-Multi--Agent-FF6F00?style=for-the-badge&logo=langchain&logoColor=white" alt="LangGraph" /></a>
  <a href="#mcp-data-agent--safe-nl2sql"><img src="https://img.shields.io/badge/MCP-Guarded%20NL2SQL-5865F2?style=for-the-badge&logo=anthropic&logoColor=white" alt="MCP" /></a>
  <a href="#clause-aware-hybrid-rag-pipeline"><img src="https://img.shields.io/badge/Milvus-Hybrid%20Retrieval-00A1EA?style=for-the-badge&logo=zilliz&logoColor=white" alt="Milvus" /></a>
  <a href="#clause-aware-hybrid-rag-pipeline"><img src="https://img.shields.io/badge/BGE-Cross--Encoder-10B981?style=for-the-badge&logo=huggingface&logoColor=white" alt="BGE" /></a>
  <br />
  <a href="#mcp-data-agent--safe-nl2sql"><img src="https://img.shields.io/badge/SQLGlot-AST%20Guard-EC4899?style=for-the-badge&logo=mysql&logoColor=white" alt="SQLGlot" /></a>
  <a href="#distributed-tracing--context-management"><img src="https://img.shields.io/badge/Redis-Optional%20Memory-DC382D?style=for-the-badge&logo=redis&logoColor=white" alt="Redis" /></a>
  <a href="#production-asgi-runtime"><img src="https://img.shields.io/badge/FastAPI-ASGI%20Runtime-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI" /></a>
  <a href="#cloud-deployment"><img src="https://img.shields.io/badge/Cloud%20Run-Container%20%2B%20Jobs-4285F4?style=for-the-badge&logo=googlecloud&logoColor=white" alt="Cloud Run 部署准备" /></a>
</p>

<p align="center">
  <a href="#retrieval-benchmark-v2-results"><img src="https://img.shields.io/badge/Hit%401-96.25%25-22C55E?style=for-the-badge" alt="子块首位命中率 96.25%" /></a>
  <a href="#retrieval-benchmark-v2-results"><img src="https://img.shields.io/badge/MRR%405-98.12%25-06B6D4?style=for-the-badge" alt="前五名平均倒数排名 98.12%" /></a>
  <a href="#engineering-rigor--ci-pipeline"><img src="https://img.shields.io/badge/Unit%20Tests-1%2C941%20Passed-A855F7?style=for-the-badge" alt="P7 验证记录：1,941 项单元测试通过" /></a>
  <a href="#engineering-rigor--ci-pipeline"><img src="https://img.shields.io/badge/Security%20Cases-28%20%2F%2028-F97316?style=for-the-badge" alt="固定安全评测：28 项用例全部通过" /></a>
</p>

<!-- VERIFIED_LIVE_BADGE -->

**[工程设计](#key-engineering-highlights)** · **[系统架构](#system-architecture)** · **[工作台](#interactive-web-analytics-workbench)** · **[API](#api-and-execution-contracts)** · **[评测结果](#retrieval-benchmark-v2-results)** · **[本地快速开始](#local-quickstart)** · **[云部署](#cloud-deployment)** · **[文档导航](#documentation-map)**

| 200 道基准测试题 | 子块首位命中率 96.25% | 28/28 项安全用例通过 | 3 条 Agent 执行路径 |
| :---: | :---: | :---: | :---: |
| 160 道可答，40 道不可答 | 重排后 154/160 道首位命中 | 基于固定用例的边界评测 | 知识问答 · 数据查询 · 混合决策 |

</div>

> **部署状态**　P0–P7 的实现已就绪，线上验收仍待完成。云项目尚未启用计费，托管资源的开通、语料入库和云端实测也尚未完成。自动发布默认关闭。公开 HTTPS 服务通过验收后，页面才会显示上线徽章。各阶段进度见[部署记录](docs/deployment/README.md)。

---

<a id="the-problem-nexusagent-solves"></a>

## NexusAgent 解决什么问题？

补货、折扣审批、保修资格确认和财务风险评估，都需要同时看制度怎么规定、业务数据怎么记录。NexusAgent 在授权范围内把两种证据放进同一条决策流程。答案中的 `[E1]` 指向文档证据，`[D1]` 指向数据证据。用户可以查看请求经过了哪些阶段。如果现有证据不足，系统会明确说明。

工程设计针对四种常见问题：

- **漏读例外条款。** 按条款切分文档，用父块和子块保留政策层级，以及一般规则与例外情形之间的关系。
- **模型虚构字段或生成不安全的 SQL。** 先获取真实表结构，再检查允许访问的表和列，通过 SQLGlot 校验语句，最后由只读数据库账号执行查询。
- **建议缺乏依据。** 输出答案前，先判断证据是否足以回答，再检查引用能否支持结论。
- **对话偏离主题或串用历史。** 限制传给模型的上下文大小，并按租户和访客分配会话键，使历史记录只在对应范围内使用。

这些设计旨在减少缺乏证据的回答，并在无法通过边界检查时停止执行。文中的结果来自合成样例数据和已记录的评测，不能据此推断系统绝无幻觉或已获得生产环境安全认证。

<a id="three-routes-one-evidence-contract"></a>

### 三条执行路径，都要求答案有据可查

| 路径 | 示例问题 | 系统如何取证并作答 |
| :--- | :--- | :--- |
| **知识问答（Knowledge）** | “产品 B 的标准基础保修期是多久？” | 从制度文档中找出相关条款，重排候选片段，并取回所属父块补全上下文，最后在答案中引用原文。 |
| **数据查询（Data）** | “哪些产品的可用库存最低？” | 获取有权访问的表结构，规划并校验只读查询，再引用数据库的查询结果。 |
| **混合决策（Mixed）** | “哪些补货决定需要对照政策复核？” | 将授权范围内的经营数据与相关政策条款结合起来，再审核补货建议是否有充分依据。 |

以上是三类提问的例子。系统会根据能取得的证据决定能否作答、是否需要追问，或是否应返回“证据不足”。仓库随附[合成的企业政策文档](datasets/enterprise_kb/README.md)、[关系数据库样例](datasets/enterprise_operations/README.md)和[按版本管理的评测任务](datasets/agent_tasks/README.md)。

<a id="key-engineering-highlights"></a>

## 关键工程设计

| 能力 | 如何实现、如何核查 |
| :--- | :--- |
| **[LangGraph 多智能体编排](docs/AGENT_WORKFLOW.md)** | 明确定义路由、规划、技能和工具执行、结果审核之间的状态转移。用 Pydantic v2 校验数据格式，为失败情况定义明确的结束状态。 |
| **[按条款组织的混合 RAG](docs/HYBRID_RAG.md)** | 分别用向量和关键词召回候选，通过倒数排名融合（RRF）合并排名，再用交叉编码器重排。稳定的条款标识和父块上下文让每个命中片段都能追溯到原文。 |
| **[通过 MCP 访问数据](docs/DATA_AGENT_AND_MCP.md)** | 运行时管理已安装的 MCP 客户端和服务端，两者通过标准输入输出（stdio）通信。工具提供可访问的表结构并校验 SQL。子进程的标准输出专用于协议消息。 |
| **[依据证据决定是否作答](docs/SECURITY_BOUNDARIES.md)** | 审核证据是否充分，并核对引用及其指向的内容。缺少依据时，以结构化结果说明无法作答。 |
| **[按访问范围隔离会话记忆](src/decision_agent/memory/README.md)** | 可选 Redis 或容量受限的内存存储，支持会话有效期（TTL）、版本检查、去重及滚动摘要。 |
| **[云端部署与权限边界](docs/deployment/README.md)** | CPU 容器以非 root 用户运行，使用可离线加载的固定版本模型与不可变的语料清单。入库作业独立运行，预览环境限制访问，发布流程通过 OIDC 验证身份并检查放行条件。 |

<a id="system-architecture"></a>

## 系统架构

```mermaid
flowchart TD
    UI["Web 工作台 / API 客户端"] --> API["FastAPI：验证访客身份和访问范围"]
    API --> EX["正式请求执行器"]
    EX --> CM["上下文与 token 预算管理器"]
    CM <--> MEM["内存存储 / 可选 Redis"]
    CM --> R["LangGraph 路由器与协调器"]
    R -->|知识| K["知识 Agent"]
    R -->|数据| D["数据 Agent"]
    R -->|混合| M["综合政策与数据的工作流"]
    M --> K
    M --> D
    K --> HY["Milvus 向量检索 + BM25 关键词检索"]
    HY --> RRF["RRF 排名融合"]
    RRF --> CE["BGE 交叉编码器重排"]
    CE --> P["回溯父块，补全条款上下文"]
    D --> PLAN["依据表结构规划查询"]
    PLAN --> MCP["运行时内部通过标准输入输出（stdio）调用 MCP"]
    MCP --> SQL["SQLGlot 校验并限制查询执行"]
    SQL --> DB[("MySQL / Cloud SQL 中的合成数据")]
    P --> REV["审核现有证据是否足以作答"]
    DB --> REV
    REV -->|证据充分| OUT["根据证据作答并标注引用"]
    REV -->|证据不足| STOP["拒绝作答或请求澄清"]
    EX -.-> OBS["请求追踪与强制审计"]

    classDef gateway fill:#0f766e,stroke:#5eead4,color:#fff
    classDef agent fill:#6d28d9,stroke:#c4b5fd,color:#fff
    classDef retrieval fill:#0369a1,stroke:#7dd3fc,color:#fff
    classDef data fill:#b45309,stroke:#fcd34d,color:#fff
    classDef review fill:#15803d,stroke:#86efac,color:#fff
    classDef refusal fill:#be123c,stroke:#fda4af,color:#fff
    class API,EX,CM,OBS gateway
    class R,K,D,M agent
    class HY,RRF,CE,P retrieval
    class PLAN,MCP,SQL,DB data
    class REV,OUT review
    class STOP refusal
```

[架构指南](docs/ARCHITECTURE.md)说明各类资源由哪个组件管理、组件之间怎样协作。[工作流指南](docs/AGENT_WORKFLOW.md)沿着一次请求介绍路由、规划、技能分派、工具调用和审核。读源码可从[应用运行时](src/decision_agent/application/README.md)、[协调器](src/decision_agent/coordination/README.md)和 [LangGraph 工作流](src/decision_agent/workflows/README.md)入手。

<a id="advanced-technology-stack"></a>

### 核心技术栈

| 层次 | 技术 | 用途 |
| :--- | :--- | :--- |
| 工作流编排 | LangGraph、LangChain Core、Pydantic v2 | 用状态图组织工作流，校验模型的结构化输出，规定技能与工具的输入输出格式。 |
| 稠密向量检索 | Milvus、BAAI `bge-small-zh-v1.5` | 在 CPU 上生成 512 维归一化向量，以余弦相似度（COSINE）检索。本地用 HNSW 索引，托管环境用 AUTOINDEX。 |
| 关键词检索与排序 | BM25、RRF、BAAI `bge-reranker-base` | 先用关键词召回候选，再融合不同检索方式的排名，最后在 CPU 上用交叉编码器重排以提高准确度。 |
| 数据工具 | MCP、SQLGlot、SQLAlchemy、PyMySQL | 获取表结构，校验 SELECT 查询和访问范围，控制结果行数，并限制驱动程序的等待时间。 |
| 上下文与会话记忆 | token 预算、内存存储、可选 Redis | 隔离访客和租户的会话，设置有效期（TTL），通过乐观版本检查处理并发更新，并支持按需生成摘要。 |
| 应用服务 | FastAPI、Uvicorn、随 Python 包提供的 HTML/JS | 一个应用同时提供 API 和 Web 工作台，云端使用一个工作进程。 |
| 部署 | Docker、Cloud Run、Cloud SQL、Zilliz、Secret Manager、GitHub OIDC | 基础设施配置和带发布条件检查的自动化流程已就绪，托管环境仍待验收。 |

<a id="clause-aware-hybrid-rag-pipeline"></a>

## 按条款组织的混合检索增强生成（RAG）流程

```text
文档 → 按条款划分父块和子块 → BGE 向量编码 → 存入 Milvus
查询 ┬→ Milvus 稠密向量检索 ─┐
     └→ BM25 关键词检索 ─────┴→ RRF 排名融合
                                   ↓
                            BGE 交叉编码器重排
                                   ↓
                            回溯父块，补全上下文
                                   ↓
                            取出证据，审核能否作答
```

服务运行时使用的语料含 **12 篇文档、36 个父块和 101 个子块**。每个条款都有稳定的标识，便于保留文档层级。命中子块后，系统会取回所属父块，让例外情形和对应的一般规则一起进入上下文。BM25 索引与向量记录中的子块 ID 必须完全一致。云端发布时，本地语料与带版本的远程向量集合配套使用，模型也必须采用相同的修订版本。创建集合和写入数据由专门的写入任务负责，提供查询服务的进程只读。

按条款切分、已冻结的基准测试变体与打包进服务的语料分开保存。各变体沿用原有的文件哈希值和是否采纳该变体的决定。

**相关实现**　[混合检索设计](docs/HYBRID_RAG.md) · [检索组件](src/decision_agent/retrieval/README.md) · [按条款切分并入库](src/decision_agent/ingestion/README.md) · [云端按版本入库](docs/deployment/P5_INGESTION.md)

<a id="mcp-data-agent--safe-nl2sql"></a>

## MCP 数据 Agent 与安全的自然语言转 SQL（NL2SQL）

数据 Agent 通过 MCP 获取获准访问的表结构，据此规划 SQL 查询，校验其抽象语法树（AST），再通过 SQLAlchemy 和 PyMySQL 执行查询。系统实施以下限制。

- 只允许 SELECT 查询，拒绝数据修改、数据定义语句（DDL）以及禁用的 SQL 结构。
- 根据 `DataScope` 的白名单检查表和列，处理 LIMIT 子句，并限制结果行数和单元格数。
- 分别为数据库连接、连接池等待、查询和 MCP 调用设置超时。云端显式指定 SQL 套接字进行连接。
- 公开演示使用合成数据，演示的只读 SQL 账号仅能读取 `products`、`inventory_snapshots`、`purchase_orders` 和 `suppliers` 四张表。

AST 检查与数据库账号权限是两道独立的防线。驱动程序和应用共同控制超时，单靠 SQL 提示（hint）无法保证取消所有服务端操作。MCP 运行在应用内部，无需另外开放公网服务。

查询从规划到执行的过程见[数据 Agent 与 MCP](docs/DATA_AGENT_AND_MCP.md)。校验规则见 [SQL 执行组件](src/decision_agent/data/README.md)。MCP 子进程由谁创建和管理，见 [MCP 客户端](src/decision_agent/mcp_client/README.md)和 [MCP 服务端](src/decision_agent/mcp_server/README.md)。

<a id="distributed-tracing--context-management"></a>

## 分布式追踪与上下文管理

每次请求都会记录路由、检索、重排、MCP 调用和答案综合各阶段的状态与耗时。工作台只展示可安全公开的追踪字段。云端写到标准输出（stdout）的日志包含发布版本、语料版本和服务修订版本的标识。强制审计有明确的失败处理规则，审计事件不含请求或响应正文。这些能力覆盖应用层的结构化追踪；项目未声称已安装 OpenTelemetry 导出器，也未承诺云日志全局防篡改。

会话记忆支持 `disabled`（关闭）、`in_memory`（使用进程内存）和 `redis` 三种模式。云端 v1 配置将历史记录**临时保存在进程内存中，最多容纳 1,000 个会话**，并对会话有效期（TTL）、对话轮数上限、重复操作的幂等处理和乐观版本检查加以约束。启用滚动摘要后，对话达到设定轮数且历史记录保存成功时，系统才会生成摘要。代码已支持 Redis，当前 Compose 配置和首版云部署方案均未包含 Redis 服务。

**相关设计**　[上下文预算](src/decision_agent/context/README.md) · [会话记忆生命周期](src/decision_agent/memory/README.md) · [可观测性](src/decision_agent/observability/README.md) · [强制审计与治理](src/decision_agent/security/README.md) · [云端运行时设计决策](docs/deployment/P2_CLOUD_RUNTIME.md)

<a id="production-asgi-runtime"></a>

## 生产环境 ASGI 运行时

FastAPI 负责启动和清理运行时资源，并提供 `/`、`/assets`、`/health`、`/ready` 和 `/api/v1/agent/execute`。云端启动程序监听 `0.0.0.0:$PORT`。公开演示模式将访问范围限定在预设的合成数据内，要求请求的 HTTPS Origin 精确匹配，并使用带签名、设置了 `Secure`、`HttpOnly` 和 `SameSite=strict` 的访客 Cookie。私有模式默认拒绝执行请求，本地适配器只接受来自本机回环地址的连接。

预设配置将**协作式执行期限设为 240 秒**，短于 **300 秒的 HTTP 超时**。即使等待结果的请求被取消，原生模型调用仍按顺序执行，asyncio 无法强制停止已在 CPU 上运行的工作。配额和单实例设置约束的是进程与资源使用量，无法保证全局支出上限。就绪探针反映启动流程和已注册检查项的结果，无法持续证明所有远程依赖都处于健康状态。

<a id="api-and-execution-contracts"></a>

## API 接口与执行约定

API 和 Web 工作台共用同一套运行时。客户端只需提交少量请求字段，接口会返回经审核、可向客户端公开的响应字段。安全主体身份、租户授权和工具定义均由服务端控制，客户端不能自行指定。

| 接口 | 用途 | 行为约定 |
| :--- | :--- | :--- |
| `GET /` | 打开工作台 | FastAPI 提供随应用包安装的 HTML 页面。 |
| `GET /assets/*` | 加载工作台静态资源 | 返回随应用安装的 JavaScript 和 CSS。 |
| `GET /health` | 检查进程是否存活 | 进程能够响应时返回 `{"status":"ok"}`。 |
| `GET /ready` | 检查运行时是否就绪 | 返回各项依赖的状态。任一必需的启动检查尚未就绪时，返回 HTTP 503。 |
| `GET /api/v1/demo/session` | 初始化公开演示的访客会话 | 仅在公开演示模式下签发带签名的访客 Cookie。 |
| `POST /api/v1/agent/execute` | 执行一次决策请求 | 校验请求、确定身份，在规定的范围内执行，并返回可安全公开的结果。 |

**请求示例**　以下 JSON 是请求格式示例，其中的问题译为“产品 B 的标准基础保修期是多久？”。示例不代表一次实际评测的响应。

```json
{
  "request_id": "warranty-check-001",
  "session_id": "operations-review",
  "query": "What is the standard base warranty period for Product B?"
}
```

`request_id` 必填，最多 128 个字符。`session_id` 可选，最多 128 个字符。`query` 必填，最多 8,000 个字符。服务端会拒绝包含未知字段的请求。除请求 ID 外，响应还包含 `status`、`route`、`skill`、`answer`、`citations`、`error_code`、会话记忆相关状态，以及可选的、可安全公开的执行轨迹。即使 HTTP 请求成功，业务执行仍可能以不同状态结束。客户端应读取 `status` 和 `error_code` 判断结果。

公开演示要求访客 Cookie 有效，且请求的 HTTPS `Origin` 与配置值完全一致。本地模式仅对来自回环地址的请求解析身份。私有模式的默认身份解析器会拒绝执行请求，直到接入可信的身份适配器。接口层可能因身份验证或授权失败、超过配额或请求体大小上限、运行时不可用或执行超时而返回错误。

接口的准确约定见 [HTTP 数据模型](src/decision_agent/api/models.py)、[执行路由](src/decision_agent/api/routes.py)、[应用与健康探针](src/decision_agent/api/app.py) 和 [公开演示的安全边界](docs/deployment/P1_PUBLIC_DEMO.md)。

<a id="interactive-web-analytics-workbench"></a>

## 交互式 Web 分析工作台

<div align="center">
  <img src="docs/assets/demo-ui.png" alt="NexusAgent Web 分析工作台" width="920" />
  <p align="center"><em>工作台支持在授权范围内进行多轮对话，并展示路由、执行状态、引用依据和请求在各阶段的运行情况。</em></p>
</div>

在同一界面中，你可以查询政策、分析经营数据，也可以提出需要两类证据的问题。每次回答后都可以查看引用和执行轨迹，继续当前会话或将其重置。在公开演示中，每位访客都有独立身份。界面会明确提示历史记录可能过期，也可能在服务重启后消失。FastAPI 直接提供网页，无需另行托管前端。

| 工作台功能 | 可以做什么 |
| :--- | :--- |
| 多轮交互 | 在当前授权范围内继续对话，或重置会话。 |
| 路由与执行状态 | 查看请求经过哪条路径、执行是否完成。 |
| 答案引用 | 查看回答随附的证据引用。 |
| 请求轨迹 | 查看可安全公开的各阶段状态和耗时。 |
| 会话提示 | 了解临时历史记录的保留限制。 |

界面资源、启动器行为和配置步骤见 [工作台目录指南](src/decision_agent/web/README.md) 和 [本地演示指南](docs/LOCAL_DEMO.md)。

<a id="retrieval-benchmark-v2-results"></a>

## 检索基准 v2 评测结果

这套固定的基准包含 **200 个合成企业场景**，覆盖 **12 篇长篇政策文档**。其中 **160 道题可回答，40 道题无法回答**。下表各项排名指标的分母均为 160 道可回答问题。

| 指标 | RRF 基线（稠密向量检索 + 稀疏关键词检索） | BGE 交叉编码器重排后 | 提升幅度 |
| :--- | :---: | :---: | :---: |
| **子块首位命中率（Child Hit@1）** | 85.62% · 137/160 | **96.25% · 154/160** | **+10.63 个百分点** |
| **子块前五名命中率（Child Hit@5）** | 100.00% · 160/160 | **100.00% · 160/160** | 两种方法均覆盖全部可回答问题 |
| **前五名平均倒数排名（MRR@5）** | 91.69% · 146.7/160 | **98.12% · 157.0/160** | **+6.44 个百分点** |

无法回答的问题单独记录。可回答问题的 Hit@K 衡量正确片段是否进入前 K 名；衡量系统能否正确拒答需要另行评测。表中的百分点增幅先按未舍入的原始得分计算，最后再四舍五入。可离线核对[仓库保存的指标](artifacts/public-evaluation/retrieval-v2/metrics.json)和[评测方法](docs/EVALUATION.md)，无需下载模型或调用大语言模型。

<a id="engineering-rigor--ci-pipeline"></a>

## 工程验证与持续集成（CI）流水线

[上游 NexusAgent 的 P7 阶段 CI 记录](https://github.com/Akgithub2028/NexusAgent-Enterprise-Autonomous-Multi-Agent-Decision-Intelligence-Platform/actions/runs/37146027540)显示，**1,941 项单元测试**和 **323 项离线集成测试**全部通过，**28 项安全用例全部通过**。安全用例与单元测试有重叠，统计时不能相加。页面上的 CI 徽章链接到最近一次运行。

| 检查项 | 检查内容 |
| :--- | :--- |
| 代码与构建质量 | Ruff 代码检查与格式、依赖锁定、pip 依赖一致性、Compose 配置、固定的评测证据和 JavaScript 语法。 |
| 单元测试 | 状态机、SQL 抽象语法树（AST）校验、上下文预算、序列化、安全边界和云环境边界。 |
| 离线集成测试 | 使用结果可复现的测试替身模拟外部输入输出，验证工作流图和协议约定。 |
| 安全评测 | 核对已记录的租户与权限范围、受约束的 SQL 查询和发布边界用例。 |
| 密钥扫描 | 扫描仓库中可能泄露的密钥，仅对特定校验和设置例外。 |
| 依赖审计 | 在记录的审计条件下检查依赖项的已知漏洞。 |

离线测试和评测证据校验无需模型服务商密钥。安装依赖包、访问漏洞数据库、构建模型及发布到云端需要网络。Pydantic 在运行时校验数据结构，静态类型检查则需要专门的检查器。

<details>
<summary><strong>原版 README 保留的历史测试数量</strong></summary>

P0 之前的 README 记录了 **1,802 项单元测试**和 **235 项离线集成测试**。P0 审计后的基线分别为 **1,806 项**和 **235 项**。到 P6，经验证的数量达到 **1,930 项单元测试**和 **323 项离线集成测试**。P7 新增了 11 项发布用例。旧版项目介绍中的数字反映当时的状态，核实结果请以链接中的 CI 运行记录为准。

</details>

验证资料见 [CI 工作流](.github/workflows/ci.yml)、[自动化指南](.github/AUTOMATION.md)、[测试目录导览](tests/README.md)、[离线集成测试约定](tests/integration/README.md) 和 [固定的公开评测](artifacts/public-evaluation/README.md)。

<a id="local-quickstart"></a>

## 本地快速开始

<a id="a-evidence-verification-without-provider-keys"></a>

### A. 无需模型服务密钥，先验证评测记录

项目支持 **Python 3.11 及以上版本**。云端镜像面向 Linux amd64，使用 Python 3.11。首次安装依赖需要联网，安装完成后，评测校验脚本可以离线运行。

```bash
git clone https://github.com/tant66758-droid/after-sales-policy-order-agent.git
cd after-sales-policy-order-agent
python3 -m venv .venv
source .venv/bin/activate  # Windows PowerShell 中使用： .venv\Scripts\Activate.ps1
pip install -r requirements.lock
pip install -e . --no-deps
python scripts/verify_retrieval_evidence.py
python scripts/verify_retrieval_v2_evidence.py
```

运行 `pytest -q tests/unit` 可执行单元测试。运行 `pytest -q -m offline_integration` 可执行离线集成回归测试。依赖安装及运行检查受本机环境和已有缓存影响。

<a id="b-full-local-runtime-and-workbench"></a>

### B. 启动完整的本地服务和 Web 工作台

先完成 A 部分的安装，再配置本地基础设施和模型服务。[环境变量模板](.env.example)列出了各项配置。本机的实际值填写在已被 Git 忽略的 `.env` 文件中。

```bash
cp .env.example .env
# 在 .env 中填写兼容 OpenAI 接口的模型服务配置，以及本地基础设施的账号和密码。
docker compose up -d
# 等待 MySQL、Milvus、etcd 和 MinIO 全部进入健康状态，再继续。
python scripts/initialize_knowledge_corpus.py
python scripts/run_local_demo.py knowledge
python scripts/run_local_demo.py data
python scripts/run_local_demo.py mixed
python scripts/run_local_web_demo.py
```

打开[本地工作台](http://127.0.0.1:8000)，在同一个输入框里问政策、查经营数据，或结合库存和补货政策提问。模型按每次提问的内容选择路线。Compose 启动基础设施，Python 启动器提供本机网页和 API。分场景测试命令和订单查询示例见[本地运行指南](docs/zh-CN/LOCAL_DEMO.md)。

<a id="configuration-map"></a>

### 配置速查

| 配置类别 | 主要设置 | 详细说明 |
| :--- | :--- | :--- |
| 模型服务连接 | `DECISION_AGENT_LLM_BASE_URL`（服务地址）、`DECISION_AGENT_LLM_MODEL_NAME`（模型名）、API 密钥 | [配置说明](src/decision_agent/config/README.md)、[.env.example](.env.example) |
| 检索 | 模型名称及修订版本、512 维向量、Milvus 的 URI、数据库、集合及索引 | [混合 RAG](docs/HYBRID_RAG.md)、[检索接口约定](src/decision_agent/retrieval/README.md) |
| SQL / MCP | 只读账号、通过本地 TCP 或 Cloud SQL 套接字连接、等待时限 | [数据 Agent 与 MCP](docs/DATA_AGENT_AND_MCP.md) |
| 会话状态 | 记忆模式、有效期（TTL）、保留的对话轮数、token 预算和存储容量上限 | [会话记忆指南](src/decision_agent/memory/README.md) |
| 公开演示 | 允许的请求来源（Origin）、签名密钥、Cookie 有效期和请求准入限制 | [P1 公开演示边界](docs/deployment/P1_PUBLIC_DEMO.md) |
| 云端发布 | 密钥的数字版本号、不可变镜像、发布版本及语料版本的元数据 | [配置示例](deploy/cloud-run/release.config.example.json)、[P7 发布手册](docs/deployment/P7_RELEASE.md) |

本地运行支持兼容 OpenAI 接口的模型服务。仓库准备的云端方案使用 Groq 提供的 `openai/gpt-oss-20b`。运行所需凭据应保存在 Git 忽略的本地文件或 Secret Manager 中。GitHub 发布配置只保存不含密钥值的引用。

<a id="cloud-deployment"></a>

## 云部署

```mermaid
flowchart LR
    CI["GitHub CI 六项检查"] --> OIDC["受保护的发布流程 / OIDC 身份认证"]
    OIDC --> AR["Artifact Registry 中的不可变镜像"]
    AR --> JOB["Cloud Run 语料入库作业"]
    JOB --> V[(Zilliz / Milvus)]
    JOB --> RECEIPT["通过校验的发布元数据"]
    RECEIPT --> PREVIEW["受 IAM 权限控制的预览环境"]
    PREVIEW --> ACCEPT["在托管环境中验收并明确决定是否发布"]
    ACCEPT --> PROD["Cloud Run 上的 API 和工作台"]
    PROD --> V
    PROD --> SQL[(Cloud SQL MySQL)]
    PROD --> LLM["Groq 提供的 gpt-oss-20b"]
    SECRETS[Secret Manager] --> JOB
    SECRETS --> PROD
    PROD --> LOGS[Cloud Logging]

    classDef delivery fill:#6d28d9,stroke:#c4b5fd,color:#fff
    classDef compute fill:#0369a1,stroke:#7dd3fc,color:#fff
    classDef state fill:#b45309,stroke:#fcd34d,color:#fff
    classDef approval fill:#15803d,stroke:#86efac,color:#fff
    class CI,OIDC,AR delivery
    class JOB,PREVIEW,PROD compute
    class V,SQL,SECRETS state
    class RECEIPT,ACCEPT approval
```

部署配置面向 Google Cloud 项目 `nexus-agent-510512` 的 `us-west1` 区域，配套的 Zilliz 区域为 `gcp-us-west1`。镜像内置固定版本的 CPU 版 BGE 模型，以及与本地完全一致的语料。用于 Google Cloud 的 Terraform 配置和发布工具将关系型数据、向量数据与应用服务分开管理，按数字版本引用密钥，并为入库作业分配独立的写入身份。CI 使用短期 OIDC 凭据，按队列逐次执行发布。即使生产服务开放访问，独立的受限预览环境仍保持私有。

候选资源配置为 **2 个 vCPU、4 GiB 内存、每实例最多同时处理 2 个请求，最少和最多实例数均为 1**。项目负责人选择让一个实例常驻，实际表现尚待云端测量。运维规划暂将费用告警阈值设为**每月 50 美元**，具体金额受结算币种和计价规则影响。超过阈值仍可能继续产生费用。

P0–P3 已在本地验证。P4–P7 的代码和操作手册已就绪，托管环境仍待验收。项目有意将 `LIVE_ACCEPTANCE.json` 置于阻塞状态，并关闭自动发布。项目目前尚无通过验证的公开服务地址。

**部署参考**　[部署进度记录](docs/deployment/README.md) · [P7 发布操作手册](docs/deployment/P7_RELEASE.md) · [基础设施与运维指南](deploy/cloud-run/README.md) · [下次会话交接说明](docs/CODEX_HANDOFF.md)。

<a id="deployment-implementation-and-acceptance"></a>

### 部署实施与验收

| 阶段 | 已实现的功能与控制措施 | 验证记录与操作指南 |
| :--- | :--- | :--- |
| P0 | 审核仓库、建立基线、梳理实施计划 | [审核记录](docs/deployment/P0_AUDIT.md)、[实施计划](docs/deployment/IMPLEMENTATION_PLAN.md) |
| P1 | 固定公开演示的访问范围，识别访客身份，控制请求准入 | [公开演示的访问边界](docs/deployment/P1_PUBLIC_DEMO.md) |
| P2 | 云端启动器、强制写入标准输出的审计记录、容量受限的会话记忆 | [云端运行环境](docs/deployment/P2_CLOUD_RUNTIME.md) |
| P3–P4 | 可重复构建的 CPU 镜像、托管数据库和向量服务的适配器及基础设施 | [实施报告](docs/deployment/P3_P4_IMPLEMENTATION.md)、[运维指南](deploy/cloud-run/README.md) |
| P5 | 独立执行语料入库、对语料版本加锁、记录版本晋升回执 | [入库操作手册](docs/deployment/P5_INGESTION.md) |
| P6 | 限制修订版本的访问范围，提供探针和 HTTPS 测量工具 | [受限部署](docs/deployment/P6_RESTRICTED_DEPLOYMENT.md) |
| P7 | 针对指定提交核对 CI 结果、限制 OIDC 授权范围，支持候选版本发布、公开发布、回滚和暂停 | [发布操作手册](docs/deployment/P7_RELEASE.md)、[联合身份基础配置](deploy/github-oidc/README.md) |

[线上验收记录](docs/deployment/LIVE_ACCEPTANCE.json)列出了托管环境尚待通过的检查。要将候选版本公开发布，必须提供针对本次镜像的实际验证证据、受保护环境的审批和成功入库的回执。回滚会恢复已保存的版本流量分配和公开调用权限。暂停会撤销公开访问，并将流量切到拒绝所有请求的私有版本。[发布工作流](.github/workflows/release.yml)默认关闭，提交拉取请求（PR）不会触发部署。

<a id="repository-structure"></a>

## 仓库目录结构

```text
.github/workflows/         六项 CI 检查与默认关闭的 OIDC 发布工作流
deploy/                   云基础设施、联合身份配置和不含密钥的配置示例
src/decision_agent/        应用源码，各子目录的职责与入口见下表
datasets/                 合成企业样例数据与冻结的评测数据
docs/                     架构说明、各阶段验证记录、操作手册与配图
docker/                   基础设施初始化文件，含 MySQL 种子数据脚本
scripts/                  演示、验证、部署与发布命令
tests/                    单元测试、离线集成测试，以及按需启用的真实服务和端到端测试
```

### `demo` 怎样跑一次库存查询？

在项目根目录运行 `python scripts/run_local_demo.py data` 时，`data` 选中的是一套演示场景。下面可以直接跟着源码读。要在本机执行，先按[本地快速开始](#local-quickstart)配置模型和依赖服务。

1. **选题。** [命令行入口](scripts/run_local_demo.py)接收 `knowledge`、`data`、`mixed` 或 `orders`。[场景定义](src/decision_agent/demo/local.py)中的 `DEMO_SPECIFICATIONS` 为每个场景写好了问题。选 `data` 就问“截至 2026-06-30，哪些产品的库存低于安全库存？”。
2. **给这次请求配权限。** 同一文件里的 `build_demo_request` 把题目和演示身份组装成请求。`data` 可以只读查询产品、库存快照、供应商和采购订单。`knowledge` 可查模拟语料的 12 篇文档，`mixed` 可结合库存数据和补货政策分析风险，`orders` 按当前身份查询所属订单。
3. **执行并显示结果。** `run_demo` 创建已配置的运行时，调用 [`FormalRequestExecutor.execute`](src/decision_agent/application/executor.py)。后续由[数据工作流](src/decision_agent/workflows/data_agent.py)通过 MCP 获取数据。命令行脚本把返回的答案、引用和执行轨迹打印出来。启动时，`prepare_demo_settings` 还会开启受控工作流，将本次演示的审计日志写到仓库外。
4. **换成网页操作。** [网页启动脚本](scripts/run_local_web_demo.py)默认允许来自本机的请求走知识、数据和混合三条路线。用户输入问题，模型判断路线，后端核对权限。启动时显式传入单个场景可测试该场景的权限。[网页身份和权限](src/decision_agent/demo/web.py) · [页面源码](src/decision_agent/web/index.html)

### `src/decision_agent` 子目录逐项说明

以下按编辑器中的字母顺序排列。每行都给了一个可以直接打开的源码入口。

| 目录 | 负责什么 | 从哪里读起 |
| :--- | :--- | :--- |
| `agent_workflow/` | 控制多步骤任务怎样执行。库存混合场景在这里生成计划、逐步执行，再由审核器决定是否接受结果。 | [workflow.py](src/decision_agent/agent_workflow/workflow.py) |
| `agents/` | 实现工作流中的单个判断或生成步骤，例如规划 SQL、选择证据、判断现有条款够不够回答。 | [answerability_reviewer.py](src/decision_agent/agents/answerability_reviewer.py) |
| `api/` | 接收 HTTP 请求、解析身份、校验请求字段，然后把请求交给应用执行器。 | [routes.py](src/decision_agent/api/routes.py) |
| `application/` | 组装模型、检索和数据服务，管理它们的生命周期。执行器接收统一请求，组织执行并返回结果。 | [executor.py](src/decision_agent/application/executor.py) |
| `config/` | 从环境变量和 `.env` 读取模型、数据库、Milvus、会话等设置，检查配置值。 | [settings.py](src/decision_agent/config/settings.py) |
| `context/` | 决定本次请求可以带哪些上下文，在 token 预算内组织会话历史。 | [manager.py](src/decision_agent/context/manager.py) |
| `coordination/` | 根据路由结果检查权限，选择并分派相应的业务技能。 | [coordinator.py](src/decision_agent/coordination/coordinator.py) |
| `data/` | 提供业务口径，校验 SQL 和访问范围，用只读连接执行查询并限制结果大小。 | [safe_query_service.py](src/decision_agent/data/safe_query_service.py) |
| `data_agent/` | 定义 `DataEvidence`，规定查询结果怎样表示成可引用的数据证据。数据查询的各个执行步骤见 `workflows/data_agent.py`。 | [models.py](src/decision_agent/data_agent/models.py) |
| `demo/` | 为命令行和网页准备本地演示场景、身份和权限，再接入正式执行器。三个固定示例的题目都能在这里找到。 | [local.py](src/decision_agent/demo/local.py) |
| `domain/` | 定义多个模块共用的数据类型，如文档父块、子块、任务、证据和审核结果。 | [models.py](src/decision_agent/domain/models.py) |
| `evaluation/` | 读取评测集，计算检索排名等指标，并生成评测结果。想知道 Hit@1 怎么算，可以从这里读。 | [retrieval_metrics.py](src/decision_agent/evaluation/retrieval_metrics.py) |
| `infrastructure/` | 保留的兼容命名空间。要找实际的 Milvus 连接实现，看 `retrieval/milvus_store.py`。 | [__init__.py](src/decision_agent/infrastructure/__init__.py) |
| `ingestion/` | 把原始文档解析并按条款切成父块和子块，也包含独立的云端语料入库任务。 | [clause_aware_chunking.py](src/decision_agent/ingestion/clause_aware_chunking.py) |
| `mcp/` | 保留的兼容命名空间。实际协议通信分别在 `mcp_client/` 和 `mcp_server/`。 | [__init__.py](src/decision_agent/mcp/__init__.py) |
| `mcp_client/` | 应用内的 MCP 客户端。它通过标准输入输出向服务端请求表结构、业务口径和只读查询结果。 | [enterprise_data_client.py](src/decision_agent/mcp_client/enterprise_data_client.py) |
| `mcp_server/` | 提供 MCP 数据工具，接收客户端请求，把查询交给 `data/` 校验和执行。 | [enterprise_data_server.py](src/decision_agent/mcp_server/enterprise_data_server.py) |
| `memory/` | 保存和读取跨轮次的会话记录、管理过期和摘要，提供内存与 Redis 存储实现。 | [in_memory.py](src/decision_agent/memory/in_memory.py) |
| `observability/` | 记录请求各阶段的状态和耗时，生成可随响应返回的执行轨迹摘要。 | [summary.py](src/decision_agent/observability/summary.py) |
| `providers/` | 构造兼容 OpenAI 接口的聊天请求载荷，解析模型响应，并识别输出截断等异常。 | [openai_compatible.py](src/decision_agent/providers/openai_compatible.py) |
| `retrieval/` | 问题到来后，用关键词和向量找候选片段、融合排名、重排，再取回父块补足上下文。 | [pipeline.py](src/decision_agent/retrieval/pipeline.py) |
| `routing/` | 根据问题判断应走知识、数据或混合路径，输出供协调器使用的路由结果。 | [request_router.py](src/decision_agent/routing/request_router.py) |
| `security/` | 定义访问范围和授权规则，控制模型服务调用，并对关键操作记录审计事件。 | [policy.py](src/decision_agent/security/policy.py) |
| `skills/` | 把工具和工作流组织成可分派的业务能力，例如企业知识问答、经营数据分析、库存风险诊断。 | [inventory_risk_diagnosis.py](src/decision_agent/skills/inventory_risk_diagnosis.py) |
| `tool_calling/` | 处理模型发出的原生工具调用，校验并执行调用。这里也把知识和数据工作流包装成可调用的工具。 | [runtime.py](src/decision_agent/tool_calling/runtime.py) |
| `tools/` | 保留的兼容命名空间。要看 `run_data_agent` 等高层工具如何包装，读 `tool_calling/tools.py`。 | [__init__.py](src/decision_agent/tools/__init__.py) |
| `web/` | 工作台的 HTML、CSS 和 JavaScript。浏览器用这些文件显示输入框、回答、引用和执行轨迹。 | [index.html](src/decision_agent/web/index.html) |
| `workflows/` | 实现知识问答和数据查询各自的 LangGraph 执行图。例如数据查询图按步骤取表结构、规划查询并组织回答。 | [data_agent.py](src/decision_agent/workflows/data_agent.py) |

包根目录还有两个启动入口。[`main.py`](src/decision_agent/main.py) 创建供 ASGI 服务器加载的应用，[`cloud.py`](src/decision_agent/cloud.py) 负责按容器端口启动 Uvicorn。

<a id="documentation-map"></a>

## 文档导航

| 文档 | 可查阅的内容 |
| :--- | :--- |
| [系统架构](docs/ARCHITECTURE.md) | 组件关系、生命周期和请求执行路径。 |
| [Agent 工作流](docs/AGENT_WORKFLOW.md) | 路由器、规划器、技能、工具和审核器各自遵循的接口约定。 |
| [混合 RAG](docs/HYBRID_RAG.md) | 向量检索、词项检索、RRF 排名融合、重排，以及从子块找回父段。 |
| [数据 Agent 与 MCP](docs/DATA_AGENT_AND_MCP.md) | SQL 规划、带校验的 MCP 工具和 MySQL 权限。 |
| [安全边界](docs/SECURITY_BOUNDARIES.md) | 谁决定访问范围、如何管控模型服务调用，以及如何审计结果的放行。 |
| [评测](docs/EVALUATION.md) | 已冻结的指标、指标计算所用的分母及验证命令。 |
| [本地演示](docs/LOCAL_DEMO.md) | 安装步骤和工作台运行命令。 |
| [工程决策](docs/ENGINEERING_DECISIONS.md) | 设计取舍和推迟实现的功能。 |
| [部署进度记录](docs/deployment/README.md) | P0–P7 各阶段的实施状态和托管环境验收进度。 |
| [发布自动化](.github/AUTOMATION.md) | CI 的职责、OIDC 发布控制措施和工作流入口。 |
| [会话交接说明](docs/CODEX_HANDOFF.md) | 已验证的状态、后续仍须遵循的接口约定，以及待完成事项。 |
| [目录索引](docs/deployment/DIRECTORY_INDEX.md) | 持续维护的目录说明及对应的源码指纹。 |

<a id="license"></a>

## 许可证

本项目采用 **Apache 2.0** 许可证，详见 [LICENSE](LICENSE)。随包提供的 BGE 模型保留上游 MIT 许可声明，发布清单记录了模型的固定修订版本。
