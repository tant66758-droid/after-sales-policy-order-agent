# Codex 工程交接记录

[中文文档目录](README.md) · [英文原文](../CODEX_HANDOFF.md)

**用途**　接手部署时，用这份记录核对各阶段交付了什么、哪些检查有实际结果，以及哪些事项还要在托管云环境验收。

原文更新于 2026-10-04（P7 阶段），以 P6 提交 `f581fd0e14349e93cb54d34aaf816d427eb7e270` 为基础。阶段最终提交可查 Git 记录。文中的授权、账号、成本和验证结果都属于当时的交接记录。

## 目标与各阶段状态

将已有的多 Agent 后端（基于证据生成回答）和网页工作台打包在同一个 CPU 容器，部署到 Cloud Run。Cloud SQL 托管 MySQL 中的合成业务数据，Zilliz 保存向量。版本化的语料导入独立于在线服务，两端分别使用限定权限的凭据。运行状态写入云日志，持续部署最终使用 OIDC 联合身份认证。

| 阶段 | 截至交接时的状态 |
| --- | --- |
| P0 至 P3 | P0 审计与文档、P1 公开 Demo 隔离与请求准入、P2 云运行时／审计／会话记忆、P3 可复现镜像，均已实现并验证。 |
| P4 | 已实现适配器和 Terraform，通过了 Zilliz 实测及本地 Unix 套接字、SQL 权限检查。因计费设置受阻，负责人明确授权使用占位配置。实际创建 Google Cloud 资源、验收 Cloud SQL、分离向量库读取凭据，仍待完成。 |
| P5 | 语料导入与发布晋级已实现。首次运行和再次运行的托管作业仍待验证。 |
| P6 | 限制访问的部署和测量工具已实现。托管服务部署与测量仍受阻。 |
| P7 | 持续部署、OIDC 和公开发布流程已实现。真实云端发布仍受阻。 |

按调整后的范围，P3/P4 的实现已经完成。部署整体验收仍须通过延期的各项托管环境检查。[阶段计划](../deployment/IMPLEMENTATION_PLAN.md) · [P1](../deployment/P1_PUBLIC_DEMO.md) · [P2](../deployment/P2_CLOUD_RUNTIME.md) · [P3/P4 实施报告](../deployment/P3_P4_IMPLEMENTATION.md) · [P3/P4 验证记录](../deployment/P3_P4_VALIDATION.json) · [部署操作手册](../../deploy/cloud-run/README.md)

## 原工作副本与当时的授权

原工作目录为 `/media/aayaann-kausar/New Volume1/Project Enhancements-Deployements` 下的 `NexusAgent-Enterprise-Autonomous-Multi-Agent-Decision-Intelligence-Platform` 仓库。原交接要求显式指定工作目录，只在该工作区内操作，并保留无关文件和工作区外文件。

当时使用 `main` 分支。用户当时授权提交、推送、实现 P7，以及完整更新 README 和文档。P0/P1/P2 的历史提交可查先前证据和 Git。当时已有可用的 `gh` 认证，命令无需携带个人访问令牌（PAT）。交接者未找到适用的 `AGENTS.md`，当次工作也未要求子 Agent 协作。

交接约定要求凭据留在版本库外。负责人创建的 Zilliz 凭据文件同时受本地忽略规则和 `.gitignore` 保护。忽略项还包括 `.cache`、`.tmp-*`、Terraform 的状态／计划／输入文件，以及云 CLI 配置。提供的 Groq 凭据也须保存在文档和 Git 之外。

## 架构与接口约定

- **请求执行。** FastAPI 直接提供 `/` 与 `/assets`。应用通过生命周期钩子和 `AsyncExitStack` 创建带授权范围的请求执行器、会话记忆，以及 LangGraph 的知识、数据和混合工作流。执行后由审核组件检查，返回带引用的回答。安装在环境中的内部 MCP 模块通过标准输入输出通信，负责受控访问 MySQL。子进程的标准输出专用于协议，诊断信息写标准错误。`/health` 检查进程是否存活，`/ready` 检查启动状态及已注册的依赖项；后者不持续探测远端服务。
- **知识检索。** CPU 上运行 BGE 向量模型，Milvus 执行向量检索，本地组件负责 BM25 关键词检索、RRF 排名融合与父块回取，再由 BGE 重排。语料有 12 篇文档、36 个父块、101 个子块，本地与远端 ID 必须逐一吻合。在线服务的 `initialize_reader()` 只校验已有的数据结构和索引，不创建或加载集合、建索引、插入更新或删除数据。导入作业单独初始化写入端。AUTOINDEX 的创建和检索参数均为空；本地 HNSW 使用 `M=16`、`efConstruction=200`、`ef=64`。两者均要求 512 维、COSINE 相似度，并沿用版本化元数据、数据结构和过滤条件的校验。
- **数据库。** 本地可通过 TCP 连接 MySQL，云端可使用通过校验的 `/cloudsql/project:region:instance` Unix 套接字。套接字优先于主机和端口，且须经 MCP 白名单显式传入。连接池大小为 2，溢出连接数为 0，申请连接、建立连接、读写都有等待上限；连接回收间隔为 1800 秒，会话时区为 `+08:00`。SQLGlot 校验、行数和单元格限制、资源释放机制继续生效。管理员单独导入种子数据。公开服务的 SQL 账号只持有四张批准表的 `SELECT` 权限，已通过独立驱动验证写入和范围外读取都会被拒绝。
- **公开访问。** 沿用 P1 固定的公开租户和授权。每位访客由独立、不可直接解读的签名 Cookie 标识，启用 `Secure`、`HttpOnly` 和 `SameSite=Strict`。执行请求需要提交 Cookie，且 HTTPS `Origin` 必须与配置完全相符。会话标签与已验证的租户、访客身份一同做哈希。私有模式默认拒绝，本地 Demo 仅接受回环地址请求。公开凭据和授权范围由服务端提供。进程级请求配额只能约束请求准入，无法设置模型供应商的支出硬上限。
- **审计与记忆。** P2 的云端标准输出审计是必需项。写入、刷新或响应放行失败时，系统拒绝放行。审计事件采用固定字段的 JSON，省略请求与回答正文，各进程独立形成审计链。写入并刷新标准输出不等于云端已持久化。原有本地文件链及校验锚点继续保留。会话记忆存放在内存中，最多容纳 1000 个会话，带有效期、轮次限制、去重和乐观并发冲突检查。系统不会为新访客挤掉仍有效的会话历史。界面提示重启或过期会丢失历史，Redis 留待后续阶段。

## P3/P4 涉及的文件与用途

| 文件或组件 | 用途和约定 |
| --- | --- |
| `Dockerfile`、`.dockerignore` | 构建 amd64 镜像，按摘要固定 Python 3.11.14／Bookworm，使用非 root 用户 UID 10001。镜像含 wheel、网页界面、不可变的语料与模型、P2 云启动器。构建上下文按允许清单排除密钥。 |
| `deploy/cloud-run/requirements-runtime.lock` | 锁定 94 个仅供运行时使用的 Linux CPython 3.11 wheel，记录哈希。CPU 版 Torch 使用直接下载地址。构建工具另有锁文件，其中 5 个工具也按哈希固定。 |
| `scripts/prepare_cloud_release.py` | 核验固定版本、采用 MIT 许可的快照，为所有资源计算哈希，生成发布清单及语料／集合的发布 ID。 |
| `src/decision_agent/release.py` | 在分配资源前校验清单、配置和哈希。镜像设置可选的 `release_manifest_path`，将检查接入运行时构建流程。 |
| 重排器、配置与工厂 | 支持缓存和仅从本地加载；始终禁用远程代码执行。 |
| 数据执行器、配置与 MCP 白名单 | 支持 Cloud SQL 套接字，限制网络传输和连接池的等待时间。 |
| Milvus 存储与工厂 | 支持 AUTOINDEX，显式管理在线只读端的初始化和使用。 |
| Terraform 主配置与 provider 锁 | 管理 Artifact Registry、在线服务与导入作业的独立身份、SQL 实例和数据库、逐个密钥的访问权限、SQL 客户端 IAM 及项目预算告警。此阶段的 Terraform 不含密钥值，也不负责创建 SQL 管理账号、公开服务、导入作业或持续部署。 |
| 管理和验证脚本、测试与记录 | 包括以管理员身份导入／核验 SQL 种子数据、使用临时资源检查托管向量库、定向回归测试，同时更新了目录说明、部署状态、验证记录和本交接文档。 |

镜像内置语料 ID 为 `m2c1_9e02a989eace4274`，集合名为 `nexus_m2c1_9e02a989eace4274`。换语料清单时，要同步更新 Docker 的 `ENV` 默认值。

| 模型 | 固定版本 |
| --- | --- |
| 嵌入模型 `BAAI/bge-small-zh-v1.5` | `7999e1d3359715c523056ef9478215996d62a620` |
| 重排模型 `BAAI/bge-reranker-base` | `2cfc18c9415c912f9d8155881c133215df768a70` |

两个模型的本地目录为 `/opt/release/models/{embedding,reranker}`。运行时禁用 Hugging Face 网络访问。加载和推理已使用 `asyncio.to_thread`，每个模型有各自的锁。

## 运维状态与具体待办

- 已确认 Google 项目为 `nexus-agent-510512`，区域为 `us-west1`，Zilliz 区域为 `gcp-us-west1`。端点记在受忽略规则保护的运行时示例中，集群为无服务器免费版。
- Groq 端点为 `https://api.groq.com/openai/v1`。经认证的模型列表请求返回 200，列表含所需的 `openai/gpt-oss-20b`。当时没有调用模型生成接口，也没有做端到端 Agent 调用。
- 负责人要求小额预算和 **1 个预热实例**。当时选定每月 50 美元作为预算告警目标，须按计费账户币种及定价折算；这不是支出硬上限。Cloud Run 的候选 P6 配置为最多 1 个实例、单实例并发 2、2 CPU、4 GiB 内存，尚无对应的云端基准测试结果。
- Google Cloud CLI 541.0.0 安装在 `.cache/cloud-sdk/google-cloud-sdk`。原工作区已完成账号登录和应用默认凭据（ADC）配置，凭据和配置位于 `.cache/cloud-sdk/config`，由 Git 忽略。Terraform 1.13.3 可执行文件位于同样被忽略的 `.tmp-p34/terraform`。
- 项目实查返回 `billingEnabled=false`，未关联计费账户。已登录账号可见的计费账户列表为空，未创建收费基础设施。负责人报告计费设置遇阻，授权使用占位配置做离线规划。

计费关联后，先复查计费状态、账户币种、预算和配额，确认成本，再应用经过验证的 Terraform。创建 SQL 资源，使用管理员账号装载种子数据，再通过 MCP 验证真实 Cloud SQL。按套餐能力建立限权的向量凭据，免费版的集群级 RBAC 需要实际确认。通过标准输入向 Secret Manager 装载密钥值，记录数值版本号。在线服务只能使用只读凭据。还需实测供应商是否拒绝向量修改操作，再用真实结果更新验证记录与交接文档。下一项工作是 P4 至 P7 的托管环境验收，P5 的实际作业执行与语料晋级同样依赖上述条件。

## 运行、复核命令与当时结果

以下为原交接记录中的 Linux 命令。第一条记录省略了当时使用的场景参数，当前本地 Demo 的命令及参数见[本地运行指南](LOCAL_DEMO.md)。

```bash
.venv/bin/python scripts/run_local_web_demo.py
.venv/bin/python -m decision_agent.cloud
docker build --platform linux/amd64 -t nexusagent:p34 .
docker run --rm --network none --read-only \
  --tmpfs /tmp:rw,noexec,nosuid,size=256m --memory 4g --cpus 2 \
  --workdir /tmp --entrypoint python nexusagent:p34 /opt/validate_cloud_image.py
```

云启动器需要真实配置、凭据和已建索引才能进入就绪状态。本地冒烟检查有意覆盖未配齐的情形：`/ready` 返回 503，界面、静态资源和 `/health` 返回 200，收到 SIGTERM 后退出码为 0。

断网环境中的镜像、模型和 MCP 冒烟检查耗时 20.202 秒，峰值常驻内存（RSS）为 1,295,292 KiB。使用纯 CPU 版 Torch 2.13.0，生成 512 维归一化向量，重排分数为有限数值。容器以 UID 10001 运行，镜像约 2.87 GB。Cloud Run 的启动时间和并发表现仍须另外实测。

227 项定向测试通过，配置、启动器与导入相关的另 90 项测试也通过。Ruff 静态检查及格式检查、锁文件一致性和 `pip check` 均通过，Terraform 的 `init`、`fmt`、`validate` 也通过。真实的本地套接字 MCP 预检和直接 `SELECT` 查询通过；MySQL 在独立测试中拒绝了 `UPDATE`、`DELETE`、`INSERT` 及范围外的 `SELECT`。真实 Zilliz 上的创建、插入、精确 ID、过滤和清理检查通过。删除操作的 RPC 可能在成功后仍返回超时，验证器须先确认资源确实已消失。原始日志存放在 Git 忽略的 `.tmp-p34` 中，新克隆的工作副本以仓库内提交的可移植验证记录为准。P2 的历史基线包括 1897 项单元测试、322 项离线测试、28 项安全用例，六个 CI 作业均通过。

原工作副本的云端命令如下。

```bash
export CLOUDSDK_CONFIG="$PWD/.cache/cloud-sdk/config"
export CLOUDSDK_PYTHON="$PWD/.venv/bin/python"
export GOOGLE_APPLICATION_CREDENTIALS="$CLOUDSDK_CONFIG/application_default_credentials.json"
.cache/cloud-sdk/google-cloud-sdk/bin/gcloud billing projects describe nexus-agent-510512
.tmp-p34/terraform -chdir=deploy/cloud-run validate
```

## 维护时须保留的约束

- 保留正式运行时的生命周期与回滚机制、私有模式默认拒绝策略、本地回环适配器，以及公开服务的固定授权、访客资源归属和 CSRF 防护。
- 保留审计失败时拒绝放行的约定。日志不包含请求和回答正文。MCP 继续使用白名单，标准输出仅传输协议数据。SQL 校验、结果限制及种子数据的业务日期均须保持一致。
- 使用已冻结的检索和评测资料。在线 API 启动时不触发数据导入或基础设施创建，公开服务所用的向量库和 SQL 凭据只获得原定权限。
- 保持模型版本、512 维归一化 COSINE 向量、数据结构与过滤校验，以及镜像、语料与集合的配套关系。
- 本地套接字测试只能记为本地证据。计费与资源部署的完成状态须有成功的托管环境检查佐证。截至此记录日期，尚无在线演示徽章或部署地址。

## P5 补充记录（2026-10-03）

`ingestion/cloud_job.py` 是一个须显式调用的已安装模块，单独作为作业运行。它复用正式导入流程和不可变的发布清单校验。作业使用 Cloud Storage 的 generation 为 0 的创建前置条件取得锁，多个作业执行实例依次写入。删除锁时校验具体的 generation，已停止的作业通过手动流程恢复，以免租约超时造成并发写入。集合与清单永久绑定，即使首次运行只完成了一部分，也会拒绝换用内容不同的清单。作业先检查精确 ID、规范字段与带过滤条件的混合检索样例，再做清理并写入不含业务正文的不可变回执。已发布版本再次运行时走只读模式，不执行 upsert。

Terraform 增加了私有、启用版本控制的 `project-nexus-releases` 元数据存储桶，仅向导入身份授予限定范围的对象访问权限。在线服务没有该存储桶的权限。现有模拟测试要求 Terraform 1.7 或更高版本。`scripts/prepare_corpus_promotion.py` 必须取得真实成功的作业执行记录，以及与摘要和清单相符的回执，输出仅为发布描述文件。受限修订版部署与流量切换归 P6 负责。P5 操作手册列出了作业命令、锁恢复、发布晋级和回滚步骤。P5 沿用了原有依赖及源语料。[P5 导入手册](../deployment/P5_INGESTION.md)

P5 需要重新构建镜像，留存的 `nexusagent:p34` 未包含新作业模块。托管执行、作业中断恢复和真实流量回滚当时均未实测。操作约束要求人工处置锁、为各集合保持原用途、结合真实成功记录与回执决定晋级，并保留供回滚使用的镜像、配置及集合。

P5 的 108 项定向测试与 Ruff 检查通过。Terraform 校验、两个模拟执行计划均通过。已确认安装后的 wheel 包含作业模块。真实云作业仍待运行。

仅修改代码的镜像可复用已验证语料，须经只读端复核并单独生成 `images/<SHA256(image-reference)>.json` 回执。原语料回执及配套回滚资源继续保留。发布晋级须取得与该镜像匹配的回执。

## P6 补充记录（2026-10-03）

API 的协作式执行总时限为 240 秒，可向下调整。超过时限时，执行流程以受控的 HTTP 504 响应、取消执行器任务并释放并发名额，传输层超时为 300 秒。模型调用在 `to_thread` 工作线程内持锁，取消请求不会让两个 CPU 调用重叠。已经开始执行的原生任务无法强行停止。供应商调用、SQL 校验、授权、审计、记忆及冻结测试数据继续沿用已有约定。

`scripts/deploy_restricted_revision.py` 默认输出计划。应用变更时重新校验计费、P5 执行和回执、私有 IAM、`p6` 标签的精确来源地址，以及之前固定的密钥版本。初始化只在私有服务尚不存在时创建默认拒绝所有访问的服务，以取得真实标签 URL。部署候选修订版会保存已有服务和 IAM 配置，避免覆盖备份，暂不切换流量。候选服务使用 4 个按数值版本固定的只读端密钥、在线服务身份和 SQL 套接字。资源配置为 2 CPU、4 GiB 内存、并发 2、最少／最多各 1 个实例，HTTP 超时 300 秒。启动和就绪探针访问 `/ready`，存活探针访问 `/health`。原工作区的 SDK 541 缺少就绪探针支持，托管部署前需升级该工作区的 SDK。

`scripts/measure_restricted_service.py` 检查 IAM、安全 Cookie、路由授权、M9 用例、会话记忆隔离、两个并发请求、错误 Origin 被拒绝的情况和健康接口延迟。报告包含小样本的 p50/p95，不记录业务正文。冷启动和内存另行测量。令牌文件与输出受 Git 忽略。认证后复查计费仍未启用，当时没有发起在线 LLM 请求，也没有创建 Cloud Run 资源。后续按 P6 手册逐项检查冷／热启动、内存、SQL 拒绝访问、重连、SIGTERM、重启及任务重叠、云审计，并实际执行回滚和暂停。P6 托管验收尚未完成。负责人已授权实现 P7，公开发布仍须通过所有验收项。[P6 受限部署手册](../deployment/P6_RESTRICTED_DEPLOYMENT.md)

P6 的 112 项定向测试、Ruff、格式和锁文件检查通过。在留存的 P3/P4 镜像上安装当时的 wheel 后，断网实测 CPU 生成 512 维向量、重排及已安装 MCP 的冒烟检查均通过。耗时 24.286 秒，RSS 为 1,291,956 KiB，UID 为 10001，SQL 计数为 0。这次运行未产出 P6 镜像摘要，也未测量云端冷启动及内存。初始化及候选部署的演练计划明确使用虚构的回执和摘要，未调用云 API。

## P7 补充记录（2026-10-04）

`release.yml` 默认关闭，原 `ci.yml` 的六个作业继续使用。发布流程先确认目标提交的 CI 通过，再进行 OIDC 认证。发布操作串行执行，排队的操作不取消正在进行的操作，并使用受保护的 `nexus-release` 环境。候选版本的顺序为构建并推送按摘要固定的镜像、运行已安装的写入作业、取得 P5 回执、部署私有预览、记录不含业务正文的 HTTPS 测量证据。显式公开发布须满足 12 项托管验收条件，核对确切的镜像与证据、只读凭据绑定和真实回执，然后才在零流量生产标签上做冒烟检查、切换流量并设置公开 IAM。晋级后的检查若失败，流程尝试恢复先前保存的流量和 IAM 配置。暂停会创建默认拒绝所有访问的私有修订版。回滚依赖已保留的原修订版、资源和密钥版本。

预览使用独立的 `nexusagent-preview` 服务，避免在已经公开的生产服务上使用标签作为私有预览。应用 `deploy/github-oidc` 前，先手动为预览和生产两个服务执行 P6 初始化。可选的身份联合 Terraform 配置绑定数值型仓库 ID `1354703369`、所有者 ID `181275449`、`main` 分支、具体发布工作流和环境，角色限定到指定服务、作业、镜像仓库、服务账号和存储桶。无需服务账号密钥，也不直接授予 Secret Manager 的密钥读取角色。项目级角色只读，生产管理员权限限于该生产服务。ID 令牌通过服务账号自模拟取得，有效期较短。

已实际创建 GitHub 环境 `nexus-release`，设置负责人为审核者，关闭管理员绕过，仅允许 `main` 分支。为支持单维护者操作，允许本人审核。仓库变量 `NEXUS_RELEASE_ENABLED=false` 已设置并核验。其他云配置与身份变量尚未设置。`LIVE_ACCEPTANCE.json` 仍记录为受阻。Google 收费资源和 OIDC 身份池都没有创建，复查计费状态仍为关闭。

项目 README 已全面更新。原 Logo 和截图的文件字节、已验证的基准指标、历史测试数量均保留。修订内容包括 Compose 实际未包含 Redis、安装顺序、`Python>=3.11`、此前虚构的克隆地址、摘要调度说明和缺乏证据的保证。`add_live_demo_badge.py` 会先核验回执、当前修订版和可公开访问的 HTTPS 服务，再插入徽章。此时没有可提供的公开 URL。P7 手册列出启用、回滚／暂停及徽章步骤。计费启用后，下一项工作是实际验收 P4 至 P7。[P7 发布手册](../deployment/P7_RELEASE.md)

P7 的 OAuth 访问令牌有效期为一小时，镜像构建后刷新。测量 HTTPS 调用时，服务账号自模拟产生的 ID 令牌使用 120 秒缓存并刷新。部署或测量失败后，清理步骤会将预览服务的最小实例数降到 0，避免保留额外的预热服务。CI 证据及基准核验程序在本地通过。Terraform 模拟计划验证了配置，实际云端令牌交换仍待验收。

P7 实现提交为 `bc922867f7857de89e6571fe7c781fbdef61adba`。该提交的六个 CI 作业全部通过，含 1941 项单元测试、323 项离线集成测试、28/28 项冻结安全用例。发布开关为关闭，该提交的发布工作流最终状态为跳过。本地定向测试 28/28 通过。Actionlint、Ruff、使用锁定版本的 Terraform 校验与模拟、依赖锁、冻结检索结果核验、405 条本地文档路径、64 个目录指纹和暂存区密钥扫描也通过。真实云端验收仍待完成。[该提交的 CI 记录](https://github.com/Akgithub2028/NexusAgent-Enterprise-Autonomous-Multi-Agent-Decision-Intelligence-Platform/actions/runs/37146027540)

## 仓库首页的维护约定

GitHub 在展示仓库首页时会优先读取 `.github/README`，其次才读根目录的 `README.md`。为使首页显示完整的项目概览，自动化目录说明已改名为 `.github/AUTOMATION.md`。以后直接放在 `.github/` 下的说明沿用这个名称，嵌套目录里的工作流 README 可正常保留。目录索引和清单指向 `AUTOMATION.md`。根目录的概览继续展示原 Logo、截图、已验证的基准指标，并提供 API 约定、配置、阶段操作手册和源码链接。
