---
title: GeneData ADR-005 第三阶段 Gate D / G5 工作流实现独立交付评审
status: reference
owner: 徐杨珂
last_reviewed: 2026-12-03
supersedes: null
---

# GeneData ADR-005 第三阶段 Gate D / G5 工作流实现独立交付评审

## 1. 评审结论

**通过，无阻断项。**

本次实现符合已批准范围，可以精确暂存、独立提交并推送。推送后只允许先运行普通 CI，确认 GitHub 能解析工作流且原 Django/前端 job 保持成功；普通 CI 不构成首次 G5 运行授权。

## 2. 评审范围

- `.github/workflows/ci.yml` 中的手动输入、concurrency 隔离和 G5 专用 job；
- `test_phase3_gate_d_final_schema.py` 的最终表、字段、外键、约束和索引断言；
- Gate D/G5 方案、技术评审、活动索引和阶段三状态；
- model、历史 migration、正式 API、前端和开发/生产数据库是否被越界修改。

## 3. 评审结果

### 3.1 普通 CI 行为保持

原 Django 和前端 job 的触发条件、步骤、测试及构建命令未改变。concurrency 仅增加 `standard`/`g5` 模式区分，避免同一 ref 的普通 CI 与 G5 相互取消。`run_g5` 默认值为 `false`，push、pull request 和普通手动运行均跳过 G5 job。

### 3.2 G5 运行门槛完整

G5 仅在 `workflow_dispatch` 且 `run_g5=true` 时运行，并要求 `expected_commit` 与实际 HEAD 完全一致。数据库 host 和两个数据库名均执行精确白名单校验，拒绝使用活动库名 `gene_manage`。首次 G5 仍需在本次提交、推送和普通 CI 成功后单独批准。

### 3.3 数据库与 schema 验证边界清楚

工作流使用固定 `mysql:8.0.45` 一次性 service：

- D0 只执行身份、版本、Django check、migration 漂移和 migration plan 检查；
- D1 从空库完整前滚至 `0036`，执行最终 schema 测试和完整 `files` 回归，并导出无数据 schema 清单；
- D2 在第二个逻辑库迁移到 `0035`，插入一条合成 Token 记录，确认 `0036` 在删除前失败且 migration 状态、旧表和测试记录均保留。

没有修改 model 或 `0001` 至 `0036` migration，也没有连接或迁移生产数据库。

### 3.4 证据失败路径已收口

D0、D1、D2 分别写入完成标记。即使前序步骤失败，finalizer 仍生成实际阶段状态；敏感信息扫描失败时不设置安全输出，artifact 上传被阻止。通过扫描后才生成并复核 `SHA256SUMS`，证据保留期为 7 天。

评审中还将 finalizer step `id` 从连字符形式修正为下划线形式，避免 GitHub 表达式把连字符误解为运算符；上传条件只读取修正后的安全输出。

### 3.5 最终 schema 回归有效

新增测试同时检查：

- 14 张核心表存在、14 张旧表不存在；
- 14 个旧 model 不在运行时 registry；
- DataFile、Project 和 AnnotationFeatureIndex 的旧字段不存在；
- `annotation_asset_id` 非空并真实外键指向 `data_asset`；
- 关键唯一约束和索引存在于数据库。

该测试已在本机 MySQL 临时测试库运行并通过。

## 4. 已执行验证

- `python manage.py check`：通过；
- `python manage.py makemigrations --check --dry-run files`：通过，无变化；
- 新增 Gate D schema 测试：5 项通过；
- `python manage.py test files --noinput`：共运行 250 项，249 项通过、1 项既有测试跳过；
- 生产设置 ERROR 级检查：使用本地占位环境变量和临时日志路径后返回码 0，保留既有两项安全警告；
- `git diff --check`：通过；
- 开发库只读复核：最新 `files` migration 仍为 `0024_datafile_access_policy_and_token`，临时测试库已销毁。

生产设置检查最初分别因缺少必需环境变量和本机日志路径而安全失败；补齐 CI 等价的纯本地占位值后通过，没有访问生产数据库。

## 5. 未执行与后续 Gate

- 未触发普通远程 CI；
- 未触发 G5；
- 未在开发或生产数据库执行 `0033` 至 `0036`；
- 未部署生产代码，也未导入或修改真实数据。

提交推送后的下一步仅为普通 CI。普通 CI 成功后记录提交、推送和 CI 状态，再申请首次 G5 运行批准。
