# NexusAgent 学习路线｜从第一次读代码到独立演示

学习起点是本地克隆的 `main@dbd2555`。按每天 60–90 分钟、28 个学习日安排。第 1 天约 30 分钟。遇到安装、模型下载或个人开发超时，可以把一天拆开，按当天验收物继续。每次学完留三行笔记：我解决了什么问题、证据在哪、下一步还缺什么。

## 第 1 天，从一张订单开始

客户问：“订单 SO-2026-0603 现在还能申请七天退货吗？”

1. 用 5 分钟读 [README 的业务问题](../../README.zh-CN.md#the-problem-nexusagent-solves)。NexusAgent 面向企业员工，把制度条款和经营数据放进同一条问答流程。仓库提供合成政策和业务数据。
2. 用 10 分钟在 [销售订单种子数据](../../docker/mysql/init/02-seed.sql) 搜 `SO-2026-0603`。在 [表结构](../../docker/mysql/init/01-schema.sql) 找 `sales_orders`，给刚读到的值标上字段名。
3. 用 10 分钟在 [退换修规范](../../datasets/enterprise_kb/m2c1/documents/DOC-CS-002_return_repair_operations.md) 找 `CS-RETURN-UNOPENED-7D` 和 `CS-RETURN-EXCLUSIONS`。写出七天从哪天算、以哪个动作判断是否按时、哪些情况排除。
4. 合上文件，用 3 句话回答客户，并分别标出订单里的事实、政策依据、还要问客户什么。

**自查答案**　样例订单状态为 `shipped`，2026-06-18 是下单日期。仓库政策对原包装完整、未拆封的标准商品，以签收日起七个自然日内提交申请为条件，逾期送达仓库仍要看提交记录及到货验收。订单表缺签收日期；还需核对申请时间、包装及排除情形。当前能确认发货状态，可以给出条款并追问材料。这个案例是未来个人扩展的设计题。原版固定的 Mixed 演示做库存风险诊断。

## 项目地图

| 路线 | 固定 CLI 演示问什么 | 答案依据 |
|---|---|---|
| Knowledge 知识问答 | 华衡智能科技的业务定位和演示范围是什么？ | 在限定文档内找原文，答案引用文档证据，如 [E1] |
| Data 经营数据 | 样例数据截至 2026-06-30，哪些产品低于安全库存？ | 先查授权表结构及业务口径，再生成只读 SQL；答案引用查询证据，如 [D1] |
| Mixed 综合判断 | 结合库存与 DOC-INV-001 补货政策，建议采取哪些行动？ | 同时引用数据与制度，对证据是否支持建议做复核 |

Web 页面通过 FastAPI 进入执行器；CLI 直接把预设请求交给同一执行器。服务端控制可用的场景、文档和表。路由决定任务类型，Skill 组织一段业务流程，Tool 执行一次具体操作，Reviewer 检查证据和引用。读 [三个演示的源码](../../src/decision_agent/demo/local.py)、[执行器](../../src/decision_agent/application/executor.py) 和 [工作流说明](../../docs/AGENT_WORKFLOW.md)。

### 技术栈与依赖

| 部分 | 本仓库的选择 | 先理解的问题 |
|---|---|---|
| Python 服务与界面 | Python ≥3.11、FastAPI、Uvicorn、Pydantic v2、pydantic-settings、仓库自带 HTML/JS | 谁接收请求？不完整的配置与结构化输出在哪里校验？ |
| Agent 编排与模型 | LangGraph、LangChain Core、兼容 OpenAI 接口的模型服务 | 哪个节点决定调用工具，哪个节点复核结果？ |
| 知识入库与检索 | sentence-transformers、BGE 中文向量模型、Milvus、BM25、RRF、BGE reranker | BM25 按词找，向量按语义找，RRF 合并排名；重排后用命中子块找回父段上下文。 |
| 数据与工具 | MCP Python SDK 1.28.1（stdio）、SQLGlot、SQLAlchemy、PyMySQL、MySQL 8.4.4 | MCP 提供授权结构、业务定义及查询工具；SQLGlot 检查 SQL 结构，数据库用只读账号执行。 |
| 会话与可观测性 | 默认关闭记忆，可选进程内存或 Redis；请求 ID、分阶段 trace、审计记录 | 一次调用经过哪里？同一会话与新会话有什么不同？ |
| 工程与部署 | pytest、Ruff、Docker Compose、GitHub Actions；另有 Cloud Run 等部署配置 | 区分本地测试、真实服务联调与云部署验收。 |

[pyproject.toml](../../pyproject.toml) 列出包的直接依赖、允许版本范围和开发工具；[requirements.lock](../../requirements.lock) 固定本提交实际选用的直接与间接包版本。MySQL、Milvus 等服务的镜像版本见 [docker-compose.yml](../../docker-compose.yml)。Redis 客户端随包安装；只有选择 Redis 会话模式才需单独准备 Redis 服务。BM25、RRF 在仓库的 retrieval 模块内实现。

## 每天做什么

下列短路径均相对于克隆的仓库根目录。命令集中在后面的 Windows 配置页。可把验收物放在自己的学习笔记或个人开发分支中。

### 第 1 周 · 认识业务，跑通一个离线测试

| 天 | 动手任务 | 学完能拿出来的东西 |
|---|---|---|
| 1 | 按开头步骤查订单、读条款。 | 一条有依据的答复和一份缺失信息清单。 |
| 2 | 在 `src/decision_agent/demo/local.py` 找三个固定问题，为每题写下要读的文档、表和 Skill。 | 一张三行表，解释“查库存”和“建议补货”多了哪一步。 |
| 3 | 读 `pyproject.toml` 与 `requirements.lock`，按配置 A 用 uv 创建项目 `.venv`、安装 Python 依赖并运行切块单测。 | 保存解释器路径、Python 版本、实际命令和 pytest 的通过数或首个错误。 |
| 4 | 跟 `scripts/run_local_demo.py` → `demo/local.py` → `application/executor.py`，再找 `api/routes.py` 的 HTTP 入口。 | 一张请求流向图，能指出 CLI 和网页共用哪段代码。 |
| 5 | 在 `datasets/enterprise_operations/v1/questions.json` 找 `ops-v1-q02`，回到种子 SQL 核对 P100。 | 写出“每款产品取最新快照、在手库存 < 安全库存”；解释 40 与 50 分别是什么。 |
| 6 | 对照 `.env.example` 和 Compose，把模型、数据库、向量库、会话、审计各项配置按用途分组。 | 能说清启动容器后，谁提供 Python 应用、谁提供大模型。 |
| 7 | 不看 README，用两分钟从库存问题讲到带引用的建议。 | 一段口述，包含用户、输入、证据、输出，以及一个应该追问的例子。 |

### 第 2 周 · 追踪一条政策如何变成引用

| 天 | 动手任务 | 学完能拿出来的东西 |
|---|---|---|
| 8 | 对照售后原文与 `datasets/enterprise_kb/m2c1/generated/` 下的子块和父块，找同一条款。 | 画出条款、子块、父块的关系，指出断章取义会漏掉什么。 |
| 9 | 读 `retrieval/bm25.py` 和 `tests/unit/retrieval/test_bm25.py`，比较条款编号、商品名和同义表达。 | 两道适合关键词匹配的问题，以及一道词面不同的改写。 |
| 10 | 读 `retrieval/dense.py`、`embeddings.py` 和 [Hybrid RAG 说明](../../docs/HYBRID_RAG.md)。 | 自己画出入库与提问两条路径，标出哪一步调用向量模型、哪一步查 Milvus。 |
| 11 | 用两份各含 3 个候选的排名演算 RRF，再跑 `tests/unit/retrieval/test_fusion.py`。 | 一张融合前后排名表，能解释为什么两路都找到的条款值得保留。 |
| 12 | 看 `retrieval/reranking.py` 与 `parent_expansion.py`，对照一条记录的重排前后名次。 | 说明“把候选排准”和“给模型足够上下文”分别解决哪个错误。 |
| 13 | 跑 `tests/unit/workflows/test_knowledge_qa.py` 和 `tests/unit/agents/test_answerability_reviewer.py`，挑一条证据不足的分支。 | 一组“可以回答／应补材料”样例，并说明引用要指向什么证据。 |
| 14 | 按配置 C 复算保存的 v2 排名；从失败样例中选一条手工查排名与原文。 | 写出指标分母、一个失败原因、一个改进假设。 |

### 第 3 周 · 查询数据，跑完整链路

| 天 | 动手任务 | 学完能拿出来的东西 |
|---|---|---|
| 15 | 结合 `01-schema.sql`、`02-seed.sql` 写一条按订单号查状态的只读查询，用第 1 天的记录核对结果。 | 查询语句、字段含义和一行预期结果。 |
| 16 | 读 [Data Agent 与 MCP](../../docs/DATA_AGENT_AND_MCP.md)，跟一遍查授权结构、取业务定义、执行查询。 | 一张时序图，标出模型生成 SQL、服务端校验、数据库执行的位置。 |
| 17 | 跑 `tests/unit/data/test_sql_guard.py`，选一条允许读取与一条因不在授权范围而被拒的现有用例。 | 解释 SQL 语法正确时，系统还会检查什么。 |
| 18 | 跑 `tests/integration/agent_workflow/test_offline_controlled_inventory_runtime.py`。 | 画出 Mixed 怎样汇合两类证据；注明哪些外部服务由测试替身提供。 |
| 19 | 按配置 B 启动本地基础设施、初始化语料，跑 Knowledge、Data 两个 CLI 示例。 | 每条保留 route、skill、引用、耗时；按第 5 天的标准答案核对库存。 |
| 20 | 跑 Mixed CLI 及 Web 工作台，从一次执行中找出支持同一条建议的 [D…] 和 [E…]，用 request_id 对照 trace。 | 一次可复演示与一份带出处的建议。尚无模型服务时先保留第 18 天的离线证据，真实演示留待补跑。 |
| 21 | 读 `memory/README.md`、会话测试、CI 工作流和部署状态记录。 | 一页运行说明，写清记忆模式、自己实跑的环境、云端仍需的验收。 |

### 第 4 周 · 做出能写进简历的个人改动

| 天 | 动手任务 | 学完能拿出来的东西 |
|---|---|---|
| 22 | 在个人分支限定需求为“按订单号查询事实，结合政策给退货初判或请求补资料”。确定输入、输出和合成数据范围。 | 一页规格，包含成功、缺签收信息、订单不存在三个例子。 |
| 23 | 设计合成签收/申请时间、包装、定制和激活字段或显式用户输入，区分事实来源。 | 一张字段表和两笔对照订单；记录“七日”边界口径与依据。 |
| 24 | 接通按单号的只读查询，给新场景授予确需的表、字段与文档范围，沿用原有库存场景。 | 新场景的订单数据证据，以及未知订单的处理结果。 |
| 25 | 让新场景检索 DOC-CS-002 并组合判断，追问缺失材料，答案同时给出订单依据与政策引用。 | 同一订单资料不全／已补齐的两次输出，以及对应改动。 |
| 26 | 自建验收集，至少覆盖窗内、边界、超期、包装异常、软件已激活、缺签收日期、查无订单；区分业务判断正确与引用正确。 | 每题记录输入、预期、实际和是否通过；保留至少一个失败或曾失败的样例。 |
| 27 | 修一个具体失败，在同一批用例、同一运行条件下重测，补跑相关原有测试。 | 改动前后的通过数/总数、回归结果、提交号，以及尚存局限。 |
| 28 | 做 3 分钟演示，再写简历。准备回答“为何需要两种证据”“订单缺字段时怎么处理”“你独立改了哪里”。 | 演示命令、结果截图或文本、个人提交与 2–3 条能举证的项目经历。 |

## Windows 配置页

以下步骤在 Windows PowerShell 中执行。本机已检测到 uv 0.13.8 和由 uv 管理的 Python 3.11.18。仓库的锁文件也是用 Python 3.11 生成的。

### A · 第 3 天：用 uv 隔离项目依赖，跑离线切块单测

**今天配到 Python 开发环境这一层。** 仓库根目录的 `.venv` 供单元测试、开发和后面的真实 Demo 共用。`pyproject.toml` 声明程序及开发工具所需的依赖范围，`requirements.lock` 固定具体版本，并包含 pytest、Ruff 等开发工具。锁文件里的 PyMySQL 和 pymilvus 是 Python 客户端，数据库服务在配置 B 中单独启动。

**① 进入已克隆的仓库，首次创建项目虚拟环境。**

```powershell
# 从克隆后的 after-sales-policy-order-agent 仓库根目录执行
uv venv --python 3.11 .venv
$projectPython = '.\.venv\Scripts\python.exe'
& $projectPython -c "import sys; print(sys.version.split()[0]); print(sys.executable)"
```

第二行只在首次创建时运行。验收看两行输出：第一行应为 3.11.x，第二行路径应落在当前仓库的 `.venv\Scripts\python.exe`。以后重新打开 PowerShell，在仓库根目录重新给 `$projectPython` 赋值即可。

**② 把依赖和本项目装进同一个虚拟环境。** 逐条执行，上一条成功后再继续。

```powershell
uv pip install --python $projectPython -r requirements.lock
uv pip install --python $projectPython --no-deps -e .
uv pip check --python $projectPython
```

第一条按仓库锁文件安装 Python 依赖，首次下载可能较久，其中包含 PyTorch。第二条以可编辑模式安装当前源码包，修改 `src/` 后可以直接重跑测试。`--no-deps` 表示这一步复用刚装好的依赖。最后一条检查已安装包的依赖关系。各条命令显式指向项目解释器，无需激活环境或创建 `uv.lock`。

**③ 用项目的解释器执行切块测试。**

```powershell
& $projectPython -m pytest -q tests/unit/ingestion/test_clause_aware_chunking.py
```

该测试检查父块、子块是否保留条款边界，以及切块后能否按位置还原原文。学习记录保存 Python 版本、解释器路径、运行命令和 pytest 最后一行；如果安装或测试失败，记录出错命令和第一个错误。README 截图里的两个 `verify_retrieval*_evidence.py` 用来复核已保存的检索评测记录，第 3 天以这里的切块测试为验收。

第 19–20 天沿用这一个 `.venv`，再按 B 部分配置模型密钥、启动 Docker 中的 MySQL / Milvus 等服务并初始化知识库。

**第 3 天本机验收记录**

| 检查 | 实测结果 |
|---|---|
| 项目解释器 | 仓库的 `.venv\Scripts\python.exe`，CPython 3.11.18 |
| 依赖一致性 | `uv pip check --python .\.venv\Scripts\python.exe` 检查 126 个包，全部兼容 |
| PyTorch | 按锁文件补装 `torch==2.13.0`，实际导入为 `2.13.0+cpu`，CPU 张量运算成功 |
| 切块单测 | `.\.venv\Scripts\python.exe -m pytest -q tests/unit/ingestion/test_clause_aware_chunking.py` → `12 passed in 0.44s` |

这次安装遇到两个问题。首次依赖检查报告缺少 torch，按锁文件单独补装即可。uv 缓存在 C 盘，虚拟环境在 E 盘，跨盘时 uv 会改用复制。补装命令可显式指定复制模式：`uv pip install --link-mode=copy --python .\.venv\Scripts\python.exe "torch==2.13.0"`。

另一次报错发生在 Python 启动时：Python 3.11 按本机 GBK 编码读取可编辑安装的 `.pth` 文件，无法解码其中用 UTF-8 写入的中文绝对路径。本次把 `.venv\Lib\site-packages\_editable_impl_enterprise_decision_agent.pth` 的路径改为 ASCII 相对路径 `..\..\..\src`，并验证 `import decision_agent` 仍指向仓库源码。以后重新执行 `-e .` 安装可能重新生成这个文件，如出现同样的 GBK 错误，可复查该路径。

### B · 配置真实模型与本地服务

1. 首次建配置，在仓库根目录执行 `if (!(Test-Path .env)) { Copy-Item .env.example .env }`。在本机编辑这个文件，密钥只保存在本地。
2. 填写 `DECISION_AGENT_LLM_BASE_URL`、`DECISION_AGENT_LLM_MODEL_NAME`、`DECISION_AGENT_LLM_API_KEY`。使用兼容接口、支持原生工具调用及所需结构化输出的模型。真实请求会使用该服务的额度。
3. 为 `MYSQL_ROOT_PASSWORD` 和 `DECISION_AGENT_DB_READONLY_PASSWORD` 填入两个本地密码。应用使用只读账号。保留示例里的本地 Milvus 地址、数据目录及库外审计路径；起步时保留默认记忆模式 `disabled`。等到会话练习再选 `in_memory`。
4. 启动 Docker Desktop 的 Linux 引擎。逐步运行以下命令，到 `docker compose ps` 时，等 MySQL、Milvus、etcd、MinIO 全部健康再继续。

```powershell
docker compose config --quiet
docker compose up -d
docker compose ps
& .\.venv\Scripts\python.exe scripts/initialize_knowledge_corpus.py
& .\.venv\Scripts\python.exe scripts/run_local_demo.py knowledge
& .\.venv\Scripts\python.exe scripts/run_local_demo.py data
& .\.venv\Scripts\python.exe scripts/run_local_demo.py mixed
& .\.venv\Scripts\python.exe scripts/run_local_web_demo.py mixed
```

首次会拉取容器镜像，模型缓存为空时还需下载 BGE 权重。Python 脚本独立启动应用。浏览器打开 `http://127.0.0.1:8000`；Mixed 演示只授予库存场景所需资源。CLI 验收看 `status`、`route`、`skill`、`citations` 及其后的 Trace Summary。收工在 Web 终端按 Ctrl+C，再运行 `docker compose down`。

### C · Windows 上复算仓库的检索基线

本机 Git 会将部分文本检出为 CRLF，而清单校验按原始字节计算。直接运行 v2 校验会出现 `artifact_hashes=false`；已核对提交内 7 个文件与清单匹配，原始字节复验 15 项通过。可用临时目录提取这个提交的证据包，保留项目工作树。

```powershell
$evidenceDir = Join-Path $env:TEMP ('nexus-v2-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $evidenceDir | Out-Null
$evidenceZip = Join-Path $evidenceDir 'evidence.zip'
git -c core.autocrlf=false archive -o $evidenceZip HEAD artifacts/public-evaluation/retrieval-v2
Expand-Archive -LiteralPath $evidenceZip -DestinationPath $evidenceDir
& .\.venv\Scripts\python.exe scripts/verify_retrieval_v2_evidence.py --repository $evidenceDir
```

脚本用仓库保存的候选排名重新计算指标。200 道合成题里有 160 道可答；其中正确子块排第一的题数从 RRF 后的 137 道变成重排后的 154 道，后者的 Child Hit@1 为 96.25%。这描述的是检索名次。第 26 天应另外衡量自己售后答案的业务判断、引用和缺证据处理。详见 [评测说明](../../docs/EVALUATION.md) 和 [已提交的评测记录](../../artifacts/public-evaluation/retrieval-v2/README.md)。

## 简历如何落笔

下面是完成第 4 周后可填的结构。项目名可用“基于 NexusAgent 的售后政策与订单查询助手｜个人项目”，日期填自己实际投入的时间。

- **项目描述**　基于开源 NexusAgent，为售后人员提供按单号查询与政策初判。给出订单事实、适用条款和还需补充的材料。
- **项目难点**　订单记录提供下单与发货状态，退货窗口需要签收和申请时间。说明你如何补齐或追问字段、处理排除条件和边界日期。
- **个人职责**　“在既有检索和只读查询能力上，我实现了〔具体入口/模块〕，为〔具体场景〕补充了〔数据、授权与测试〕。”选择你亲自实现并可以指到提交的部分。
- **验证结果**　“在我编制的〔N〕道合成用例中，修复〔失败原因〕后，〔指标〕从〔a/N〕变为〔b/N〕。”保留命令、测试版本、分母与失败记录。可用一例改前改后的真实表现替代百分比。

**最后自测**　随机抽一笔订单，能演示查询、解释证据来源、展示缺信息时的处理，再从简历中的一句话定位到自己的提交或测试结果。
