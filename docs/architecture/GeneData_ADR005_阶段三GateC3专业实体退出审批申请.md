---
title: GeneData ADR-005 第三阶段 Gate C3 专业实体退出实施前审计与审批申请
status: draft
owner: 徐杨珂
last_reviewed: 2026-12-01
supersedes: null
---

# GeneData ADR-005 第三阶段 Gate C3 专业实体退出实施前审计与审批申请

## 1. 当前结论

C3 旧专业实体删除仍处于实施前审计，尚未批准，也未创建删除 migration。C3 Registry 前置能力已于 2026-12-01 获批并在本地实现，正在进行独立交付评审；这不等于批准旧表删除。

C2 已在 commit `4af4bec5fb165c024199d57246e310f5860ccf2c` 独立提交并推送，GeneData CI run `46375027052` 的 Django 与前端 job 均成功，HEAD 与上游分歧为 `0 0`。开发和生产数据库均未执行 C1、C2 migration，生产尚未部署。

当前 HEAD 的活动运行代码已经不再导入 C3 的五个候选旧模型，删除顺序也已明确；但替代语义尚未全部闭合，因此目前只允许完成审计和补齐设计前置项，不允许新增 `0035` 删除 migration。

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

基于 commit `4af4bec5fb165c024199d57246e310f5860ccf2c`：

- `files/services/`、`files/management/`、活动 URL 和 admin 不再导入或查询五个候选模型；
- Gate A3 的负向回归测试继续保留旧模型名称，防止活动运行模块重新导入；
- 仍直接构造旧对象的测试只有 `test_legacy_models_and_api.py` 和 `test_external_accession_mapping_models.py`；
- `test_phase3_gate_a1_route_retirement.py` 仅导入 `Accession` 以验证旧 admin 未注册，需要改为不依赖模型存在的静态/注册表断言；
- 历史 migration、历史报告和治理文档中的旧名称必须保留，不属于活动调用。

因此，运行调用面已经满足删除前提；剩余工作集中在替代语义、测试和 schema 退出。

## 4. 已闭合的替代能力

1. `Sample`：`sample/basic_sample` Context Profile 已登记，`biosample` 命名空间、Context 写入、关系、授权和查询已有测试。
2. `Assembly`：`sequence/reference_genome` DataAsset Profile、`assembly_accession` 命名空间、文件成员和查询能力已经存在。
3. `Annotation`：`feature/genome_annotation` DataAsset Profile、`uses_reference`、JBrowse 和 Feature Index 已使用 DataAsset 路径。
4. 纯外部编号：`ExternalIdentifier` 已提供规范化、唯一性、授权和审计能力；当前 Registry 已登记 BioProject、BioSample、Assembly accession、SRA run 和 DOI。

## 5. 尚未闭合的替代语义

### 5.1 Accession 材料/来源事实

旧 `Accession` 不只是一个外部编号，还保存 `genetic_stock_id`、`sub_population`、`country`、`region`、经纬度和描述，并关联 `Species`。当前只有 `subject/basic_subject`、`sample/basic_sample`、`experiment/basic_experiment` 三类 Context Profile；其中没有一个完整表达上述材料/来源事实。

不能把这些字段简单塞进自由 metadata，也不能声称它们已由 `ExternalIdentifier` 替代。建议在 C3 删除审批前，单独批准一个通用的材料类 Context Profile，例如 `material/basic_material`，用于表达品系、种质、菌株、细胞系等可复用科研材料；字段和关系由版本化 schema 约束。是否继续使用 `Species` 关系，或改为受控物种/分类标识，也必须在该 Profile 设计中明确。

### 5.2 AccessionExternalMapping 混合事实

旧 `AccessionExternalMapping` 同时混放外部编号、测序策略、仪器、FASTQ URL 和 MD5。目标结构中的归属应拆开：

- BioProject、BioSample、Assembly accession、SRA run 等进入对应 `ExternalIdentifier` 命名空间；
- library strategy、platform、instrument 进入相应 DataAsset Profile metadata；
- FASTQ 文件及校验值由 `DataFile + AssetFileMembership` 承载；
- 当前 Registry 尚未登记通用的 SRA experiment 等命名空间，不能将未知编号强行标成已有类型。

新仓不迁移旧业务记录，因此 C3 不需要为旧行编写回填；但在删除旧模型前，必须明确未来新数据的录入去向，并用 Registry 与测试证明，不得留下“以后随便放 metadata”的空白。

## 6. C3 批准前必须完成

1. 批准 Accession 对象语义的归属：建议新增通用材料类 Context Profile，而不是扩展固定专业表；
2. 明确材料与物种/分类信息的表达方式；
3. 明确 SRA experiment 等尚未登记的外部编号是否本批补入 Namespace Registry，未知编号不得冒用已有 namespace；
4. 为新增或调整的 Registry 规则补充写入、校验、查询和授权测试；
5. 将两个旧专业模型测试转换为新 Context/DataAsset/ExternalIdentifier 回归，保留 Gate A 负向导入测试；
6. 完成上述前置项的独立评审后，再由用户明确批准 C3 删除实施。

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

该设计及通用 `allowed_asset_profiles` Namespace 约束已经获得实施批准。当前本地实现已完成 Registry、通用 service 和定向回归测试；尚未完成独立提交、推送和远程 CI。必须先完成 Registry 前置能力的独立交付评审、提交、推送和 CI，才能重新评估 C3 删除条件。

## 9. 当前审批状态

**状态：C3 已进入实施前审计，暂不具备删除实施批准条件。**

材料类 Context Profile 与混合外部事实的设计、技术评审和本地 Registry 前置实现已经完成。下一步是完成独立交付评审、提交、推送和远程 CI；在其收口前，不申请“正式批准并实施 C3 旧模型删除”。
