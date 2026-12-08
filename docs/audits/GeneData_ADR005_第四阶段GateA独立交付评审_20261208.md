---
title: GeneData ADR-005 第四阶段 Gate A 独立交付评审
status: reference
owner: 徐杨珂
last_reviewed: 2026-12-08
supersedes: null
---

# GeneData ADR-005 第四阶段 Gate A 独立交付评审

## 1. 评审范围

- [Gate A 契约与实施矩阵](../architecture/GeneData_ADR005_第四阶段GateA契约与实施矩阵.md)；
- [第四阶段正式 API 与前端页面清单](../architecture/GeneData_ADR005_第四阶段正式API与前端页面清单.md)；
- [Gate A 机器契约](../contracts/GeneData_catalog_api_v1.json)；
- `django2/files/tests/api/test_phase4_gate_a_contract.py`；
- 代码基线：commit `2dc17ee942b4b6ee5c1ba651a378cc05f69aef10`。

本次只评审 Gate A 契约、测试和实现去向，不批准或实施 Gate B/C，不修改正式 API、前端、model、migration 或数据库。

## 2. 结论

**评审通过，无剩余阻断项。Gate A 可以申请收口并另行申请 Gate B。**

这不表示 31 个端点或 12 个页面已经实现。后续用户已正式批准 Gate B，因此机器契约状态更新为 `gate-b-approved-not-implemented`；当前 `/gd/api/catalog/` 仍不可解析。

## 3. 核对结果

| 项目 | 结果 |
| --- | --- |
| 正式端点范围 | 31 项，与批准清单逐项一致，无重复路径和方法 |
| 身份与 CSRF | Django Session 唯一；所有不安全方法，包括登录，均要求 CSRF |
| 匿名投影 | 只允许 released + public DataAsset 及 Profile 声明的公开字段，并明确省略内部 Project 归属 |
| 对象存在性 | 无读取权时统一隐藏为 404；只有已具读取权的动作拒绝才使用 403 |
| 禁止字段 | 契约响应不包含路径、标准化内部值、schema digest、密码、token 或 secret |
| Registry | 当前 asset/context Profile schema 递归扫描未声明禁止字段 |
| 并发 | `content_digest` 复用既有内容快照和 canonical SHA-256，不新增字段或事实来源 |
| 唯一 service | 17 个端点复用现有 service，5 个扩展 owning service，3 个使用 Django auth，6 个读取端点归入两个明确的新 query module |
| 文件访问 | 继续复用 `DataAsset + AssetFileMembership + DataFile` 及逐文件授权，不新增文件模型 |
| 前端 | 复用现有应用壳、导航、路由和 CodonW；只规划一份集中 client 与共用组件 |
| 旧结构 | 未恢复 Dataset、FileRelation、专业实体、旧 Token 或旧路由 |
| 数据库/生产 | 未新增 migration，未访问开发或生产数据库，未部署 |

## 4. 评审中发现并关闭的问题

1. 初版禁止字段测试同时扫描请求和响应，错误地把登录请求的 `password` 判为响应泄露。已收紧为只检查响应字段，并保留对 Registry schema 的递归检查；
2. 文件交付组合 service 的第二个函数曾省略完整模块名。已改为两个完整限定函数名，并增加“标记为 existing 的 service 必须可导入”测试。
3. 现有内部资产查询统一投影 `project_code`，不能直接作为匿名正式 API 响应。已在机器契约和矩阵中要求匿名投影省略内部 Project 信息，并将其列为 Gate B 对 owning query service 的必要修正。

三项均为 Gate A 契约/测试问题，没有修改运行时行为。

## 5. 已执行验证

```text
python -m json.tool ../docs/contracts/GeneData_catalog_api_v1.json
结果：通过

python manage.py test files.tests.api.test_phase4_gate_a_contract --noinput
结果：11 tests，OK
```

```text
python manage.py check
结果：通过，0 issues

python manage.py makemigrations --check --dry-run files
结果：通过，No changes detected

python manage.py test files --noinput
结果：267 tests，OK，skipped=1；仅有既存 MySQL 长 unique CharField 警告
```

未运行前端测试和构建，因为 Gate A 未修改前端代码。未运行生产部署检查，因为本次未修改生产设置；这些未执行项不描述为通过。

## 6. Gate B 前置条件

1. 用户另行明确批准 Gate B；
2. Gate B 只能按矩阵扩展 owning service，并只新增已识别的 `project_query_service.py`、`context_query_service.py` 读取缺口；
3. 首个端点注册时，将 Gate A 的“全部未实现/前缀不可解析”临时断言替换为逐端点行为测试，不得删除测试规避失败；
4. 不新增 model、migration、文件摄取、机器 Token、生产操作或旧结构 fallback；
5. Gate B 分小批实施和评审，不能直接进入 Gate C。

后续状态：用户已于 2026-12-08 明确批准 Gate B，第 1 项条件已满足；其余实施边界继续有效。该批准不包含 Gate C、migration、开发/生产数据库或生产部署。
