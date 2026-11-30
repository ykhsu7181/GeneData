---
title: GeneData ADR-005 第三阶段 Gate A3 后端旧运行代码清理评审
status: reference
owner: 徐杨珂
last_reviewed: 2026-11-30
supersedes: null
---

# GeneData ADR-005 第三阶段 Gate A3 后端旧运行代码清理评审

## 1. 评审结论

Gate A3 已通过本地代码评审。未注册的旧 view、serializer、API v1、旧 service 和旧 management command 已从活动源码退出；保留能力不再导入 Dataset、Accession、Sample、Assembly、Annotation、FileRelation、四张固定 DataAsset 专业关系或旧 DataAccessToken。

实现已随 Gate A1/A2 在 commit `905c6d3` 独立提交并推送，GeneData CI #52 的 Django 与前端 job 均成功。没有删除 model、字段、数据库表或历史 migration，也没有部署生产。

## 2. 退出范围

- 删除 9 个未注册的顶层旧 view/serializer 模块和完整的旧 `api_v1` 源码包；
- 删除 28 个只服务旧查询、旧专业对象、旧文件关系、旧外部 API、旧 JBrowse 路径或旧 dashboard 的 service；
- 删除 39 个旧审计、迁移、回填、层级导入、专业 manifest、发布、关系修复、旧 Token 和 dashboard 刷新命令；
- 删除只验证上述旧运行能力的 API、command、service 单元测试；
- 保留历史审计报告和历史 migration，不改写既有证据。

## 3. 混合模块处理

- `validate_manual_files` 已移除 Accession、Assembly、Annotation 和 DataFile 数据库绑定判断，只保留文件名、内容、大小和可选校验值的只读文件系统审计；
- `file_write_service` 已移除 `create_or_get_file_relation`，只保留新仓批量导入仍使用的 DataFile 创建或复用；
- DataFile 完整性和 SHA-256 回填直接复用唯一的受控路径 service，不再经过旧 Dataset/Token 授权 service；
- `import_log_service` 只保留新仓批量导入使用的代码版本记录能力；
- CodonW 测试已解除对已删除 `files.views` 的假耦合。

## 4. 保留的命令面

`files` 应用只保留以下 7 个命令：

- `import_data_batch`；
- `build_fasta_indexes`；
- `build_annotation_feature_indexes`；
- `build_jbrowse_indexes`；
- `backfill_jbrowse_refname_aliases`；
- `backfill_datafile_sha256`；
- `validate_manual_files`。

新增回归测试同时核对 Django 命令帮助面、已删除模块和保留 service/command 的模型导入，防止旧入口回流。

## 5. 验证结果

- `python manage.py check`：通过；
- `python manage.py makemigrations --check --dry-run files`：通过，无 model 变化；
- `python manage.py test files --noinput`：242 项通过，1 项按既有条件跳过；
- `npm test`：8 项通过；
- `npm run lint`：通过；
- `npm run build`：通过，保留既有 vendor/entrypoint 体积告警；
- `git diff --check`：通过；
- 当前活动 service/command 旧模型导入扫描：无命中。

## 6. 明确未完成

- Gate B 删除卡片和逐项审批；
- 任何 model、字段、constraint、migration 或数据库表删除；
- 生产部署、生产 migration 和真实数据验收；
- ADR-005 第四阶段正式 DataAsset API 与前端。
