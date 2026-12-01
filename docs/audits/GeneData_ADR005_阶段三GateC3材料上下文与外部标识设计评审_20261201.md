---
title: GeneData ADR-005 第三阶段 Gate C3 材料上下文与外部标识设计评审
status: reference
owner: 徐杨珂
last_reviewed: 2026-12-01
supersedes: null
---

# GeneData ADR-005 第三阶段 Gate C3 材料上下文与外部标识设计评审

## 1. 评审结论

修订后的设计技术评审通过，可以作为 C3 Registry 前置能力的审批输入。

设计没有新增核心表、字符串多态关系、自由 metadata 或第二套文件事实来源；材料继续由 `ContextEntity + Profile` 表达，文件继续由 `DataFile + AssetFileMembership` 表达，外部编号继续由受 Registry 约束的 `ExternalIdentifier` 表达。

本评审不批准修改 Registry、删除旧模型、创建 migration、操作数据库或部署生产。

## 2. 评审范围

- `material/basic_material` 的职责和 metadata schema；
- 物种/分类信息的归属；
- Sample、Reference Genome 与 Material 的关系；
- BioProject、BioSample 与 SRA Study/Sample/Experiment/Run 的目标对象；
- Registry 版本、唯一性、授权、隐私和测试边界；
- 与 ADR-005、Gate C3 和当前通用 service 的一致性。

## 3. 发现及设计修订

### 3.1 高风险：不能把 Taxonomy ID 直接挂到每个 Material

`ExternalIdentifier(namespace_key, normalized_value)` 当前具有全局唯一约束。同一物种可对应多个材料，若每个 material 都保存同一个 NCBI Taxonomy ID，会发生唯一性冲突；该编号识别的也是 taxon，而不是 material。

**处置：已修订。** 第一阶段把科学名和可选 taxonomy authority/id 放入严格、版本化的 `taxon` metadata 快照，不建立伪 ExternalIdentifier。共享 Taxon Catalog 延后到独立 ADR。

### 3.2 中风险：不能原地修改已固化 Profile

直接给 `sample/basic_sample@1.0.0` 或 `reference_genome@3.0.0` 增加规则会改变已记录 digest，导致历史记录无法按创建时契约解释。

**处置：已修订。** 新增 `sample/basic_sample@2.0.0` 和 `sequence/reference_genome@4.0.0`，历史版本保留，只更新 current version 指针。

### 3.3 中风险：只新增 Material Profile 不能替代旧关系

原 `Sample -> Accession` 和 `Assembly -> Accession` 不只是字段集合，还表达科研对象关系。若只建立 material profile，删除旧模型后这些关系会丢失。

**处置：已修订。** Sample 使用新版 `collected_from` 指向 Material；Reference Genome 使用新增 `about_material` 指向 Material。Annotation 继续通过 `uses_reference` 获取参考基因组，不重复保存材料关系。

### 3.4 中风险：SRA 编号不能全部挂到 DataAsset

NCBI SRA 将 Study、Sample、Experiment、Run 区分为不同层级。Experiment 主要描述 sample、library、strategy、layout 和 instrument，Run 才对应实际测序数据。

**处置：已修订。** SRA Study 归 Project，SRA Sample 归 Sample Context，SRA Experiment 归 Experiment Context，SRA Run 归原始测序 DataAsset；BioProject、BioSample 和 Assembly accession 继续使用现有目标。

### 3.5 中风险：Species 与新材料事实可能形成双事实来源

若新写入同时维护旧 `Species` 外键和 material taxon metadata，会形成两份活动事实来源。

**处置：已修订。** 新仓不再向 `Species` 写入材料/资产事实；它暂时只作为无活动调用的遗留结构保留，删除必须另行审批。新材料只使用 Profile 契约。

### 3.6 低风险：来源坐标不应默认公开

精确位置可能涉及人类样本、濒危物种或未公开采样点。

**处置：已修订。** 首版公开字段只包含 `material_type` 和 `taxon`，坐标、地区、亚群体和内部标签默认不公开，仍受 Project 授权保护。

## 4. 与现有实现的可行性核对

| 设计要求 | 当前通用能力 | 结论 |
| --- | --- | --- |
| 新 Context 类型/Profile | Registry 按 `context_type_key/profile_key/version` 加载 | 可配置实现 |
| 严格 metadata | JSON Schema validator + `additionalProperties: false` | 可配置实现 |
| Sample 指向 Material | `ContextRelation` + source Profile 目标约束 | 可配置实现；同 Project |
| Reference Genome 指向 Material | `AssetContextLink` + Relation Registry + Asset Profile | 可配置实现；同 Project |
| SRA Namespace | Namespace Registry 的 pattern、normalization、目标类型白名单 | 可配置实现 |
| 外部编号唯一性 | 数据库全局唯一约束 | 保持不变 |
| Profile 历史解释 | version + digest + Git 中历史条目 | 必须新增版本，禁止覆盖 |

没有证据表明需要新增 Material 专用 model、service 或 API 分支。若实施中出现该需求，应停止并重新评审，而不是扩大本次范围。

## 5. 剩余限制

1. Profile 中的 taxon 是版本化分类快照，不提供分类树、同义名合并或全局 Taxon Catalog；
2. Context 与 AssetContext 关系目前只能同 Project；本方案不扩大跨 Project 共享；
3. 旧 `Species` 的最终删除尚未审批；
4. FASTQ 来源 URL 的长期来源证据属于后续导入/血缘设计，不在 ExternalIdentifier 中解决；
5. 本轮没有修改 Registry，也没有运行代码测试。

这些限制均已在主设计中显式说明，不阻断 Registry 前置能力的后续审批。

## 6. 完成标准评审

主设计列出的验收项覆盖：Schema 正反例、关系目标和项目边界、Namespace 格式和目标、唯一性、授权、状态、审计、查询、导入及完整回归。实施必须同时保留旧版本条目并验证 current version 切换。

评审结论：**设计通过，等待用户单独批准 C3 Registry 前置能力实施；C3 旧模型删除仍未批准。**

## 7. 批准后的补充发现与处置

实施前核对发现，原 Namespace Registry 只能限制目标大类为 `data_asset`，不能继续区分原始测序与参考基因组 Profile。若直接沿用 `sra_run@1.0.0` 和 `assembly_accession@1.0.0`，两类编号都可被写到任意 DataAsset，不能满足本设计的目标语义。

用户于 2026-12-01 单独批准增加通用 `allowed_asset_profiles` Namespace 约束。处置边界为：

- 该字段为可选通用合同，不包含 SRA、assembly 或 material 专用代码分支；
- 声明该字段时，Namespace 必须允许 `data_asset` 目标，且引用的 Profile 必须已登记；
- `sra_run@2.0.0` 仅允许 `sequence/raw_read_collection`；
- `assembly_accession@2.0.0` 仅允许 `sequence/reference_genome`；
- v1 条目、原 digest 和精确解析能力保持不变；
- DataAsset 切换 Profile 时必须重新校验已有外部编号，避免切换后形成非法组合。

该补充处置修复了原设计评审遗漏，不扩大到旧模型删除、migration、API、前端、数据库或生产操作。
