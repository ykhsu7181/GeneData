---
title: GeneData ADR-005 第四阶段 Gate B 批准记录
status: reference
owner: 徐杨珂
last_reviewed: 2026-12-08
supersedes: null
---

# GeneData ADR-005 第四阶段 Gate B 批准记录

## 1. 决策

2026-12-08，在 [Gate A 独立交付评审](GeneData_ADR005_第四阶段GateA独立交付评审_20261208.md)通过后，用户正式批准进入 Gate B“正式后端 API”。

Gate B 获批不等于整个正式 API 已完成，也不批准 Gate C、数据库或生产操作。当前已开始第一批 Session、Registry 和 Project API 实施；机器契约状态为 `gate-b-partial-session-registry-project`，其中 15 个端点为 `implemented=true`，其余 16 个端点仍未实现。

## 2. 获准实施范围

1. 按 Gate A 契约分批实现 `/gd/api/catalog/` 下的 31 个后端端点；
2. 增加薄 view、serializer、URL 和统一安全错误映射；
3. 复用 Django Session、认证、CSRF 和 session rotation，并为登录配置独立限流；
4. 扩展现有 owning service，完成资产详情、受限搜索、审核队列、匿名安全投影和 `content_digest` 锁内校验；
5. 只新增已批准的 `project_query_service.py`、`context_query_service.py` 两个读取 service 缺口；
6. 复用既有 Project、DataAsset、Context、ExternalIdentifier、文件访问和 JBrowse service；
7. 增加逐端点解析、权限、事务、并发、查询数、CSRF、敏感字段和错误映射测试；
8. 使用隔离测试数据库运行 Django 检查和测试；
9. 随每一批实际实现同步更新机器契约的 `implemented` 状态和 Gate A 临时断言。

Gate B 应按 Session/Registry/Project、Asset、Context/Identifier、文件/JBrowse/Review 分成可独立评审的小批次，不能一次性跳过中间验证。

## 3. 未获批准范围

- Gate C 前端页面、导航、路由、API client 和 G7；
- 新增或修改 model、migration、数据库约束和稳定数据结构；
- 对开发或生产数据库执行 migration、回填或真实数据操作；
- 生产部署、生产设置变更和真实文件操作；
- 网页上传、文件摄取新流程、机器 Token、服务账号或 scope；
- 新增第三个 query service、第二套授权层或平行 API；
- 恢复 Dataset、FileRelation、旧专业实体、旧 Token 或旧 URL；
- 依赖升级、无关重构、大范围格式化；
- Git 提交、推送和远程 CI；这些操作需用户另行明确要求。

若实施发现需要上述任一内容，必须停止并重新申请决策，不得扩大 Gate B。

## 4. 完成标准

1. 31 个端点全部符合机器契约并调用唯一 owning service；
2. 匿名、停用用户、viewer、contributor、manager、owner 权限矩阵通过；
3. 匿名资产投影不泄露内部 Project、私有 metadata、Context 或关系；
4. 所有不安全方法均通过 Session 和 CSRF 校验，登录失败不泄露账号存在性；
5. draft 写入的摘要比较在事务锁内完成，冲突不产生部分修改；
6. 文件和 JBrowse 逐节点授权且响应不包含服务器路径；
7. 旧 URL、旧模型和旧表没有恢复或 fallback；
8. Django 检查、migration 漂移检查、完整 `files` 测试和 Gate B 独立评审通过；
9. 用户另行批准后，才允许进入 Gate C。

## 5. 当前状态

- Gate A：已完成并通过独立评审；
- Gate B：已批准；第一批 Session、Registry 和 Project API 已完成本地实现与针对性测试，尚待本批独立交付评审和完整回归；其余批次未实施；
- Gate C：未批准；
- 正式 API：已注册 `/gd/api/catalog/` 下第一批 15 个端点；Asset、Context/Identifier、文件/JBrowse/Review 端点尚未注册；
- 前端页面：尚未实现；
- model、migration、开发/生产数据库和生产部署：本次均未修改或执行；
- Git 提交、推送和远程 CI：未授权、未执行。
