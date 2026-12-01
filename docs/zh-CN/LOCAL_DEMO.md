# 本地运行指南

用途：在自己的电脑上准备依赖、启动 MySQL 和 Milvus、初始化演示知识库，再用命令行或网页跑一次问题，检查答案来自哪些证据。[中文目录](README.md) · [英文原文](../LOCAL_DEMO.md)

## 运行前准备什么

- Python 3.11 或更高版本。
- Docker 和 Docker Compose，本机需能运行 MySQL、Milvus、etcd 和 MinIO。
- 一个兼容 OpenAI 接口的模型服务，以及该服务所需的配置。

仓库提供虚构企业的演示文档、MySQL 表结构和种子数据，可在本机验证整条任务流程。以下命令从仓库根目录运行。

## 安装项目

Windows PowerShell：

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.lock
pip install -e . --no-deps
Copy-Item .env.example .env
```

Linux 或 macOS：

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.lock
pip install -e . --no-deps
cp .env.example .env
```

首次配置时复制模板。已有 `.env` 时直接编辑现有文件，保留你已填入的设置。将本地模型端点和依赖服务的凭据填入 `.env`，Git 会忽略这个文件。配置值需要与程序接受的值一致，例如 `DECISION_AGENT_ENVIRONMENT=development` 和 `DECISION_AGENT_DEPLOYMENT_MODE=private`；中文注释可以单独写一行，以 `#` 开头。

## 启动基础服务

```bash
docker compose config
docker compose up -d
docker compose ps
```

第一条检查 Compose 配置，第二条在后台启动服务，第三条查看状态。Compose 启动 MySQL、etcd、MinIO 和 Milvus。MySQL 首次初始化时会使用仓库提供的表结构和种子数据。Agent 的命令行或网页入口由下文的 Python 脚本启动。

## 初始化知识库

等上述四项服务健康后执行：

```bash
python scripts/initialize_knowledge_corpus.py
```

脚本读取仓库中已经生成的父块和子块，为文本生成向量，写入 Milvus，再核对写入的子块 ID。重复运行时按相同的块 ID 更新已有记录。希望从原始文档重新解析、重新切块时，需要另走相应流程。

可单独核对仓库记录的检索证据：

```bash
python scripts/verify_retrieval_v2_evidence.py
```

## 命令行和网页怎样提问

命令行运行下列任一场景。脚本会拿出该场景的预设问题，执行一次并打印 JSON。

```bash
# 企业知识问答
python scripts/run_local_demo.py knowledge

# 经营数据查询
python scripts/run_local_demo.py data

# 结合库存数据与补货政策的诊断
python scripts/run_local_demo.py mixed
```

输出包含请求 ID、执行状态、模型判定的路线、实际分派的 Skill、带证据的回答、引用和执行轨迹摘要。

在项目根目录运行以下命令，即可从同一网页测试知识、数据和混合问答。

```bash
python scripts/run_local_web_demo.py
```

打开[本地工作台](http://127.0.0.1:8000)。左侧三个任务按钮会把示例题填进输入框，你也可以直接输入自己的问题。点击 **Send** 后，模型按题意选择路线，后端核对权限。右侧 **Current Run** 显示实际使用的路线和 Skill。[网页入口](../../src/decision_agent/demo/web.py) · [模型分类规则](../../src/decision_agent/routing/prompt.py)

| 在同一页输入 | 预期路线 | 查看结果 |
| --- | --- | --- |
| 产品 B 整机标准保修期是几个月？ | `knowledge` | 保修政策条款和文档引用 |
| 供应商有哪些？ | `data` | 供应商名单和数据引用 |
| 截至 2026 年 6 月 30 日，哪些产品低于安全库存？依据 DOC-INV-001 补货政策应该采取什么措施？ | `mixed` | 库存数据、政策依据和两类引用 |

要单独验证一种权限，可在启动命令后加 `knowledge`、`data` 或 `mixed`。按订单归属查询发货或退款状态时，使用 `python scripts/run_local_web_demo.py orders`。

点击 **New Chat** 后，网页会使用新的会话 ID，新问题从新的对话上下文开始。

## 到哪里检查运行结果

| 看什么 | 能回答什么问题 |
| --- | --- |
| 路由、Skill、工具名 | 模型把它分为哪类？程序实际调用了什么能力？ |
| 文档证据、数据证据、最终引用 | 回答里的政策说法出自哪段原文？库存数字来自哪次数据查询？ |
| 请求 ID、Trace 中各阶段的状态、耗时与错误码 | 同一条问题经过了哪些步骤？中途失败时，停在哪一步？ |
| 上下文和会话记忆的更新 | 后续问题实际能用到哪些历史信息？ |

## 离线核验与独立查库

复核两版检索证据，以及从冻结的任务记录与裁定文件重算 M9 指标：

```bash
python scripts/verify_retrieval_v2_evidence.py
python scripts/verify_retrieval_evidence.py
python scripts/calculate_m9_metrics.py artifacts/evaluation/m9-final-eval-v1/case_records.jsonl --dataset datasets/agent_tasks/m9_final_eval_v1.json --adjudications artifacts/evaluation/m9-final-eval-v1/adjudications.json --output /tmp/m9-public-metrics.json --manifest-output /tmp/m9-public-manifest.json
```

上例的 `/tmp/` 是原文使用的输出目录。在 Windows 上，可将两个输出路径分别写成 `"$env:TEMP/m9-public-metrics.json"` 和 `"$env:TEMP/m9-public-manifest.json"`。

希望单独验证 MCP 到 MySQL 的只读查询链时，运行：

```bash
python scripts/run_safe_query_demo.py
```

## 停止服务

在运行网页的终端按 Ctrl+C 结束网页服务，再用下列命令停止 Compose 服务：

```bash
docker compose down
```

本地启动器使用回环地址。需要在云端部署或对外发布时，参考[部署和验收目录](../deployment/README.md)与 [P7 发布手册](../deployment/P7_RELEASE.md)。
