---
title: GeneData ADR-005 第三阶段 Gate C4 旧 Token 退出实施前审计与审批申请
status: active
owner: 徐杨珂
last_reviewed: 2026-12-03
supersedes: null
---

# GeneData ADR-005 第三阶段 Gate C4 旧 Token 退出实施前审计与审批申请

## 1. 当前结论

Gate C4 已于 2026-12-02 获得用户正式批准，并已完成限定实施、独立交付评审、独立提交、推送和远程 CI。

当前 model 已删除 `DataAccessToken`，新增正向 migration `0036_phase3_c4_remove_legacy_data_access_token`，并完成旧测试退出、非用户 principal 拒绝回归、schema 回归和空表守卫测试。活动 URL、前端、service、management command、认证类和 throttle 均未使用旧 Token；新仓授权服务继续只接受有效 Django 用户，并以 `ProjectMembership`、资产状态和可见性完成授权。

本次批准只覆盖代码、migration 文件和测试。开发和生产数据库均未执行 `0036` 或其他待执行 migration，生产尚未部署，也未创建替代 Token 方案。

## 2. 审计基线

- 审计日期：2026-12-02；
- 当前 HEAD：`f771b0e0c9ff5fe639aebed92aa5d6526b5a7c05`；
- C3 代码交付：commit `a56d04a611d6491f400f1c9ef0f093be27b0ae43`，GeneData CI run `46844477491` 成功；
- C3 状态记录：commit `f771b0e0c9ff5fe639aebed92aa5d6526b5a7c05`，已推送，上游分歧 `0 0`；
- C4 代码及治理交付：commit `5a2e482fad0a2ecb75d6a351399a4d3c6d2c18a1`，已推送，上游分歧 `0 0`；
- GeneData CI run `47005053343`：`Django checks and tests` 与 `Frontend behavior and build` 均成功；
- 实施前只读检查确认开发库 migration 记录停在 `0024_datafile_access_policy_and_token`；`0025` 至当时最新的 `0035` 均未应用。C4 开发交付后也未执行新增的 `0036`，没有改变开发库 schema。

上述开发库状态不代表生产状态，也不授权在开发库或生产库执行任何 migration。

## 3. 已批准并实施的范围

本次严格按以下批准范围实施：

1. 从 `django2/files/models.py` 删除 `DataAccessToken`；
2. 删除仅由该模型使用的 `hashlib`、`hmac`、`secrets` 和 `timezone` import；`settings` 仍被其他模型外键使用，必须保留；
3. 新增一个正向 migration：`0036_phase3_c4_remove_legacy_data_access_token.py`；
4. `0036` 必须依赖 `0035_phase3_c3_remove_legacy_domain_entities`，在 `DeleteModel` 前使用实际数据库别名检查 `data_access_token` 表为空；
5. 删除 `test_data_access_models.py` 中仅验证旧 Token 签发、hash、scope、过期和撤销的测试，保留该文件中的 `DataFile` 可用性与内容版本测试；
6. 从 `test_data_asset_access_service.py` 删除旧模型 import，并把“旧 Token 不是新仓 principal”的测试改成不依赖旧 ORM 模型的非用户对象拒绝回归；
7. 增加 C4 schema 回归和 migration 空表守卫测试，证明旧模型、旧表退出且用户/项目授权边界保持不变。

历史 migration `0024_datafile_access_policy_and_token.py` 必须保留，不得改写。

## 4. 当前调用面处置矩阵

| 调用面 | 当前事实 | C4 处置 |
| --- | --- | --- |
| `files.models.DataAccessToken` | 已从当前 model 删除；历史 migration 仍保留名称 | 已完成代码退出 |
| `data_access_token` 表 | 历史 migration `0024` 创建；开发和生产数据库未执行 `0036` | 仅在另行批准的隔离实例或环境中由 `0036` 空表守卫通过后删除 |
| 活动 URL/API | 未注册 Token 签发、列出、撤销或认证入口 | 保持为零，不新增兼容入口 |
| 活动 service | 不导入 Token；新仓授权只接受有效 Django 用户 | 保持唯一用户/项目授权路径 |
| management command | 未发现 Token 签发、列出或撤销命令 | 保持为零 |
| 前端 | 未发现 Token 页面、导航或 API 调用 | 不修改前端 |
| throttle/认证类 | 未发现旧 Token 专用实现 | 不补建、不迁移 |
| `test_data_access_models.py` | 4 项测试直接验证旧 Token；3 项 DataFile 测试与 C4 无关 | 删除 Token 测试，保留 DataFile 测试 |
| `test_data_asset_access_service.py` | 1 项通过创建旧 Token 证明其不能作为新仓 principal | 改为无旧模型依赖的非用户 principal 拒绝测试 |
| Gate A3 负向扫描 | 已把 `DataAccessToken` 列为 service/command 禁止 import 的旧模型 | 保留并继续防止重新引入 |
| 历史 migration/治理文档 | 必须保留历史事实 | 不删除、不改写历史记录 |

## 5. 不在 C4 范围内的事项

C4 不设计新的机器凭证、服务账号、API key、Token scope、轮换、撤销、限流或凭证审计。此类能力应在真实机器访问需求明确后，由独立 ADR 设计，并经过安全评审。

C4 同样不包括：

- 修改现有用户登录、Session、Django 用户或 `ProjectMembership`；
- 放宽资产、Context 或文件访问权限；
- 新增 API、路由、前端页面或兼容层；
- 为旧 Token 建立双读、fallback、数据转换或新旧并行；
- 执行 C1、C2、C3、C4 migration；
- 操作开发或生产数据库、生产部署、真实数据迁移或清理历史文件。

## 6. 数据库应用前置条件与失败策略

C4 代码已经实施，但数据库应用仍须同时满足以下条件：

1. 另行获得相应环境执行 migration 的明确批准；
2. 活动 URL、前端、service、command、认证和 throttle 的旧 Token 调用仍为零；
3. `0036` 在任何 `DeleteModel` 前检查 `data_access_token` 表；
4. 表中存在任意记录时立即失败并报告行数，不删除、不回填、不猜测用途；
5. 不修改历史 migration；
6. 定向回归和完整 `files` 测试均通过，代码独立提交推送后的远程 CI 也必须通过；
7. 代码交付与数据库应用继续作为两个独立 Gate。

即使后续代码与 CI 通过，也只代表 C4 开发交付完成。数据库应用仍需单独审批，并需要相应环境的备份、恢复证据和 migration 计划。

## 7. 获批后的预期验证

至少执行：

```bash
cd django2
python manage.py check
python manage.py makemigrations --check --dry-run files
python manage.py test files.tests.unit.test_data_access_models files.tests.unit.test_data_asset_access_service files.tests.regression.test_phase3_gate_c4_schema_retirement files.tests.unit.test_phase3_gate_c4_migration --noinput
python manage.py test files --noinput
python manage.py check --deploy --fail-level ERROR --settings=filemanager.settings_production
```

随后进行独立交付评审，只暂存 C4 模型、`0036` migration、测试和必要治理文档，独立提交、推送并运行远程 CI。整个过程不得执行开发或生产 migration。

## 8. 本次审计验证

本次只读审计和基线验证结果：

- `python manage.py check`：通过；
- `python manage.py makemigrations --check --dry-run files`：通过，无模型漂移；
- C4 定向测试：25 项通过；
- 完整 `files` 回归：245 项通过，1 项按既有规则跳过；
- 生产设置检查：0 个错误；保留既有 HSTS 与 SSL redirect 两项警告；
- 测试使用 Django 隔离测试数据库，并在结束后销毁；
- 未执行 migration，未改变开发或生产 schema；
- GeneData CI run `47005053343`：成功；Django 与前端 job 均成功。

## 9. 当前审批状态

**状态：C4 已完成开发、独立评审、提交、推送和远程 CI；开发和生产数据库均未执行 migration，生产尚未部署。**

后续 Gate D 只能在另行批准的独立空 MySQL 8.0 实例验证完整 migration 链，不得复用开发库、旧业务库或生产数据库。
