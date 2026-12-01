<!-- Modified by tant66758-droid for the after-sales policy and order agent. -->
# 售后政策与订单查询 Agent

“订单 SO-2026-0401 发货了吗？”接着问“那退款呢？”第二次提问省略了订单号，系统从当前会话找回它，核对订单归属，再读一次 MySQL。客服拿到的是这一刻的退款状态，也能点开回答里的引用核对依据。

基于 NexusAgent 二次开发。这个版本面向中文售后场景，扩展了订单状态工具、百炼检索适配、按 token 预算压缩的会话记忆，以及网页里的证据展示。仓库附合成政策和订单数据，适合本地演示。[中文工程文档](docs/zh-CN/README.md) · [学习笔记](docs/notes/NexusAgent-学习路线.md) · [English](README.en.md)

<!-- VERIFIED_LIVE_BADGE -->

## 从三个问题看系统怎样取证

| 可以问什么 | 系统怎样回答 |
| --- | --- |
| 产品 B 的整机基础保修期是多久？ | 用 Milvus 向量检索和 BM25 召回条款，融合、重排后取回父块。在工作台展开 `[E1]` 可查看条款原文与适用条件。 |
| 订单 SO-2026-0401 发货了吗？那退款呢？ | 专用只读工具按租户、用户和订单号查询履约与退款事件。会话里出现多个候选订单时会先请用户指定一笔。 |
| 截至 2026 年 6 月 30 日，哪些产品低于安全库存，按制度该怎么补货？ | 库存工作流通过 MCP 查询数据，再查补货政策。`[D1]` 对应业务数据，`[E1]` 对应政策条款，可以分别核对数量与建议。 |

## 二次开发中解决的三个问题

**多轮追问中的订单状态会变。** 结构化订单号与会话摘要分别保存。即使早先的对话已经压缩，后续追问仍能定位订单。查询使用固定参数化 SQL，每次都校验归属，并分别取出最新履约和退款事件。种子数据中，演示账号的 `SO-2026-0401` 最新履约事件为 `shipped`，退款事件为 `none`。[查询实现](src/decision_agent/data/order_status.py) · [多轮与归属测试](tests/unit/tool_calling/test_order_status_tool.py)

**政策检索需要兼顾术语和客服口语。** 在上游混合 RAG 流程中接入百炼 `text-embedding-v4` 和 `gte-rerank-v2`。政策与提问使用同一向量维度，重排后保留候选条款的标识，网页可以从引用跳回证据。环境配置可切换到本地 BGE。[百炼适配器](src/decision_agent/retrieval/dashscope.py) · [混合检索笔记](docs/zh-CN/HYBRID_RAG.md)

**同一段回答里的数字和政策需要分别核查。** 在网页端展开引用，可查看数据来源表、返回行数和查询结果，或查看政策文档、父块编号和条款原文。普通经营查询沿用上游的 MCP、SQLGlot 和 MySQL 只读账号约束，订单状态有独立授权范围。[工作台实现](src/decision_agent/web/app.js) · [数据查询说明](docs/zh-CN/DATA_AGENT_AND_MCP.md)

## 在本地验证

从仓库根目录开始，使用 Python 3.11。安装项目和测试依赖后，可先跑订单相关测试，无需模型密钥或数据库。

```shell
python -m pip install -e ".[dev]"
python -m pytest -q tests/unit/data/test_order_status.py tests/unit/tool_calling/test_order_status_tool.py
```

要使用网页，按本地运行指南配置 `.env`、启动 Docker Compose 并初始化知识库。在同一会话体验订单追问时，设置 `DECISION_AGENT_MEMORY_MODE=in_memory`，也可按配置笔记启用 Redis。运行下面的命令，打开 `http://127.0.0.1:8000`，输入上表中的订单问题。[本地运行指南](docs/zh-CN/LOCAL_DEMO.md) · [模型与 Redis 配置笔记](docs/notes/本地环境配置与组件替换流程.md)

```shell
python scripts/run_local_web_demo.py orders
```

要演示政策问答和库存分析，结束订单演示后运行 `python scripts/run_local_web_demo.py`。

## 中文资料

- 从一张订单读懂政策语料、MySQL 表、路由和工具。[学习路线](docs/notes/NexusAgent-学习路线.md) · [源码阅读图解](docs/notes/figures/)
- 对照每项改动的实现、配置与验证方式。[组件替换记录](docs/notes/组件待替换清单.md) · [项目经历与职责](docs/notes/简历项目经历-NexusAgent.md)
- 深入了解 LangGraph 编排、证据审核与上游基准的评测口径。[中文架构说明](docs/zh-CN/ARCHITECTURE.md) · [完整中文平台文档](README.zh-CN.md) · [评测说明](docs/zh-CN/EVALUATION.md)

## 项目来源

本仓库基于 Akgithub2028 的 NexusAgent（基线 `dbd2555`），保留其提交历史和 Apache License 2.0。平台文档中的 P7 CI 和冻结检索指标来自上游，本版本的测试记录可在本仓库 Actions 查看。[上游仓库](https://github.com/Akgithub2028/NexusAgent-Enterprise-Autonomous-Multi-Agent-Decision-Intelligence-Platform) · [许可证](LICENSE) · [本仓库 CI](https://github.com/tant66758-droid/after-sales-policy-order-agent/actions/workflows/ci.yml)
