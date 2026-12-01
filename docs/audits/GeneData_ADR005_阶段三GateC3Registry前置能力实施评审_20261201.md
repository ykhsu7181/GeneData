---
title: GeneData ADR-005 第三阶段 Gate C3 Registry 前置能力实施评审
status: reference
owner: 徐杨珂
last_reviewed: 2026-12-01
supersedes: null
---

# GeneData ADR-005 第三阶段 Gate C3 Registry 前置能力实施评审

## 1. 评审结论

本地实现通过独立交付评审，可以进入“仅暂存本次 C3 Registry 前置能力相关文件、独立提交并推送、运行远程 CI”的后续流程。

本结论只证明本地代码、Registry 合同、测试和治理文档达到交付条件，不表示已提交、已推送、远程 CI 已通过、数据库已应用 migration 或生产已部署。C3 旧专业实体删除仍未批准。

## 2. 实施范围

- 新增 `material/basic_material@1.0.0`，使用严格 JSON Schema 表达材料类型、分类快照、亚群体、内部标签和来源；
- 新增 `sample/basic_sample@2.0.0`，允许 `collected_from` 指向 Subject 或 Material；
- 新增 `about_material@1.0.0` 与 `sequence/reference_genome@4.0.0`；
- 新增 SRA Study、Sample、Experiment Namespace；
- 新增可选、通用的 Namespace `allowed_asset_profiles` 约束；
- 新增 `sra_run@2.0.0` 与 `assembly_accession@2.0.0`，分别限制到原始测序和参考基因组 Profile；
- 在外部编号唯一写入 service 和 DataAsset Profile 切换路径执行约束；
- 补充 Registry、写入、关系、跨 Project、外部编号、批量导入和历史合同回归测试。

未新增 model、表、migration、API、前端页面、material 专用 service 或第二套事实来源。

## 3. 评审发现与修复

### 3.1 Namespace 目标大类不足以约束 DataAsset Profile

原 Registry 只能声明 `allowed_target_kinds: [data_asset]`，导致 SRA Run 和 Assembly accession 理论上可写到错误类型的资产。

**修复：**增加通用可选字段 `allowed_asset_profiles`。加载时校验它只能用于 DataAsset 目标且必须引用已登记 Profile；写入时按目标资产的 `data_type_key/profile_key` 校验。没有增加 SRA 或 assembly 专用分支。

### 3.2 新字段可能改变历史 Namespace digest

若对所有旧条目都把缺省空数组加入合同序列化，会改变已经固化的 v1 digest。

**修复：**只有 Registry 条目显式声明 `allowed_asset_profiles` 时才把该字段加入 digest 合同。测试固定并精确解析 `assembly_accession@1.0.0` 和 `sra_run@1.0.0` 的原 digest。

### 3.3 Profile 切换可能使已有外部编号失效

若一个带 SRA Run 的原始测序资产切换为 Reference Genome，已有编号会违反新 Namespace 合同。

**修复：**DataAsset draft 切换 Profile 前，按外部编号创建时固化的 Namespace version/digest 逐项重新校验；不合法时事务失败，资产保持原 Profile。

### 3.4 锁前校验存在并发窗口

仅在事务和行锁之前检查目标类型/Profile，可能在并发 Profile 变更后写入不合法编号。

**修复：**保留快速预检查，并在锁定 Project 和目标对象后再次执行同一通用 Namespace 目标校验。

### 3.5 批量导入不得绕过唯一写入边界

批量导入继续调用 `add_external_identifier`，没有直接创建外部编号。新增回归验证错误地给 Reference Genome 导入 SRA Run 会使整批事务回滚。

## 4. 验证结果

已执行并通过：

- Registry JSON 语法检查；
- `python manage.py check`；
- `python manage.py makemigrations --check --dry-run files`，结果为无变化；
- Registry 与 C3 定向测试；
- Context、DataAsset、内部查询和批量导入相关回归；
- `python manage.py test files --noinput`：243 项通过，1 项既有跳过。

测试期间出现 3 条既有 MySQL 能力警告：旧 `Annotation`、`Assembly` 条件唯一约束及 `DataFile.file_path` 长字符串唯一索引警告；它们不是本次引入的失败。

## 5. 历史与兼容边界

- `sample/basic_sample@1.0.0`、`sequence/reference_genome@3.0.0`、`sra_run@1.0.0`、`assembly_accession@1.0.0` 均保留；
- 新建对象使用新的 current version，历史对象继续按已存 version/digest 解释；
- 不双写旧专业实体，不新增 fallback，不回填旧业务数据；
- 旧 `Species`、`Accession`、`Sample`、`Assembly`、`Annotation` 及 C3 删除 migration 均不在本次实现范围。

## 6. 后续 Gate

下一步只能：

1. 仅暂存本次 C3 Registry 前置能力的代码、测试和治理文档；
2. 独立提交并推送；
3. 手动运行远程 CI，记录 commit 和 CI 结果；
4. CI 成功后再重新评估并申请 C3 旧专业实体删除批准。

不得在此阶段执行 C1/C2 migration、创建 C3 删除 migration、操作生产数据库或部署生产。

## 7. 独立交付与远程 CI 结果

2026-12-01，本实现已完成独立交付：

- commit：`0c86c81faa0dba4040a3813291442a1366a77a71`；
- 已推送到 `feature/external-tool-data-api-v1`；
- 推送后 HEAD 与上游分歧为 `0 0`；
- GeneData CI run：`46552573447`；
- `Django checks and tests`：success；
- `Frontend behavior and build`：success。

CI 地址：<https://github.com/ykhsu7181/GeneData/actions/runs/46552573447>。

因此 C3 Registry 前置能力已经完成“开发、评审、提交、推送、CI”收口。后续复评发现三个测试入口仍直接导入旧专业模型，因此另行实施非破坏性的 C3-T0 测试去耦。

## 8. C3-T0 本地实施状态

2026-12-01，C3-T0 已完成本地实施：

- 删除旧 `Accession/Assembly/Annotation/Sample` 正向模型测试；
- 删除 `test_external_accession_mapping_models.py`，由现有新结构测试继续承担目标语义回归；
- admin 退役测试改为不导入 `Accession` 的注册表断言；
- 保留 Gate A3 旧名称负向扫描；
- Django check 无问题，migration 漂移检查无变化；
- 18 项定向测试通过；完整 `files` 回归 238 项通过、1 项既有跳过。

本次没有删除 model、没有新增 migration、没有操作开发或生产数据库，也没有批准 C3 schema 删除。C3-T0 独立交付评审已通过，尚待提交推送和远程 CI。
