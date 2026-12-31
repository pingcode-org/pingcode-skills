---
name: use-pingcode-cli
description: 通过 pc CLI 查询或修改 PingCode 项目、工作项、产品需求、工单、测试、知识库、组织数据，发布评论和提及成员，调用 Nexus 应用平台 API。也用于安装、升级 PingCode CLI 和配置多团队登录。
---

# 使用 PingCode CLI

将用户的 PingCode 任务转成命令，并验证结果。在任意目录调用已安装的 `pc`，无需 CLI 源码或 Rust。本 skill 面向 REST API v2；资料链接相对于所在文件解析。

## 执行环境：默认宿主机

所有 `pc` 命令（包括版本、帮助、doctor、查询、已授权写入和写后验证）默认在用户登录所用的宿主环境执行，不先在隔离沙箱试跑。系统凭据库可能无法被沙箱读取，沙箱中的“未找到登录”不能证明用户未登录。

- Codex 的 `exec_command` 支持受控提权时，从第一次调用起设置 `sandbox_permissions="require_escalated"`，并按平台要求填写 `justification`；其他平台使用其支持的宿主执行机制。当前已经是宿主环境时直接执行。
- 宿主执行仍遵守平台审批；技能不授予额外业务写入权限，也不能绕过拒绝或沙箱限制。平台不提供宿主执行或审批拒绝时，不转到沙箱重试凭据读取，说明当前环境无法验证登录，并按[鉴权与配置](references/authentication.md)处理。
- 保持同一系统用户、CLI、目标团队、API 地址和配置目录；不要复制凭据、读取秘密文件内容或改用明文存储。后续命令持续使用同一宿主环境。

## 检查 CLI

本次对话首次执行任务前运行 `pc --version`。安装、升级、登录或旧版兼容问题见[鉴权与配置](references/authentication.md)。命令和参数以所用 CLI 的帮助为准，缺少能力时说明限制，不编造命令或假定升级可解决。

已知命令时直接读操作帮助，如 `pc pjm workitem create --help`；不确定时，从最近的已知资源或模块逐级查找，必要时才读 `pc --help`。同一任务复用已读帮助，更换 CLI 版本后重新核对。

## 按任务读取参考资料

| 任务 | 参考资料 |
| --- | --- |
| 请求字段、scope、响应结构或 API 语义 | [API 文档检索](references/api-docs.md) |
| 安装升级、登录、PC_TOKEN、多团队切换或连通性问题 | [鉴权与配置](references/authentication.md) |
| 筛选、搜索、日期范围、分页或大结果集 | [查询与分页](references/query.md) |
| 字典 ID、状态流转、自定义属性或日期值 | [字段取值](references/fields.md) |
| 项目、工作项、迭代、看板、发布及配置 | [项目管理](references/pjm.md) |
| 产品、需求、工单或客户 | [产品、需求与工单](references/ship.md) |
| 测试库、用例、套件、计划或执行 | [测试管理](references/testhub.md) |
| 知识库空间、页面或空间成员 | [知识库空间与页面](references/wiki.md) |
| 企业身份、用户、部门、团队、角色或职位 | [组织数据](references/organization.md) |
| 评论、回复、Markdown 提及成员或用户组、引用工作项 | [评论与回复](references/common.md#评论与回复) |
| 附件、关联、工时、评审等共享资源，或部分成功 | [共享资源与错误处理](references/common.md) |
| HTTP 429、请求节奏或重试 | [限流与重试](references/rate-limits.md) |
| Nexus 存储、Webhook、队列、实时通道或自定义 API | [Nexus 平台与 Exposer](references/nexus.md) |

只读当前操作需要的主题或小节；遇到跨主题需求再补充，不递归遍历所有链接。同一任务复用已读规则。各主题的“Docs”均按文档检索规则查生产 `llms.txt` → 操作的官方页面 → 官方站内搜索，不使用 alpha。

## 执行用户任务

1. 首次调用 API 前运行 `pc doctor`，团队、地址、凭据或环境变化时重跑。跨团队使用已保存登录时，用 `pc auth list` 定位目标，从 `pc --team <TEAM> doctor` 到写后验证都带同一 `--team`，不擅自切换默认团队或逐个试探。凭据优先级为显式 `--team` → 临时 `PC_TOKEN` → 默认选中的已保存登录。切换部署前按[鉴权与配置](references/authentication.md)核对令牌目标地址。可选身份 scope 警告不等于登录无效。已知 ID 的离线 `--dry-run`、安装升级及本地配置无需登录预检。
2. 按操作帮助确定参数；JSON 请求体按 API 文档检索规则核对，本地示例不能替代契约。字段无法确认时先完成有用的读取，在受影响的写入前说明缺口。
3. 用读命令将名称解析为 ID，使用用户提供或 API 返回的值，歧义需确认。已知 ID 或完整编号优先 `get`。只有帮助支持时才传分页参数；一页结果不能证明对象不存在。
4. 实际写入前重新查询已有目标及本次决策依赖的数据；缺少字段先补读，不从摘要或旧缓存推断写入条件，详见查询资料。执行授权操作，用户要求预览时用 `--dry-run`；离线预览可跳过联网检查，但须说明当前数据未验证。JSON 对象经 `--data` 传入，支持内联、`@file.json`、`@-` stdin；请求体文件放临时目录。上传参数以操作帮助为准。
5. 检查返回结果；写后用新请求验证可查询的结果，不能复用写前缓存。无法查询的异步结果按模块规则报告完成边界。汇报相关 ID、URL 和字段；dry-run 仅验证本地构造，不能证明服务端已执行。

## 控制输出与处理错误

- 业务和 `doctor` 的 JSON 结果在 stdout。`doctor` 勾叉清单、verbose 日志和业务请求的 dry-run 预览在 stderr。`pc skills install --dry-run` 和 `pc upgrade --dry-run --json` 在 stdout 返回预览。登录、配置等命令的输出见鉴权资料。
- 大列表、长正文和导出先保存到临时文件，再按任务字段筛选、汇总；保留原文来源、分页完整性、失败项和退出码，详见查询资料。摘要缺字段不代表原值为空，不能将摘要作为写请求模板。
- 错误保留 HTTP 状态与业务码，不一律归为凭据无效。批量请求检查每项 `state`；HTTP 成功也可能有单项失败，退出码 2 不代表全部失败。
- 安全读优先使用 CLI 的 `--retries` / `--max-retry-wait`，不叠加 Agent 重试循环。写入结果不确定时先读取确认，不整批重放，详见限流资料。
- 仅排障时使用 `-v` / `--verbose`。让 CLI 读取凭据，通过 `doctor` 确认来源。不要读取或输出令牌值、加载 `.env` 或让用户在聊天中粘贴密钥。

Skill 目录属于安装内容，不要将运行笔记、凭据或用户数据写入其中。
