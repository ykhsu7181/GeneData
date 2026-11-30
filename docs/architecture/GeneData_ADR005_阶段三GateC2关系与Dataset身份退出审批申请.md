---
title: GeneData ADR-005 第三阶段 Gate C2 关系与 Dataset 身份退出审批及实施记录
status: active
owner: 徐杨珂
last_reviewed: 2026-11-30
supersedes: null
---

# GeneData ADR-005 第三阶段 Gate C2 关系与 Dataset 身份退出审批及实施记录

## 1. 批准与实施结论

C1 已在 commit `2e7cdda4734ffbe56040f9652827c7ac5224e04f` 独立提交并推送，GeneData CI #53 成功，本地与远程分歧为 `0 0`。用户于 2026-11-30 正式批准 C2 本地实施。

C2 已按批准范围完成本地 model、正向 migration 和测试调整，独立交付评审通过。当前尚未提交、推送或运行远程 CI，也未在开发或生产数据库执行 migration。

## 2. 批准实施范围

C2 只退出以下旧关系和旧 Dataset 身份：

1. `DatasetAccession`；
2. `FileRelation`；
3. `DataAssetAccession`；
4. `DataAssetSample`；
5. `DataAssetAssembly`；
6. `DataAssetAnnotation`；
7. `Dataset`。

删除顺序必须是：先删除六张关系表，再删除 `Dataset`。`DataFile.dataset` 已在 C1 退出，因此不再阻挡 Dataset 删除。

## 3. 当前 HEAD 证据

基于 commit `2e7cdda` 的扫描结果：

| 候选 | 活动运行调用者 | 仍存在的测试调用者 | 替代事实来源 |
| --- | --- | --- | --- |
| `DatasetAccession` | 0 | 旧模型测试、Gate A 防回归字符串 | `ExternalIdentifier`、`AssetContextLink`、明确的 `DataAssetRelation` |
| `FileRelation` | 0 | 旧模型测试、导入命令“不创建旧关系”断言、Gate A 防回归字符串 | 文件成员使用 `AssetFileMembership`；资产依赖使用 `DataAssetRelation` |
| `DataAssetAccession` | 0 | 固定关系模型测试、Gate A 防回归字符串 | 外部编号使用 `ExternalIdentifier`，对象语义使用 Context/Relation |
| `DataAssetSample` | 0 | 固定关系模型测试、Gate A 防回归字符串 | `AssetContextLink -> ContextEntity(sample)` |
| `DataAssetAssembly` | 0 | 固定关系模型测试、Gate A 防回归字符串 | Reference Genome `DataAsset` 和 `DataAssetRelation` |
| `DataAssetAnnotation` | 0 | 固定关系模型测试、Gate A 防回归字符串 | Annotation `DataAsset` 和 `DataAssetRelation` |
| `Dataset` | 0 | Dataset/关系模型测试和少量旧测试夹具 | `DataAsset` |

历史 migration、历史报告和文字说明中的名称继续保留，不属于活动调用者。

## 4. 实施方式

本次新增一个 C2 正向 migration：`0034_phase3_c2_remove_legacy_relations_and_dataset`：

1. 在任何 `DeleteModel` 前检查七张候选表均为空；只要任一表存在记录，migration 立即停止并报告表名及数量；
2. 不做旧数据回填、复制、猜测或级联清理；
3. 先 `DeleteModel` 六张关系表，再 `DeleteModel Dataset`；
4. 不修改 `0001` 至 `0033` 历史 migration；
5. 不把 C3 专业实体或 C4 Token 混入该 migration。

空表停止条件用于防止将 C2 误应用到仍含旧业务数据的数据库。新仓空库完整 migration 链应正常通过。

## 5. 测试处置

- 删除只验证 Dataset、DatasetAccession 和四张固定专业关系本身的旧模型测试；
- 将 `import_data_batch` 对 `FileRelation.objects.exists()` 的断言改为最终 schema 不含旧表、运行 SQL 不触及旧表的负向回归；
- 保留 Gate A 的运行模块不得重新导入旧 model 的防回归测试；
- 保留并加强 DataAsset、AssetFileMembership、Context/Relation、ExternalIdentifier、导入和内部查询测试；
- 新增 migration 空表允许、非空表阻断和最终模型字段/表退出测试；
- 运行 Django check、migration 漂移检查、C2 定向测试和完整 `files` 测试。

本地实施结果：

- `python manage.py check`：通过；
- `python manage.py makemigrations --check --dry-run files`：通过，无模型漂移；
- C2 相关定向测试：39 项通过；
- `python manage.py test files --noinput`：236 项通过，1 项既有跳过；
- 测试期间出现 3 项既有 MySQL 能力警告，不是 C2 新增失败。

## 6. 明确不包含

C2 不删除或修改：

- `DataFile`、`AssetFileMembership`、`DataAsset`；
- `Accession`、`Sample`、`Assembly`、`Annotation` 或 `AccessionExternalMapping`；
- `Species`；
- `DataAccessToken`；
- Context、Relation、ExternalIdentifier、ProjectMembership、Registry 或 Annotation Feature；
- API、前端、依赖、生产配置和生产数据；
- 任何历史 migration。

## 7. 回滚与交付边界

- 未应用 migration 时可回退 C2 commit；
- migration 已应用后，旧关系和 Dataset 数据不能由反向 migration 自动恢复，只能使用经验证备份或新的前向恢复 migration；
- 本地开发完成后必须独立评审、显式暂存、独立提交推送并等待远程 CI；
- 不在开发或生产数据库执行 migration，除非后续获得单独部署批准。

## 8. 批准记录与后续边界

2026-11-30，用户正式批准：**按本文范围在本地实施 Gate C2，新增独立正向 migration 和对应测试。**

本次批准不包括 C3、C4、开发或生产数据库 migration、生产部署、旧数据迁移或任何真实数据删除。C2 独立交付评审已经通过，可以单独提交、推送并运行远程 CI。
