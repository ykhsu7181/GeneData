---
title: GeneData ADR-005 第三阶段 Gate C3-T0 测试去耦交付评审
status: reference
owner: 徐杨珂
last_reviewed: 2026-12-01
supersedes: null
---

# GeneData ADR-005 第三阶段 Gate C3-T0 测试去耦交付评审

## 1. 评审结论

**通过，无阻断项。**

C3-T0 只清理测试对旧专业模型的直接依赖，没有删除 model、没有新增 migration、没有改变 API、前端、授权或生产配置，也没有操作开发或生产数据库。允许仅暂存本批代码、测试和治理文档，独立提交、推送并运行远程 CI。

本结论不批准 C3 旧专业实体删除，不授权创建 `0035`、应用 C1/C2 migration、部署生产或操作真实数据。

## 2. 评审范围

- `files/tests/test_legacy_models_and_api.py`；
- `files/tests/unit/test_external_accession_mapping_models.py`；
- `files/tests/api/test_phase3_gate_a1_route_retirement.py`；
- C3-T0 对应审批申请、实施评审和活动文档状态。

## 3. 覆盖完整性

本批移除 5 项仅验证旧模型自身的正向测试。目标结构仍由以下现有回归覆盖：

- `material/basic_material` 严格 metadata 与版本化 Registry；
- Sample Context 与 Material 的 `collected_from` 关系及跨项目限制；
- Reference Genome DataAsset 与 Material 的关系限制；
- SRA Run 和 Assembly accession 的目标类型约束；
- ExternalIdentifier 规范化、唯一性、授权和审计；
- 批量导入的 Namespace/Profile 校验及失败整批回滚。

Gate A3 的旧名称负向扫描继续保留，用于阻止活动运行模块重新导入候选旧模型。admin 退役测试改为按 app/model 名检查注册表，不再要求 `Accession` model 必须存在。

## 4. 验证证据

- C3 定向测试：18 项通过；
- `python manage.py check`：通过；
- `python manage.py makemigrations --check --dry-run files`：无变化；
- `python manage.py test files --noinput`：238 项通过，1 项既有跳过；
- 测试目录中没有五个候选旧模型的直接导入或 `.objects` 正向使用；
- `git diff --check`：通过。

完整回归仍显示 3 条既有 MySQL 能力警告：旧 `Annotation`、`Assembly` 条件唯一约束以及 `DataFile.file_path` 长字符串唯一索引。它们不是本批引入的失败，旧模型后续是否删除仍须单独审批。

## 5. 交付边界

本次提交必须排除 C1/C2 用户文档、开发启动说明、实验材料、派生产物、隔离文件、发布包和其他临时目录。提交后必须确认上游分歧为 `0 0`，并手动运行 GeneData CI；远程 CI 成功前不得申请 C3 删除批准。
