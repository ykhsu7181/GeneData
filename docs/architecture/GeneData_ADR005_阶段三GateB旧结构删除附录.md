---
title: GeneData ADR-005 第三阶段 Gate B 旧结构删除附录
status: draft
owner: 徐杨珂
last_reviewed: 2026-11-30
supersedes: null
---

# GeneData ADR-005 第三阶段 Gate B 旧结构删除附录

## 1. 用途与审批边界

本文基于 commit `1a1798b69b2c97c812fd0365ef7b560615489ff7`，为 Gate C 的四个正向 schema 退出批次提供逐项删除卡片。用户于 2026-11-30 正式批准其中的 C1 批次；其余内容仍为待审批卡片。该批准只授权 C1 本地实施，不授权 C2-C4、生产 migration 或其他生产操作。

旧生产业务数据和关系不迁入新仓。历史 migration、历史报告和恢复证据永久保留；后续只允许新增正向 migration，不得改写历史 migration。

## 2. 当前 HEAD 共同证据

| 检查面 | 当前事实 |
| --- | --- |
| 后端活动入口 | Gate A 已注销旧 API、view、serializer、service 和旧命令 |
| 前端活动入口 | Gate A 已删除旧路由、页面、导航和 API client |
| 运行调用者 | 排除 `models.py`、历史 migration、测试和文档后，没有代码导入或查询本附录中的旧 model |
| 字段调用者 | 运行代码没有读取 `DataFile.dataset`、旧文件授权/发布字段、`Project.owner` 或 `AnnotationFeatureIndex.annotation`；`data_asset_service.py` 使用的是 `DataAsset.published_at`，不是待删字段 |
| 测试调用者 | 仍有旧 model 自身测试、过渡约束测试和防回归测试；各批次必须按卡片处理，不得简单全删 |
| 替代主链路 | `DataAsset`、`AssetFileMembership`、`ContextEntity`、`AssetContextLink`、`DataAssetRelation`、`ExternalIdentifier`、`ProjectMembership` 和唯一授权 service |
| 数据策略 | 新仓从空库开始，不执行旧业务数据回填；Gate D 在独立空 MySQL 8.0 验证完整 migration 链 |

“运行调用者为零”不包括必须保留的历史 migration 和文档文字，也不要求删除用于防止旧路径复活的负向回归测试。

## 3. C1 删除卡片：过渡字段退出

### 3.1 候选与依赖

| 候选 | 现有依赖 | 替代事实来源 | 预期正向操作 | 测试处置 |
| --- | --- | --- | --- | --- |
| `AnnotationFeatureIndex.annotation` | 指向旧 `Annotation`；与 `annotation_asset` 受 `annotation_index_single_target` 约束 | `AnnotationFeatureIndex.annotation_asset -> DataAsset` | 先移除旧二选一约束，再删除 `annotation`，最后把 `annotation_asset` 改为必填并建立相应约束 | 删除旧 Annotation 目标测试；保留 DataAsset 目标、唯一目标、索引和 Feature 回归 |
| `DataFile.dataset` | `PROTECT -> Dataset` | `AssetFileMembership` | 删除外键和字段 | 将旧 Dataset 文件归属测试改为资产成员关系测试 |
| `DataFile.access_level` | 旧文件级授权字段 | `DataAsset.visibility/status`、Project 成员和唯一授权 service | 删除字段及仅服务该字段的常量/choices | 删除旧字段默认值测试；保留“授权只由资产及成员关系决定”的测试 |
| `DataFile.publication_status` | 旧文件级发布字段 | `DataAsset.status/published_at` | 删除字段及常量/choices | 同上 |
| `DataFile.published_at`、`published_by` | 旧文件级发布时间和用户外键 | `DataAsset.published_at`、生命周期审计事件 | 删除字段 | 确认 DataAsset 发布时间和审计测试继续通过 |
| `Project.owner` | 无授权作用的字符串 | `ProjectMembership(role=owner)` | 删除字段 | 删除构造中的旧字符串；保留所有者不可被降级/删除等成员关系测试 |

### 3.2 影响和回滚边界

- API、前端、JBrowse、导入和内部查询已经不读取这些字段；删除后不得新增 fallback。
- `DataFile.availability_status`、校验值、物理路径事实和 `AssetFileMembership` 必须保留。
- `AnnotationFeatureIndex` 与 `AnnotationFeature` 必须保留；本卡只移除旧 Annotation 外键。
- migration 应先检查开发/验收数据库中不存在 `annotation_asset_id IS NULL` 的新索引记录；发现旧记录时停止，不在 schema migration 内回填。
- 尚未部署的 C1 可回退代码和 migration；已应用的破坏性 migration 只能依靠已验证备份或新的前向恢复 migration，不能自动重建旧值。

**技术评审建议：**通过。**审批状态：已于 2026-11-30 正式批准；commit `2e7cdda` 已独立提交并推送，GeneData CI #53 成功；开发和生产数据库均未应用 migration。**

## 4. C2 删除卡片：旧关系和 Dataset 身份退出

### 4.1 候选与依赖

| 候选 | 删除前置 | 替代事实来源 | 测试处置 |
| --- | --- | --- | --- |
| `DatasetAccession` | 无活动调用；与 `Dataset`、`Accession` 均为 CASCADE | `ExternalIdentifier`、`AssetContextLink` 或明确的 `DataAssetRelation` | 删除旧关系模型测试 |
| `FileRelation` | 文件写入和导入已不再创建；只剩测试证明“不创建” | `AssetFileMembership`；资产间依赖使用 `DataAssetRelation` | 将 `import_data_batch` 的 ORM 断言改为 schema/运行 SQL 不触及旧表的负向回归 |
| `DataAssetAccession` | 无活动调用 | 外部编号用 `ExternalIdentifier`；对象上下文用 `ContextEntity` | 删除固定关系模型测试，保留通用 Identifier/Context 测试 |
| `DataAssetSample` | 无活动调用 | `AssetContextLink -> ContextEntity(sample)` | 同上 |
| `DataAssetAssembly` | 无活动调用 | Assembly 作为 Reference Genome `DataAsset`，关系由 `DataAssetRelation` 表达 | 同上 |
| `DataAssetAnnotation` | 无活动调用 | Annotation 本身作为 `DataAsset`；相关关系由 `DataAssetRelation` 表达 | 同上 |
| `Dataset` | 必须先完成 C1 的 `DataFile.dataset` 退出，并先删除 `DatasetAccession` | `DataAsset` | 删除 Dataset 类型/模型测试；保留 DataAsset/Profile 类型扩展测试 |

### 4.2 顺序和回滚边界

同一 C2 交付内也必须按依赖排序：先删除五张关系表及 `FileRelation`，再删除 `Dataset`。不得把 C2 与 C1、C3 或 C4 合并成一个 migration。旧数据不复制到新表，因为新仓采用空库策略。

**技术评审建议：**C1 已完成独立交付，C2 前置条件满足。**审批状态：用户已于 2026-11-30 正式批准；本地实现、测试和独立交付评审完成，待提交、推送和远程 CI；开发和生产数据库均未执行 migration。**

## 5. C3 删除卡片：旧专业实体退出

### 5.1 候选与替代

| 候选 | 现有外键依赖 | 替代事实来源 | 删除顺序 |
| --- | --- | --- | --- |
| `AccessionExternalMapping` | `CASCADE -> Accession` | `ExternalIdentifier`；类型特有描述进入受版本化 Profile 约束的 metadata | 先删 |
| `Sample` | 可选 `PROTECT -> Accession`；C2 前还有 `DataAssetSample` | `ContextEntity(context_type_key=sample)`、`ExternalIdentifier` | C2 后删除 |
| `Annotation` | `CASCADE -> Assembly/Accession`；C1 前还有索引旧外键，C2 前还有固定关系 | Annotation `DataAsset`、`uses_reference` 资产关系、`AnnotationFeatureIndex.annotation_asset` | C1/C2 后先于 Assembly 删除 |
| `Assembly` | `CASCADE -> Accession`；被 Annotation 引用 | Reference Genome `DataAsset`、`ExternalIdentifier` | Annotation 后删除 |
| `Accession` | 被 Mapping、Sample、Assembly 以及 C2 前的关系表引用 | 需要对象语义时用 `ContextEntity`，纯外部编号用 `ExternalIdentifier` | 最后删除 |

`Species` 不在本卡范围内，不因删除旧专业实体自动退出。专业事实不是丢弃，而是在新仓录入时进入 DataAsset、ContextEntity、ExternalIdentifier 和版本化 Profile；本阶段不迁移旧记录。

### 5.2 测试与回滚边界

- 删除旧专业模型自身测试和仅构造旧对象的测试夹具；
- 保留并加强 Sample Context、Reference Genome/Annotation DataAsset、外部编号、`uses_reference`、JBrowse 和 Feature Index 回归；
- Gate A 的“活动运行模块不得重新导入旧 model”负向测试继续保留，并在模型删除后增加最终 schema 不含旧表的断言；
- 已应用后不能依靠 reverse migration 恢复旧专业数据，恢复边界与 C1 相同。

**技术评审建议：**在 C1、C2 完成后，可按上述依赖进入 C3 单独审批。**审批状态：待用户批准。**

## 6. C4 删除卡片：旧 Token 退出

### 6.1 候选与边界

候选为 `DataAccessToken` model、表、旧 scope 常量和只验证该旧模型的测试。Gate A 已删除旧认证类、throttle、签发/列出/撤销命令及 API，运行调用者为零。现存测试只证明旧 token model 的签发/哈希行为，以及旧 token 不得成为新仓 principal。

本批次不设计或补建新 Token。第四阶段或独立 ADR 在需要机器访问时重新确定主体、scope、撤销、轮换和审计规则；不得为了保留未来可能性而留下当前旧表。

### 6.2 测试与回滚边界

- 删除旧 token model 行为测试；
- 将“旧 token 不可作为新仓主体”改成静态/结构性防回归，确保授权 service 不接受 token 参数或旧认证类；
- 用户会话和 ProjectMembership 授权测试必须继续通过；
- C4 单独 migration、单独评审，不与 C1-C3 合并。

**技术评审建议：**可独立进入 C4 审批，但实施顺序仍放在 C1-C3 之后。**审批状态：待用户批准。**

## 7. 每个 Gate C 批次的强制完成标准

每个批次只有同时满足以下条件才可提交：

1. 用户明确批准该批次；
2. 新增正向 migration，未修改任何历史 migration；
3. model、constraint、索引、测试和文档在同一批次内一致；
4. 目标旧结构的活动运行调用者为零，测试调用者已按卡片处置；
5. `python manage.py check`、`makemigrations --check --dry-run files`、相关定向测试和 `python manage.py test files --noinput` 通过；
6. 对应 migration 在非生产空库或一次性测试库完成前滚验证；
7. 记录已应用 migration 后只能由备份或前向修复恢复的边界；
8. 显式暂存本批次文件，独立提交、推送并等待远程 CI。

## 8. Gate B 结论

四个批次的依赖、替代、测试和恢复边界已经明确。C1 已完成独立提交、推送和 CI；C2 已获批并完成本地实现、测试和独立交付评审，尚待提交、推送和远程 CI；C3-C4 仍须分别批准，不能直接执行全部删除。
