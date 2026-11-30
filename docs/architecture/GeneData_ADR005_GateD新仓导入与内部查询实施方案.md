---
title: GeneData ADR-005 Gate D 新仓导入与内部查询实施方案
status: active
owner: GeneData maintainers
last_reviewed: 2026-11-27
supersedes: null
---

# Gate D 新仓导入与内部查询实施方案

## 1. 目标和当前状态

Gate D 只完成两项开发能力：新仓批次导入、受权内部查询，并据此完成 ADR-005 第二阶段代码收口。

当前 **D0-D3 的开发、独立评审、修复、提交、推送和远程 CI 已完成**。Gate D 交付 commit 为 `33dfb97`；GitHub Actions `GeneData CI #51` 已成功完成 Django checks and tests 与 Frontend behavior and build。没有生产部署、旧数据迁移、正式 API、前端切换或旧表删除。

## 2. 不可越过的边界

- 重构现有 `import_data_batch`，不创建 `v2`、转换器或长期兼容入口。
- 新入口不得读写 `Dataset`、`FileRelation`、`Accession`、`Sample`、`Assembly`、`Annotation`。
- 不扫描旧 `manual_files`；只接收显式批次目录及其 `files/` 内文件。
- 只通过现有 Project、ContextEntity、DataAsset、ExternalIdentifier 写服务建立新核心事实。
- `DataFile` 仍是物理文件唯一事实来源；导入只建立 `AssetFileMembership`，不得创建新物理文件模型。
- 本 Gate 不增加 URL、serializer、正式 API、页面或前端调用。

## 3. 固定批次结构

批次根目录必须包含 `batch.yaml`、`metadata/` 和 `files/`。`batch.yaml` 仅接受 `batch_id`、`source`、`source_version`、可选 `description`；命令行显式给出执行用户。

`metadata/` 接受以下固定 TSV，未使用的清单可以省略：

| 顺序 | 文件 | 必填列 | 作用 |
| --- | --- | --- | --- |
| 1 | `projects.tsv` | `project_code`, `project_name`, `description` | 创建或严格复用 Project |
| 2 | `contexts.tsv` | `context_code`, `project_code`, `context_type_key`, `profile_key`, `name`, `description`, `metadata_json` | 创建或严格复用上下文 |
| 3 | `context_relations.tsv` | `source_context_code`, `relation_type`, `target_context_code` | 建立上下文关系 |
| 4 | `files.tsv` | `file_key`, `relative_path`, `sha256`, `md5`, `description` | 校验并登记批次文件 |
| 5 | `assets.tsv` | `asset_code`, `project_code`, `data_type_key`, `profile_key`, `name`, `version`, `visibility`, `description`, `metadata_json` | 创建或严格复用 DataAsset |
| 6 | `asset_files.tsv` | `asset_code`, `file_key`, `file_role`, `position`, `is_primary` | 建立文件成员关系 |
| 7 | `asset_contexts.tsv` | `asset_code`, `context_code`, `relation_type`, `position` | 建立资产上下文关系 |
| 8 | `asset_relations.tsv` | `source_asset_code`, `relation_type`, `target_asset_code` | 建立资产关系 |
| 9 | `external_identifiers.tsv` | `target_kind`, `target_code`, `namespace_key`, `display_value` | 建立受 Registry 约束的外部标识 |

`relative_path` 必须相对 `files/`，禁止绝对路径和目录逃逸。`metadata_json` 必须是 JSON 对象。布尔值只接受 `true` 或 `false`；位置必须是非负整数。未知清单、重复表头、重复业务键和空必填值均阻断整个批次。

## 4. 导入语义

命令保留名称 `import_data_batch`，模式固定为 `--dry-run` 或 `--apply`，并要求 `--username`。

- dry-run 执行与 apply 相同的 Registry、权限、文件、校验值和关系验证，但事务最终回滚，数据库零写入。
- apply 在写入前重新验证；整个批次使用一个外层事务，任一行失败则不得留下半个资产。
- 已存在对象只有在固定字段、Profile、metadata 和关系内容一致时才复用；同一业务编码但内容不同必须报告冲突。
- apply 重复执行同一批次必须得到相同事实，不重复创建对象、关系或成员。
- 文件必须存在且 SHA-256 匹配；如提供 MD5，也必须匹配。报告不得输出数据库密码或文件内容。
- 报告至少包含摘要、逐清单计数、错误/冲突、源清单 SHA-256、代码 commit 和执行模式。

## 5. 内部查询契约

建立一个内部 DataAsset 查询服务，供管理命令、JBrowse 和后续阶段四 API 复用。查询入口先调用 `filter_visible_data_assets`，再进行筛选和分页。

允许的筛选维度为 `asset_code`、Project、DataType/Profile、ContextEntity 和 ExternalIdentifier。返回内容只含通用资产字段、经再次授权的关系端点、上下文投影、文件成员的 `file_code/file_role/position/is_primary` 和外部标识；禁止返回 `file_path`。

分页必须发生在授权过滤之后。正向和反向资产关系均逐端点授权；上下文和文件成员使用现有访问服务重新校验。查询代码不得访问旧模型或旧关系表。

## 6. 实施分段和完成标准

### D0：输入冻结（已完成）

- 固定清单、命令、事务、幂等、报告和查询边界。
- 纠正 Gate C 已提交、推送和 CI 通过的事实记录。

### D1：新仓导入（独立评审与修复完成）

- 重构 `ingestion/batch.py` 和 `import_data_batch.py` 为唯一新仓入口。
- 覆盖 dry-run 零写入、apply、重复 apply、整批回滚、文件越界/缺失/校验失败、Profile/关系/权限冲突。
- 用 SQL 捕获测试证明运行路径不访问旧六类模型表。

本地实现已重构唯一 `import_data_batch` 入口和批次解析器。独立评审发现并修复重复业务键、复用权限、Registry 快照一致性、DataFile 内容冲突和审计计数问题；补充未授权复用、跨项目关系及晚失败整批回滚测试。D1 目标回归 10 项通过。该结果不代表生产部署或真实数据验收。

### D2：内部查询（最终独立评审完成）

- 增加唯一内部查询 service，不增加网络接口。
- 覆盖私有、内部、公开资产，非成员、分页、Context、ExternalIdentifier、正反向关系和文件成员授权。
- 证明响应不含绝对路径，查询不访问旧表。

已新增唯一内部查询 service，授权过滤先于筛选和分页，并对文件、Context、正反向资产关系逐项重新授权。首轮安全评审发现并修复匿名访问公开 released 资产时返回完整 metadata 的问题，现按 Profile `public_metadata_fields` 投影；最终独立评审未再发现阻断问题。D1+D2 目标回归 14 项通过；完整 `files` 测试 602 项通过、2 项按环境跳过。尚未增加 API、URL 或前端入口。

### D3：阶段二收口（开发与 CI 收口完成，生产尚未部署）

- 运行目标测试、完整 `files` 测试、Django check、migration 漂移检查和前端 CI 基线。
- 独立评审导入事务、授权、路径、校验值、幂等和旧表 SQL 边界。
- 更新活动文档并记录“本地/CI 完成、生产未部署”；提交、推送和远程 CI 需用户另行明确授权。

D3 收口评审记录见 `docs/audits/GeneData_ADR005_GateD阶段二收口评审_20261130.md`。后端完整测试、Django/migration/生产设置检查、前端行为测试与构建均已完成；Gate D 已通过 commit `33dfb97` 独立提交并推送，远程 `GeneData CI #51` 成功。该结果只表示开发与 CI 收口，不代表生产部署。

## 7. 明确不在 Gate D 完成的事项

旧生产数据转换、`manual_files` 扫描、正式 API/前端、生产 migration、部署、真实数据验收、旧表/旧命令删除，均不属于 Gate D。旧入口的最终退役由后续阶段和独立正向 migration 决定。
