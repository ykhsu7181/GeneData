---
title: GeneData ADR-005 Gate D 与阶段二收口评审
status: reference
owner: GeneData maintainers
last_reviewed: 2026-11-30
supersedes: null
---

# Gate D 与阶段二收口评审

## 1. 结论

Gate D 的 D0-D3 本地开发、独立评审、修复和本地验证已完成，可以进入独立提交、推送和远程 CI 阶段。

本结论不表示生产完成：没有执行生产 migration、部署、真实数据导入、真实 Nginx 验收、旧表删除、正式 API 或前端切换。

## 2. D1 新仓导入评审

现有 `import_data_batch` 已成为新仓唯一批次入口，不再调用旧 manifest 命令，也不读写 Dataset、FileRelation、Accession、Sample、Assembly 或 Annotation。

评审确认：

- dry-run 与 apply 使用同一执行路径，dry-run 外层事务最终回滚；
- apply 先以回滚事务预检，再在独立整批事务中重新校验并写入；
- 任一晚阶段失败会回滚 Project、Context、DataFile、DataAsset、关系和 ExternalIdentifier；
- 复用 Context/DataAsset 时重新校验操作者权限和当前 Registry 快照；
- 同批次重复业务键、孤立成员、路径逃逸、文件缺失、SHA-256/MD5 冲突和内容冲突均阻断；
- 跨项目 Context 关系由唯一 service 阻断，DataAsset 关系继续使用 Registry 和唯一 service 的规则；
- 报告区分错误与冲突，包含模式、代码 commit、清单摘要和源清单 SHA-256；
- SQL 捕获回归证明新入口不查询旧六类业务表。

本轮修复了重复业务键、复用权限、Registry 快照一致性、DataFile 内容冲突、审计计数和晚失败回滚测试缺口。

## 3. D2 内部查询评审

新增的唯一内部 DataAsset 查询 service 没有增加 serializer、URL、API 或前端入口。

评审确认：

- 授权过滤发生在业务筛选、计数和分页之前；
- 支持 Asset、Project、DataType/Profile、Context 和 ExternalIdentifier 筛选；
- 文件成员、Context 以及正反向资产关系逐节点重新授权；
- 返回文件成员仅含 `file_code`、角色、位置和主文件标记，不含 `file_path`；
- 非 Project 成员读取公开 released 资产时，metadata 只投影 Profile 的 `public_metadata_fields`；
- 查询 SQL 不访问 Dataset、FileRelation 或旧专业实体表。

首轮安全评审发现并修复了匿名公开查询返回完整资产 metadata 的问题。

## 4. 验证证据

| 检查 | 结果 |
| --- | --- |
| D1 专项测试 | 10 项通过 |
| D1 + D2 专项测试 | 14 项通过 |
| `python manage.py test files --noinput` | 602 项通过，2 项按环境跳过 |
| `python manage.py check` | 通过 |
| `makemigrations --check --dry-run files` | 无 migration 漂移 |
| 生产设置 deploy check | 通过 ERROR 门槛；保留既有 HSTS、SSL redirect 两项 warning |
| 前端 `npm test` | 177 项通过 |
| 前端 `npm run build` | 成功；保留既有 bundle 体积 warning |
| Python 语法检查 | 通过 |
| `git diff --check` | 通过；仅有工作区换行符提示 |

生产设置检查首次因本机不存在生产固定日志目录而未进入 Django 检查；将 `GENEDATA_LOG_PATH` 指向本机临时文件后按 CI 方式重跑并通过。没有修改生产设置。

## 5. 仍未完成

- 本次 Gate D 文件尚未独立提交、推送或运行远程 CI；
- 没有在隔离 MySQL 8.0 之外执行生产数据验收；
- 没有生产部署、migration 部署或回滚演练；
- 正式 API 和前端切换属于后续阶段；
- 旧命令和旧表仍保留，退役必须经过后续调用审计和独立正向 migration；
- 用户工作区中的开发流程文档、实验材料、构建/临时目录和生产清单未纳入 Gate D。

## 6. 下一 Gate

仅暂存 Gate D 的代码、测试和治理文档，进行独立提交并推送；远程 CI 成功后，才可把 ADR-005 第二阶段记录为“开发与 CI 收口”。生产 Gate 必须另行批准。
