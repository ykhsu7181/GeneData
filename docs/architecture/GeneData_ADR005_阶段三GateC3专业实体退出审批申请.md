---
title: GeneData ADR-005 第三阶段 Gate C3 专业实体退出实施前审计与审批申请
status: draft
owner: 徐杨珂
last_reviewed: 2026-12-01
supersedes: null
---

# GeneData ADR-005 第三阶段 Gate C3 专业实体退出实施前审计与审批申请

## 1. 当前结论

C3 旧专业实体删除仍处于实施前审计，尚未批准，也未创建删除 migration。C3 Registry 前置能力已在 commit `0c86c81faa0dba4040a3813291442a1366a77a71` 独立提交并推送，GeneData CI run `46552573447` 成功；这不等于批准旧表删除。

C2 已在 commit `4af4bec5fb165c024199d57246e310f5860ccf2c` 独立提交并推送，GeneData CI run `46375027052` 的 Django 与前端 job 均成功，HEAD 与上游分歧为 `0 0`。开发和生产数据库均未执行 C1、C2 migration，生产尚未部署。

当前 HEAD 的活动运行代码已经不再导入 C3 的五个候选旧模型，Registry 替代语义和删除顺序也已明确。C3-T0 已完成测试去耦、完整 `files` 回归和独立交付评审，尚待提交、推送和远程 CI；当前仍不允许新增 `0035` 删除 migration。

## 2. C3 候选与依赖顺序

| 顺序 | 候选模型 | 当前依赖 | 已存在的目标结构 |
| --- | --- | --- | --- |
| 1 | `AccessionExternalMapping` | `CASCADE -> Accession` | `ExternalIdentifier`、DataAsset/Profile metadata、`DataFile` |
| 2 | `Sample` | `PROTECT -> Species`；可选 `PROTECT -> Accession` | `ContextEntity(sample/basic_sample)`、`ExternalIdentifier(biosample)` |
| 3 | `Annotation` | `CASCADE -> Assembly/Accession` | Annotation `DataAsset`、`uses_reference`、`AnnotationFeatureIndex.annotation_asset` |
| 4 | `Assembly` | `CASCADE -> Accession`；被 `Annotation` 引用 | Reference Genome `DataAsset`、`ExternalIdentifier(assembly_accession)` |
| 5 | `Accession` | 被上述四类旧结构引用；`PROTECT -> Species` | 需要对象语义时使用 Context，纯外部编号使用 `ExternalIdentifier` |

若后续获批，必须按表中顺序在一个独立 C3 正向 migration 中删除，并在任何 `DeleteModel` 前检查五张候选表均为空。发现任一旧记录即停止，不回填、不复制、不猜测映射。历史 migration 永久保留。

`Species`、`DataFile`、`DataAsset`、`ContextEntity`、`ExternalIdentifier`、`DataAccessToken` 以及 C4 均不属于 C3 删除范围。

## 3. 当前调用面审计

Registry 基线为 commit `0c86c81faa0dba4040a3813291442a1366a77a71`；C3-T0 本地工作区复审结果为：

- `files/services/`、`files/management/`、活动 URL 和 admin 不再导入或查询五个候选模型；
- Gate A3 的负向回归测试继续保留旧模型名称，防止活动运行模块重新导入；
- `test_legacy_models_and_api.py` 已删除 `Accession/Assembly/Annotation/Sample` 正向测试，保留 Project、DataFile、文件分类和 410 路由测试；
- `test_external_accession_mapping_models.py` 已删除，其目标语义由现有 C3 Registry、Context、DataAsset、ExternalIdentifier 和批量导入回归覆盖；
- `test_phase3_gate_a1_route_retirement.py` 的 admin 断言已改为按 app/model 名检查注册表，不再导入 `Accession`；
- 测试目录不再直接导入或通过 `.objects` 使用五个候选旧模型；
- 历史 migration、历史报告和治理文档中的旧名称必须保留，不属于活动调用。

因此，活动运行调用面和测试调用面均已完成本地去耦；schema 退出仍属于独立评审并获批后的 C3 实施。

## 4. 已闭合的替代能力

1. `Sample`：`sample/basic_sample` Context Profile 已登记，`biosample` 命名空间、Context 写入、关系、授权和查询已有测试。
2. `Assembly`：`sequence/reference_genome` DataAsset Profile、`assembly_accession` 命名空间、文件成员和查询能力已经存在。
3. `Annotation`：`feature/genome_annotation` DataAsset Profile、`uses_reference`、JBrowse 和 Feature Index 已使用 DataAsset 路径。
4. 纯外部编号：`ExternalIdentifier` 已提供规范化、唯一性、授权和审计能力；当前 Registry 已登记 BioProject、BioSample、Assembly accession、SRA run 和 DOI。

## 5. 已闭合的 Registry 前置语义

### 5.1 Accession 材料/来源事实

旧 `Accession` 不只是一个外部编号，还保存材料/来源事实。该语义已由 `material/basic_material@1.0.0`、严格分类快照和来源 schema 承接；Sample 可通过 `collected_from` 指向 Material，Reference Genome 可通过 `about_material` 指向 Material。

物种/分类信息作为受 Profile 版本和 digest 固化的 taxon 快照保存，不伪装成全局唯一的 Material ExternalIdentifier。旧 `Species` 不再是新写入事实来源，但其最终删除不属于 C3。

### 5.2 AccessionExternalMapping 混合事实

旧 `AccessionExternalMapping` 同时混放外部编号、测序策略、仪器、FASTQ URL 和 MD5。目标结构已经拆分为：

- BioProject、BioSample、Assembly accession、SRA run 等进入对应 `ExternalIdentifier` 命名空间；
- library strategy、platform、instrument 进入相应 DataAsset Profile metadata；
- FASTQ 文件及校验值由 `DataFile + AssetFileMembership` 承载；
- SRA Study、Sample、Experiment、Run 已分别约束到 Project、Sample Context、Experiment Context 和原始测序 DataAsset；Assembly accession 只允许 Reference Genome DataAsset。

新仓不迁移旧业务记录，因此 C3 不为旧行编写回填。上述 Registry、通用 service、批量导入回滚和历史 digest 回归已经由本地 243 项 `files` 测试及远程 CI 验证。

## 6. C3 删除申请前剩余事项

Registry/Profile、材料语义、SRA 编号归属、授权、批量导入和历史合同前置项已经完成。C3-T0 已在本地完成：

1. 从 `test_legacy_models_and_api.py` 删除 `Accession/Assembly/Annotation/Sample` 的正向模型测试，保留与 C3 无关的 Project、DataFile、文件分类和 410 路由测试；
2. 用现有 C3 Registry/Context/DataAsset/ExternalIdentifier 回归取代 `test_external_accession_mapping_models.py`，随后删除该旧模型测试文件；
3. 将 `test_phase3_gate_a1_route_retirement.py` 的 admin 断言改为不导入 `Accession` 的静态注册表断言；
4. 保留 `test_phase3_gate_a3_runtime_retirement.py` 中的旧名称负向扫描，防止活动运行代码重新引入旧模型；
5. Django check 无问题，migration 漂移检查无变化，18 项定向测试通过，完整 `files` 回归 238 项通过、1 项既有跳过。

C3-T0 没有删除 model、没有新增 migration、没有操作开发或生产数据库。独立交付评审已通过；当前剩余门槛为：仅暂存本次相关文件、独立提交推送和远程 CI。上述门槛全部通过后，才建议申请“正式批准并实施 C3 旧专业实体删除”。

## 7. 获批后的预期实施边界

只有在第 6 节全部完成并获得明确批准后，才允许：

- 从当前 `models.py` 删除五个候选模型；
- 新增独立正向 migration `0035_phase3_c3_remove_legacy_domain_entities`；
- 以当前数据库别名执行空表守卫，再按依赖顺序 `DeleteModel`；
- 更新相关测试和治理状态；
- 运行 Django check、migration 漂移检查、C3 定向测试、完整 `files` 测试和独立空库 migration 链验证；
- 独立评审、显式暂存、独立提交推送并等待远程 CI。

上述实施不包括开发或生产数据库应用 migration、生产部署、旧数据迁移或真实数据删除。已应用的破坏性 migration 不能依赖反向 migration 恢复旧数据，只能使用已验证备份或新的前向恢复 migration。

## 8. 材料与外部标识前置设计进展

2026-12-01，已完成 `material/basic_material`、物种分类快照、Sample/Reference Genome 材料关系以及 SRA Study/Sample/Experiment/Run 归属设计，并完成独立技术评审。设计采用 Registry/Profile 扩展，不新增核心表；详细内容见：

- `docs/architecture/GeneData_ADR005_阶段三GateC3材料上下文与外部标识设计.md`；
- `docs/audits/GeneData_ADR005_阶段三GateC3材料上下文与外部标识设计评审_20261201.md`。

该设计及通用 `allowed_asset_profiles` Namespace 约束已经完成实施、独立评审、提交、推送和远程 CI：commit 为 `0c86c81faa0dba4040a3813291442a1366a77a71`，GeneData CI run `46552573447` 的 Django 与前端 job 均成功。Registry 前置条件已经关闭。

## 9. 当前审批状态

**状态：C3-T0 独立交付评审通过；待提交推送和远程 CI。**

复评确认活动运行调用面、目标语义和测试调用面均已闭合，C3-T0 独立交付评审无阻断项。当前不直接申请旧模型删除；下一步仅暂存本批文件，独立提交推送并运行远程 CI，再以这些证据申请 C3 删除批准，避免把测试职责清理和破坏性 schema 变更混成一个不可审计批次。
