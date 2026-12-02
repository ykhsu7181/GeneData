---
title: GeneData ADR-005 第三阶段 Gate C3 专业实体退出独立交付评审
status: reference
owner: 徐杨珂
last_reviewed: 2026-12-02
supersedes: null
---

# GeneData ADR-005 第三阶段 Gate C3 专业实体退出独立交付评审

## 1. 结论

Gate C3 旧专业实体退出已通过独立交付评审，并已完成独立提交、推送和远程 CI。交付 commit 为 `a56d04a611d6491f400f1c9ef0f093be27b0ae43`，GeneData CI run `46844477491` 的 `Django checks and tests` 与 `Frontend behavior and build` 均成功。本地与上游分支分歧为 `0 0`。

该结论只证明 C3 代码、migration、测试和 CI 已完成开发交付。开发和生产数据库均未执行 `0035_phase3_c3_remove_legacy_domain_entities`，生产尚未部署，也未迁移、回填或删除任何真实业务数据。

## 2. 评审范围

本次独立交付只包含以下四个文件：

- `django2/files/models.py`；
- `django2/files/migrations/0035_phase3_c3_remove_legacy_domain_entities.py`；
- `django2/files/tests/regression/test_phase3_gate_c3_schema_retirement.py`；
- `django2/files/tests/unit/test_phase3_gate_c3_migration.py`。

工作区中的其他治理文档、实验材料、生产清单、派生产物、隔离目录和临时文件均未进入该代码提交。

## 3. 评审结果

1. 当前 model 已移除 `AccessionExternalMapping`、`Sample`、`Annotation`、`Assembly` 和 `Accession`，未删除 `Species`、`DataFile`、DataAsset 核心、ContextEntity 或 ExternalIdentifier；
2. `0035` 依赖 `0034_phase3_c2_remove_legacy_relations_and_dataset`，未修改历史 migration；
3. migration 在任何 `DeleteModel` 前使用实际 migration 数据库别名检查五张旧表，任一表存在记录即汇总表名和行数并停止；
4. 删除顺序为 `AccessionExternalMapping`、`Sample`、`Annotation`、`Assembly`、`Accession`，符合外键依赖方向；
5. schema 回归证明五个旧模型和旧表退出，同时 DataAsset、ContextEntity、ExternalIdentifier、AssetContextLink、DataAssetRelation 与 `Species` 继续存在；
6. 活动运行代码扫描未发现旧模型类引用。搜索中保留的 Assembly、Annotation 等文本属于 Profile、Registry、DataAsset 能力或用户提示，不是旧 ORM 模型调用；
7. 未引入双读、双写、旧表 fallback、旧数据回填或第二事实来源。

## 4. 验证证据

- `python manage.py check`：通过；
- `python manage.py makemigrations --check --dry-run files`：通过，无漂移；
- C3 定向测试：6 项通过；
- `python manage.py test files --noinput`：244 项通过，1 项按既有规则跳过；
- `python manage.py check --deploy --fail-level ERROR --settings=filemanager.settings_production`：0 个错误，保留既有 HSTS 与 SSL redirect 警告；
- GeneData CI run `46844477491`：成功；
- Django job：成功；
- Frontend job：成功。

测试运行使用 Django 隔离测试数据库，没有连接或修改开发、生产数据库。

## 5. 回滚与部署边界

`0035` 属于破坏性正向 schema migration。代码提交可以在尚未部署时按普通代码流程回退；一旦数据库应用删除 migration，旧表及其数据不能依靠 reverse migration 恢复，必须依赖已验证备份或新的前向恢复方案。

本次交付不批准执行 C1、C2、C3 migration，不批准操作生产数据库、部署生产、导入旧数据或清理历史文件。后续应先完成 C3 状态记录，再对 C4 旧 Token 退出进行独立实施前审计和审批。
