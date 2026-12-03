---
title: GeneData ADR-005 第三阶段 Gate C4 旧 Token 退出独立交付评审
status: reference
owner: 徐杨珂
last_reviewed: 2026-12-03
supersedes: null
---

# GeneData ADR-005 第三阶段 Gate C4 旧 Token 退出独立交付评审

## 1. 评审结论

Gate C4 限定实施通过独立交付评审，无阻断项，可以进入精确暂存、独立提交、推送和远程 CI。

该结论只覆盖代码、正向 migration 文件、测试和治理文档的开发交付，不批准执行开发或生产 migration，不代表生产部署或真实数据操作完成。

## 2. 评审范围

本次 C4 交付范围为：

- `django2/files/models.py`；
- `django2/files/migrations/0036_phase3_c4_remove_legacy_data_access_token.py`；
- `django2/files/tests/unit/test_data_access_models.py`；
- `django2/files/tests/unit/test_data_asset_access_service.py`；
- `django2/files/tests/unit/test_phase3_gate_c4_migration.py`；
- `django2/files/tests/regression/test_phase3_gate_c4_schema_retirement.py`；
- C4 审批及实施记录、当前独立交付评审和必要的活动索引记录。

工作区其他 ADR 历史状态、实验材料、生产清单、派生产物、隔离目录、启动文档和临时文件均不属于 C4 交付范围。

## 3. 独立评审结果

### 3.1 Schema 与 migration

1. 当前 model 已删除 `DataAccessToken` 及其专用 hash、随机数和时间 import；`settings` 因其他模型外键继续保留；
2. `0036` 是新增正向 migration，依赖 `0035_phase3_c3_remove_legacy_domain_entities`，未修改历史 migration；
3. `RunPython` 位于 `DeleteModel` 前，并通过 `schema_editor.connection.alias` 使用实际 migration 数据库别名；
4. `data_access_token` 存在任意记录时，migration 会报告表名和行数后停止，不删除、不回填、不猜测用途；
5. 空表守卫通过后才删除旧 Token model；已应用删除 migration 后不能依赖反向 migration 恢复旧数据，仍须依赖已验证备份或新的前向恢复方案。

### 3.2 调用面与授权

1. 活动 URL、API、前端、service、management command、认证类和 throttle 均未发现 `DataAccessToken` 调用；
2. 新仓授权 service 继续只接受有效 Django 用户，并结合 `ProjectMembership`、资产状态和可见性进行判定；
3. 原“旧 Token 不得成为新仓 principal”测试已改为不依赖旧 ORM 模型的非用户 principal 拒绝回归；
4. 没有新增替代 Token、兼容 API、双读、fallback、scope 或第二授权事实来源；
5. Gate A3 负向扫描继续禁止 service 和 command 重新导入 `DataAccessToken`。

### 3.3 测试充分性

1. migration 单元测试验证依赖、实际数据库别名、空表允许、非空失败以及守卫先于删除；
2. schema 回归验证旧模型和旧表退出，同时 `project_membership` 与 `data_asset` 保留；
3. DataFile 原有可用性和内容版本测试继续保留；
4. 完整 `files` 测试通过，证明 C4 没有破坏保留能力。

## 4. 验证证据

- `python manage.py check`：通过；
- `python manage.py makemigrations --check --dry-run files`：通过，无漂移；
- C4 定向测试：25 项通过；
- `python manage.py test files --noinput`：245 项通过，1 项按既有规则跳过；
- C4 migration 单元测试最终复跑：3 项通过；
- 生产设置检查：0 个错误，保留既有 HSTS 与 SSL redirect 两项警告；
- `git diff --check`：通过；
- 测试使用 Django 隔离测试数据库并在结束后销毁。

生产设置检查首次在缺少必需环境变量时按安全设计停止；随后只使用一次性非敏感占位值完成配置加载检查，没有读取真实密钥，也没有连接或修改生产数据库。

## 5. 交付与数据库边界

允许的下一步只有：精确暂存本评审列出的 C4 文件，复核暂存 diff，独立提交并推送当前分支，然后手动运行远程 CI。

本评审不允许：

- 执行 `manage.py migrate`；
- 修改开发或生产数据库；
- 部署生产；
- 创建替代 Token 或机器凭证；
- 暂存工作区其他文档、真实数据、实验材料、生产清单、派生产物、隔离目录或临时文件。

## 6. 当前状态

**状态：独立交付评审通过，允许进入 C4 精确暂存、提交、推送和远程 CI；数据库 migration 仍未获执行授权。**
