# Data Agent 如何通过 MCP 查库

这篇文档帮你追踪一道经营数据题如何从自然语言变成 SQL，在哪里检查权限，以及答案中的数字从哪里来。

[中文目录](README.md) · [英文原文](../DATA_AGENT_AND_MCP.md)

## 从问题到查询结果

```text
数据分析技能（Data Skill）
  → 模型原生工具调用（Native Tool Calling）
  → run_data_agent
  → 通过 MCP 获取授权表结构和业务口径
  → 数据规划器生成 SQL 查询计划
  → 请求 MCP 服务端执行查询
  → SQLGlot / SQL Guard 校验 SQL
  → SQLAlchemy 提交查询
  → MySQL 返回查询结果
  → 形成数据证据与分析结果
```

模型通过原生工具调用选中 `run_data_agent`，服务端执行这个工具，进入 Data Agent。Data Agent 通过 MCP（模型上下文协议）获取允许访问的企业数据表结构和业务定义，并调用查询工具。数据规划器依据这些信息，将用户的问题转换成结构化查询计划。

## MCP 的三个工具

| 工具 | 用途 |
| --- | --- |
| `get_enterprise_schema` | 返回本次请求有权访问的业务表和列。 |
| `get_business_definitions` | 返回销售、库存、采购和交付等指标的统一计算口径。 |
| `execute_safe_query` | 校验并执行 SQL，返回结构化查询结果。 |

Agent 工作流通过这些接口访问数据库。表结构、查询参数和结果集都遵循明确的数据格式。

## 数据查询计划

数据规划器的输入有三项：用户的问题、已授权的表结构和业务口径。生成的计划包含下列字段。

| 计划内容 | 含义 |
| --- | --- |
| 查询状态 | `ready`（可以执行）、`needs_clarification`（需要澄清）或 `unsupported`（不支持）。 |
| 业务意图 | 用户想了解的业务事实或指标。 |
| SQL 语句 | 拟提交给查询工具的语句。 |
| 判断依据 | 规划器选择当前处理方式的理由。 |
| 缺失信息 | 需要澄清时，列出还需用户补充的内容。 |

Pydantic 严格校验计划的结构。计划进入 `ready` 状态后，Data Agent 调用 MCP 执行 SQL，再把结果整理成数据证据，生成带引用的答案。

## 查询的安全规则

SQLGlot 和 SQLGuard 解析 MySQL 语法，检查查询是否满足单条语句、只读、表和列均已授权等要求。查询流程还限制 `LIMIT`、执行时长和返回行数。每次请求的 `DataScope` 指定本次可访问的业务资源。

## 本地数据与运行方式

MySQL 初始化目录包含[建表脚本](../../docker/mysql/init/01-schema.sql)、[种子数据脚本](../../docker/mysql/init/02-seed.sql)和[只读账号创建脚本](../../docker/mysql/init/03-create-readonly-user.sh)。前两份脚本提供产品、供应商、销售订单、库存快照和采购单等合成关系数据。第三份脚本创建本地只读数据库用户。MCP 客户端和服务端会话随应用运行周期建立和释放。离线集成测试使用结果可重复的内存替身。
