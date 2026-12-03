---
title: GeneData ADR-005 第三阶段 Gate D / G5 空库验证实施方案
status: active
owner: 徐杨珂
last_reviewed: 2026-12-03
supersedes: null
---

# GeneData ADR-005 第三阶段 Gate D / G5 空库验证实施方案

## 1. 当前状态与目标

本方案已于 2026-12-03 获得正式批准，批准范围仅包括 Gate D0/G5 工作流实现和最终 schema 回归测试。允许修改现有 `ci.yml`，但本次仍不触发 G5、不启动空库验证、不执行开发或生产 migration，也不修改开发或生产环境。

C1-C4 的 model、正向 migration、测试和远程 CI 已完成代码交付，但开发和生产数据库均未应用相应 migration。Gate D/G5 的目标不是升级现有数据库，而是在全新、一次性、可销毁的空 MySQL 8.0 实例上证明：

1. `0001` 至 `0036` 可以从零完整前滚；
2. 最终 schema 与当前 model 一致；
3. 已批准退出的旧表和字段不存在；
4. DataAsset 新核心、DataFile、Context、关系、ExternalIdentifier、审计和 AnnotationFeature 路径仍完整；
5. 空表守卫失败时先停止，不执行后续删除；
6. 验证过程不接触旧生产数据、开发数据库或生产数据库。

Gate D 只验收 schema 和 migration 链。真实测试用户和最小业务流程属于后续 Gate E/G6，不在本方案内。

## 2. 实施前环境审计

2026-12-03 只读审计确认：

- 当前 GitHub CI 已使用 Python 3.11 和 MySQL 8.0 service；
- 当前 CI 的 `manage.py test files` 会创建隔离测试库并应用 migration，但没有固定最终 schema 清单、负向守卫证据和独立 G5 证据包，因此不能单独替代 Gate D；
- 本机没有 Docker 命令；
- 本机存在 MySQL Server/Client 8.0.45 二进制，但现有本地 MySQL 服务和开发库不属于独立空实例，不选作 G5 目标；
- 本机 Python 3.11 未安装项目依赖，当前 Python 3.13 环境与 CI 运行时不同，不作为首选 G5 基线；
- C4 代码 commit 为 `5a2e482fad0a2ecb75d6a351399a4d3c6d2c18a1`，C4 状态收口 commit 为 `a9305d459a886eb1c6520b0d272e3fed9fd6988a`。

因此，本方案推荐在默认分支已经注册的 `.github/workflows/ci.yml` 中增加一个**默认关闭、只在手动输入 `run_g5=true` 时运行的 G5 专用 job**。每次 G5 job 均创建新的 MySQL 8.0 service，运行结束后由 GitHub 自动销毁，不复用普通 CI 数据库、开发数据库或生产数据库。

不采用全新的手动工作流文件。GitHub 官方规则要求 `workflow_dispatch` 对应的工作流文件存在于默认分支；当前功能分支中新建、尚未进入默认分支的工作流无法作为可靠的首次触发入口。现有 `ci.yml` 已在默认分支注册，并已能针对当前功能分支手动运行，因此使用可选 G5 job 更符合当前交付路径。

## 3. 已批准的实施交付物

本次正式批准后，Gate D 实施只允许新增或修改：

1. `.github/workflows/ci.yml`：为现有 `workflow_dispatch` 增加默认关闭的 `run_g5` 和 `expected_commit` 输入，并增加条件执行的 G5 专用 job；现有 Django、前端、push 和 pull request 行为必须保持不变；
2. `django2/files/tests/regression/test_phase3_gate_d_final_schema.py`：集中断言最终保留表、退出表和退出字段；
3. Gate D 实施评审、运行记录和经脱敏的证据清单。

不得修改 model、`0001` 至 `0036` migration、正式 API、授权 service、前端或生产 settings。除上述受限 G5 输入、concurrency 隔离和专用 job 外，不得改变现有 `ci.yml` 的普通 CI 行为。若实施时发现必须修改其他内容，应停止 Gate D，把问题退回独立代码修复任务，修复通过 CI 后重新申请 G5。

## 4. 执行环境与固定输入

### 4.1 工作流边界

G5 job 和手动输入必须满足：

- `run_g5` 为布尔输入，默认 `false`；G5 job 必须使用条件表达式，push、pull request 和普通手动 CI 均不运行 G5；
- `expected_commit` 对普通 CI 可为空，但 `run_g5=true` 时必须非空；检出后比较 `git rev-parse HEAD`，不一致立即失败；
- 首次执行以 G5 工作流实现完成、独立评审并提交推送后的固定 commit 为准，不把当前 `a9305d4` 或浮动的“最新分支”直接作为运行证据；
- 使用 Python 3.11，与现有 CI 一致；
- 使用官方 MySQL 8.0 镜像，不使用 `latest`；实施 D0 时记录并固定可解析的精确 tag 或 digest；
- 权限保持 `contents: read`；
- 使用 CI 专用临时数据库名和凭据，不读取仓库 secret 或生产环境变量；
- concurrency group 必须区分 `g5` 与 `standard`，防止 G5 和普通 CI 在同一 ref 上互相取消；同一 ref 同一模式的重复运行仍允许取消旧运行；
- 现有 Django 与前端 job 在普通 CI 中的触发条件、命令和成功标准保持不变。

### 4.2 两个一次性数据库

同一个一次性 MySQL service 内创建两个逻辑数据库：

- `gene_manage_g5_empty`：从零完成整个 migration 链和最终 schema 验证；
- `gene_manage_g5_guard`：只验证删除守卫失败路径，验证结束后一并销毁。

这两个数据库都只存在于该次 GitHub Actions job。它们不等同于开发或生产数据库，也不保存真实业务数据。

## 5. Gate D 执行步骤

### D0：只读预检

1. 校验 `expected_commit` 与实际 HEAD 完全一致；
2. 输出 Git commit、Python、Django、PyMySQL 和 MySQL server 版本；
3. 确认数据库 host 为 job 内的 `127.0.0.1`，数据库名严格等于 G5 白名单；
4. 拒绝 `gene_manage`、生产数据库名、开发数据库名或任何非白名单目标；
5. 运行 `manage.py check` 和 `makemigrations --check --dry-run files`；
6. 保存 migration plan，但尚不执行正式 migration。

任一身份、版本、数据库名或连接目标不符合即停止，不尝试自动修复。

### D1：空库完整前滚与最终 schema 验证

在 `gene_manage_g5_empty` 中：

1. 确认除数据库自身外没有业务表；
2. 执行 `python manage.py migrate --noinput`，从零运行完整 migration 链；
3. 确认 `files.0036_phase3_c4_remove_legacy_data_access_token` 已记录为 applied；
4. 运行最终 schema 回归和完整 `python manage.py test files --noinput`；
5. 导出无数据 schema、表清单、字段清单、约束清单和索引清单；
6. 运行生产 settings 的 deploy check，仅使用 CI 临时占位值，不连接生产；
7. 对所有输出计算 SHA-256。

### D2：守卫失败验证、证据收口与销毁

在 `gene_manage_g5_guard` 中：

1. 从零迁移到 `files.0035_phase3_c3_remove_legacy_domain_entities`；
2. 向历史 `data_access_token` 表写入一条无真实含义的合成测试记录；
3. 尝试执行 `files.0036`，预期命令失败并包含 `data_access_token=1`；
4. 断言 `0036` 未写入 `django_migrations`，测试记录和旧表仍存在，证明守卫在删除前停止；
5. 保存失败日志、migration 状态和表存在性证据；
6. 对证据做敏感信息扫描，不得包含密码、token、数据库连接串或绝对生产路径；
7. 上传只读证据包后结束 job，由 GitHub 自动销毁 MySQL service 和两个数据库。

守卫失败验证只覆盖 C4 的真实 MySQL 路径；C2、C3 的多表汇总和顺序继续由已经通过的 migration 单元测试证明。若要求为 C2、C3 增加真实 MySQL 负向用例，应另行评审测试数据构造，不在本次临时扩大范围。

## 6. 最终 schema 断言

### 6.1 必须不存在的旧表

- `files_genomefile`；
- `dataset`、`dataset_accession`、`file_relation`；
- `data_asset_accession`、`data_asset_sample`、`data_asset_assembly`、`data_asset_annotation`；
- `accession`、`accession_external_mapping`、`sample`、`assembly`、`annotation`；
- `data_access_token`。

### 6.2 必须保留的核心表

- `species`、`project`、`project_membership`；
- `data_asset`、`data_file`、`asset_file_membership`；
- `context_entity`、`asset_context_link`、`context_relation`、`data_asset_relation`；
- `external_identifier`、`core_audit_event`；
- `annotation_feature_index`、`annotation_feature`。

### 6.3 必须不存在的旧字段

- `data_file.dataset_id`；
- `data_file.access_level`、`publication_status`、`published_at`、`published_by_id`；
- `project.owner_id`；
- `annotation_feature_index.annotation_id`。

最终回归同时验证 `annotation_feature_index.annotation_asset_id` 必填，以及当前 model 定义的关键唯一约束、外键和索引存在。具体约束名以 migration 和数据库实际生成结果为准，不在多个位置复制硬编码业务规则。

## 7. 证据包

每次 G5 运行至少保存：

- `environment.txt`：commit 和运行时版本；
- `migration_plan_before.txt`；
- `migrate_empty.log`；
- `showmigrations_after.txt`；
- `schema.sql`：仅结构，不含数据；
- `tables.tsv`、`columns.tsv`、`constraints.tsv`、`indexes.tsv`；
- `schema_assertions.txt`；
- `guard_failure.log` 与 `guard_state_after.tsv`；
- `django_check.txt`、`tests.txt`、`deploy_check.txt`；
- `SHA256SUMS`；
- `run_summary.md`：明确成功、失败和未执行项。

证据包不得包含数据库密码、GitHub token、生产主机、真实文件路径或真实业务数据。GitHub artifact 仅作为运行证据；最终进入仓库的只能是脱敏摘要、校验值和运行链接，不提交完整临时数据库或日志原件。

## 8. 失败、恢复和停止条件

- D0 失败：不执行 migration，修复方案后重新审批；
- 空库 migration 失败：保存日志并终止，不在 job 内手工改表或伪造 migration 状态；
- schema 断言失败：视为代码或 migration 缺陷，创建独立修复任务；
- 守卫未按预期失败：立即阻断 Gate D，不提交阶段三收口结论；
- 证据含敏感信息：不上传 artifact，先修复脱敏流程；
- GitHub service 结束后数据库自动销毁，无需也不得把临时数据库复制到开发或生产环境。

MySQL DDL 不能假定事务性回滚，因此 G5 的恢复方式是销毁整个一次性 service 后从空实例重跑，而不是在失败数据库中继续修补。

## 9. 完成标准

Gate D 只有同时满足以下条件才算通过：

1. 固定 commit 的工作流成功；
2. 空库从零应用到 `0036`；
3. 最终表、字段、约束和索引断言全部通过；
4. C4 真实 MySQL 非空守卫按预期阻断且没有删除旧表；
5. Django check、migration 漂移检查和完整 `files` 测试通过；
6. 证据包完整、校验通过且不含敏感信息；
7. 独立交付评审和运行结果评审均通过；
8. 文档继续明确“开发与 CI 验证完成，生产尚未部署”。

Gate D 通过后只能申请 Gate E/G6 最小后端流程验证，仍不授权开发或生产数据库 migration、生产部署或真实数据导入。

## 10. 当前审批状态

Gate D0/G5 工作流和最终 schema 回归测试已经按批准范围完成本地实现：

- G5 job 默认关闭，仅在手动输入 `run_g5=true` 且 `expected_commit` 完全匹配时执行；
- 使用固定 `mysql:8.0.45` 镜像、白名单数据库名和一次性 service；
- D0、D1、D2 状态、schema 清单、负向守卫和 SHA-256 证据均纳入工作流；
- 敏感信息扫描失败时禁止上传 artifact；
- 新增 5 项最终 schema 回归测试；完整 `files` 回归共运行 250 项，其中 249 项通过、1 项既有测试跳过；
- Django check、migration 漂移检查和生产设置 ERROR 级检查通过；生产设置检查保留既有两项安全警告。

Gate D 工作流实现已在 commit `51a7507dc26f94e73bb7ba753413e0bbc8d12de9` 独立提交并推送。普通 CI run `47010170795` 已成功完成，其中 Django 与前端 job 成功，G5 job 按默认关闭规则为 `skipped`。

2026-12-03，首次 G5 运行已获得人工批准。首次运行必须以本次状态记录提交后的固定 HEAD 为 `expected_commit`，只允许使用 GitHub Actions 的一次性 MySQL service；不得连接或迁移开发、生产数据库。

首次 G5 已基于固定 commit `8dfda255028a29935f7b495dba6ae58ad25d4211` 在 GeneData CI run `47011177034` 执行成功。独立证据评审确认：外层 artifact 摘要与 GitHub 元数据一致，21 项内部校验值全部通过，D0-D2 通过，空库完整前滚至 `0036`，最终 schema 与退出断言通过，C4 非空守卫按预期在删除前停止。完整 `files` 测试 250 项通过。

**状态：Gate D 工作流实现、普通 CI、首次 G5 和独立证据评审均已完成。开发和生产数据库仍未执行 migration，生产尚未部署，也未进行真实数据验收。后续仅可另行申请 Gate E/G6。**
