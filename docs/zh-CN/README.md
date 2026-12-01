# NexusAgent 中文文档导读

想跟懂一条真实请求，先读[本地运行指南](LOCAL_DEMO.md)，再读 [Agent 工作流程](AGENT_WORKFLOW.md)。前一篇带你把程序跑起来，后一篇解释输入框里的一句话会交给谁、何时查资料、答案怎样返回。

## 按你要解决的问题找文档

| 你想弄清什么 | 中文文档（与英文版同名） | 读完能做什么 |
| --- | --- | --- |
| 我该从哪里读？ | `README.md` · 本页 | 对照编辑器里的文件名找到对应说明。 |
| 怎样在自己的电脑上运行？ | [LOCAL_DEMO.md · 本地运行指南](LOCAL_DEMO.md) | 配置环境，启动数据库和向量库，初始化知识库，用命令行或网页提问。 |
| 我按下发送后，问题经过哪些步骤？ | [AGENT_WORKFLOW.md · Agent 工作流程](AGENT_WORKFLOW.md) | 串起路由、授权、Skill、工具、证据与回答审核。 |
| 这些模块怎么连起来？ | [ARCHITECTURE.md · 系统架构](ARCHITECTURE.md) | 看清浏览器、FastAPI、执行器、模型、MySQL 和 Milvus 各自负责哪部分。 |
| 问库存时，谁生成 SQL，谁查数据库？ | [DATA_AGENT_AND_MCP.md · 数据 Agent 与 MCP](DATA_AGENT_AND_MCP.md) | 追踪从获取表结构、生成 SQL、校验权限，到返回行数据和引用的过程。 |
| 问售后政策时，哪段原文会被找到？ | [HYBRID_RAG.md · 混合检索](HYBRID_RAG.md) | 理解关键词和向量检索怎样共同找段落，怎样重排、补齐上下文并形成引用。 |
| 模型选了路线后，谁来放行？ | [SECURITY_BOUNDARIES.md · 权限边界与审计](SECURITY_BOUNDARIES.md) | 看懂授权范围怎样约束资源和工具，以及出错后可以查哪些记录。 |
| 为什么这样设计工作流、检索和工具？ | [ENGINEERING_DECISIONS.md · 工程设计取舍](ENGINEERING_DECISIONS.md) | 理解这些设计选择要解决的问题，以及保留可复查的执行证据有什么用。 |
| 怎么验证回答和引用是否可靠？ | [EVALUATION.md · 评测方法](EVALUATION.md) | 区分检索指标、整题完成情况和安全回归，找到与报告对应的验证步骤。 |
| 项目已经做到了什么，还有什么缺口？ | [LIMITATIONS.md · 项目现状与局限](LIMITATIONS.md) | 了解已实现能力、原文报告的评测表现和后续优化方向。 |
| 接手部署的人从哪里继续？ | [CODEX_HANDOFF.md · 工程交接记录](CODEX_HANDOFF.md) | 按阶段查看已有实现、当时运行过的检查、历史阻塞和待验收事项。 |

## 用“供应商有哪些？”对照三篇文档

1. **运行指南讲入口。** 运行 `python scripts/run_local_web_demo.py`，在同一个本地网页提交知识、数据或混合问题。你输入的内容成为请求的 `user_query`。[本地运行指南](LOCAL_DEMO.md)
2. **工作流程讲模型判断。** “供应商有哪些？”需要企业经营记录，按路由规则通常应选 `data`。换成“供应商准入条件是什么？”，需要制度条款，通常应选 `knowledge`。[Agent 工作流程](AGENT_WORKFLOW.md)
3. **安全边界讲执行权限。** 本地 `data` 允许读取 `products`、`inventory_snapshots`、`suppliers` 和 `purchase_orders`。因此“供应商有哪些？”可以查询供应商表；问本人订单的发货或退款状态则需要 `orders` 的归属授权。[本地授权清单](../../src/decision_agent/demo/local.py) · [权限边界与审计](SECURITY_BOUNDARIES.md)

## 截图里另外两个文件夹

- **`assets/` 放文档配图。** 例如仓库首页使用的 [Logo](../assets/nexusagent-logo.svg) 和[演示界面截图](../assets/demo-ui.png)。网页实际运行所用的前端资源放在 [`src/decision_agent/web/`](../../src/decision_agent/web/)。[配图目录说明](../assets/README.md)
- **`deployment/` 放部署方案和验收证据。** 想弄清 `.env.example` 里的 `PUBLIC_DEMO_*`，看 [P1 公开演示说明](../deployment/P1_PUBLIC_DEMO.md)。想了解哪些步骤已经在本地验证、哪些还需要云环境验收，看[部署阶段总表](../deployment/README.md)和[验收状态记录](../deployment/LIVE_ACCEPTANCE.json)。这个目录中的阶段手册和 JSON 保留其原文。

## 原文版本与记录

英文索引在 2026 年 10 月 3 日按提交 `a7f4d5dcdde2bffaecd95340a63f41689e35c111` 复核了 P3/P4 的配套文档与接口约定，列出的入口是架构、本地运行、数据 Agent 和部署目录。工程交接优先读 [CODEX_HANDOFF](CODEX_HANDOFF.md) 与 [P3/P4 实施报告](../deployment/P3_P4_IMPLEMENTATION.md)。原索引当时记载 P3 已完成，P4 的代码与基础设施定义已就绪，实际 Cloud SQL 资源和托管服务的只读凭据仍待验证。

交接记录随后补到了 2026 年 10 月 4 日。查实际云端验收，应以有日期的[阶段总表](../deployment/README.md)、[P7 发布手册](../deployment/P7_RELEASE.md)和验收记录为依据。仓库首页保留了项目图像与冻结版本的评测指标，并修订了对能力的表述。[英文索引](../README.md) · [项目首页](../../README.md)
