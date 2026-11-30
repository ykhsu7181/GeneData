---
title: GeneData ADR-005 第三阶段 Gate C2 关系与 Dataset 身份退出交付评审
status: reference
owner: 徐杨珂
last_reviewed: 2026-11-30
supersedes: null
---

# GeneData ADR-005 第三阶段 Gate C2 关系与 Dataset 身份退出交付评审

## 1. 评审结论

C2 独立交付评审通过，无剩余阻断项。实现范围与批准卡片一致，可以仅暂存 C2 代码、测试和治理文档，独立提交、推送并运行远程 CI。

本结论不授权在开发或生产数据库执行 migration，不表示生产部署完成，也不批准 C3 或 C4。

## 2. 评审范围

- `files.models` 退出 `Dataset`、`DatasetAccession`、`FileRelation`、`DataAssetAccession`、`DataAssetSample`、`DataAssetAssembly` 和 `DataAssetAnnotation`；
- 新增正向 migration `0034_phase3_c2_remove_legacy_relations_and_dataset`；
- 删除只验证上述旧模型的测试，调整仍有价值的混合测试；
- 新增 migration 守卫和最终 schema 回归测试；
- 更新 C2 审批、实施方案、删除卡片和活动文档状态。

## 3. 发现与修复

评审发现并已修复两项问题：

1. 空表检查最初使用默认 manager，未显式绑定当前 migration 数据库。现已使用 `schema_editor.connection.alias`，防止多数据库环境误查默认库，并增加别名断言；
2. 模型删除曾带入两处无关空行变化，已恢复，避免无关格式改动进入 C2 提交。

修复后未发现新的高、中、低风险交付问题。

## 4. 数据安全与 migration 顺序

- `RunPython` 是 `0034` 的第一项操作；
- 守卫逐一检查七张候选表，只要任一表非空就报告表名和数量并在任何 `DeleteModel` 前停止；
- 删除顺序为六张关系表在前、`Dataset` 在后；
- migration 不回填、不复制、不猜测旧数据，也不修改历史 migration；
- 空库测试链已实际创建并销毁测试数据库，证明最终 schema 可从完整 migration 链建立；
- 开发和生产数据库均未执行 `0034`。

## 5. 调用面与替代结构

活动运行代码不再导入 C2 旧模型。旧名称只允许出现在历史 migration、退役防回归集合和 C2 migration/测试中。

以下新核心结构保持不变并由回归测试确认存在：

- `DataAsset`；
- `AssetFileMembership`；
- `AssetContextLink`；
- `DataAssetRelation`；
- `ExternalIdentifier`。

`DataFile` 和 C3 专业实体未被删除；C4 Token 也未修改。

## 6. 验证证据

- `python manage.py check`：通过；
- `python manage.py makemigrations --check --dry-run files`：通过，无模型漂移；
- 修复后 C2 定向测试：29 项通过；
- `python manage.py test files --noinput`：236 项通过，1 项既有跳过；
- `git diff --check`：通过，仅有 Windows 换行提示；
- 测试期间出现 3 项既有 MySQL 能力警告，不是 C2 新增失败。

前端未修改，因此未重复运行前端测试；最终以远程 CI 的后端和前端 job 为交付门槛。

## 7. 交付边界

允许进入的下一步只有：显式暂存本文列出的 C2 文件，核对 staged diff，独立提交并推送，然后手动运行远程 CI。

必须继续排除用户文档、实验材料、生产清单、临时目录、C1 单独状态文档和其他工作区文件。远程 CI 成功不等于数据库 migration 或生产部署完成。
