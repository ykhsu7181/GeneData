---
title: GeneData ADR-005 第四阶段 Gate B 第三批 Context 与外部编号独立交付评审
status: reference
owner: 徐杨珂
last_reviewed: 2026-12-22
supersedes: null
---

# Gate B 第三批独立交付评审

## 结论

**未通过，暂不交付。** 八个接口已在本地实现，常规回归通过，但 Context 详情和草稿更新响应存在已复现的内容与摘要错配问题。该问题可以让客户端把其他人较新的关系修改覆盖掉，与 Gate A 已批准的 `content_digest` 防覆盖契约冲突。

本记录是对工作区实现的评审，不代表已提交、推送、运行远程 CI 或生产上线。评审没有修改业务实现。

## 阻断项 1：详情内容与摘要可能来自两个时间点

位置：`django2/files/services/context_query_service.py` 中的 `get_context_detail()`。

函数先读取并投影关系与外部编号，最后再次查询 `context_content_snapshot()` 来计算摘要。整个过程不在一致的读取快照中。若另一请求在两次读取之间修改关系，响应可能包含旧关系与新摘要。

复现：在详情投影关系后、计算摘要前插入一次关系更新。返回的 `relations` 仍指向 `SUBJECT_A`，摘要却是指向 `SUBJECT_B` 的当前值。随后客户端按页面所见提交 `SUBJECT_A` 与该摘要，PATCH 返回 200，将较新的 `SUBJECT_B` 修改覆盖。该复现使用一次性 Django 测试数据库和注入的交错顺序完成，未连接业务或生产数据库。

修复要求：详情中的可编辑内容与 `content_digest` 必须来自同一已授权且一致的快照；新增交错时序回归，断言客户端不能用混合版本覆盖较新关系或编号。

## 阻断项 2：PATCH 成功响应可能携带别人的后续摘要

位置：`django2/files/catalog_api/views.py` 的 `ContextDraftUpdateView.patch()` 与 `django2/files/services/context_service.py` 的 `update_context_draft()`。

写入服务在事务中更新并返回对象；view 在事务结束后重新查询内容快照计算响应摘要。若另一请求已修改关系，响应可能包含第一次写入的时间和状态，却带有第二次写入后的摘要。客户端继续按第一次编辑的页面状态提交关系，能够以第二次写入后的摘要通过比较并覆盖后续修改。

复现：第一次 PATCH 只改名称，服务提交后插入另一次关系更新，再让 view 形成响应；响应摘要包含后一次关系。客户端用这个摘要提交旧关系，返回 200，后一次关系被覆盖。

修复要求：在 owning service 的锁和事务范围内固定本次写入结果的摘要并交给 view；响应不得在事务外重新计算。新增交错时序测试，确认后续写入会使前一个响应的摘要失效并返回 409。

## 已核对的范围与证据

- 与 active 的第四阶段方案和 Gate A 契约一致：8 个端点只使用 `/gd/api/catalog/`，读路径复用 Context/Project 可见性，写路径复用 Context 与 ExternalIdentifier owning service；模型、migration、前端及生产设置没有改动。
- Context 目录先按 Project 成员授权；详情中每个关系目标再次授权。无权访问对象与不存在对象使用同一 404 响应。
- 草稿字段白名单、Session/CSRF、关系同 Project 校验、编号目标绑定及安全投影均有针对性回归。未见本批引入旧结构 fallback、第二套模型或平行 API。
- 上轮完整本地 MySQL `files` 回归为 309 项通过、1 项既有环境跳过；存在既有 `mysql.W003` 警告。本轮 SQLite `check` 与 migration 漂移检查通过；上述两项交错时序复现均通过，证明缺陷存在。常规测试通过不能覆盖交错顺序缺口。
- 本批业务代码、模型和 migration 在本轮评审中没有修改；未运行远程 CI、G5/G6/G7、开发或生产 migration，也未部署或进行真实数据验收。

## 交付门槛

先修复两个摘要错配窗口，补充能稳定复现的回归测试，再重跑针对性测试、隔离 MySQL 完整 `files` 测试、Django 检查及契约检查。随后重新进行独立评审。通过之前不应将本批标为交付通过，也不应暂存提交、推送或触发普通 CI。工作区既有阶段三文档、实验记录、临时目录及本地材料均不属于本批交付。
