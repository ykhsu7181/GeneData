---
title: GeneData ADR-005 第四阶段 Gate B 第二批 DataAsset 核心 API 独立交付评审
status: reference
owner: 徐杨珂
last_reviewed: 2026-12-08
supersedes: null
---

# GeneData ADR-005 第四阶段 Gate B 第二批 DataAsset 核心 API 独立交付评审

## 1. 结论

本批实现通过本地独立交付评审，可以进入“精确暂存、独立提交、推送并运行普通 CI”的后续交付步骤。当前仅完成本地开发和评审，尚未提交、推送或运行远程 CI，也未执行开发或生产 migration。

本批只实现以下 4 个正式端点：

- `GET /gd/api/catalog/assets/`
- `GET /gd/api/catalog/assets/{asset_code}/`
- `PATCH /gd/api/catalog/assets/{asset_code}/draft/`
- `POST /gd/api/catalog/assets/{asset_code}/transitions/`

## 2. 评审结果

| 检查项 | 结论 | 证据 |
| --- | --- | --- |
| 唯一 API 前缀 | 通过 | 只在 `/gd/api/catalog/` 注册 4 个端点，未恢复 `/gd/api/v1/` |
| 唯一 service 边界 | 通过 | 查询扩展 `data_asset_query_service`，写入扩展 `data_asset_service`，view 不直接写 ORM |
| 匿名与成员授权 | 通过 | 列表先授权后筛选；隐藏对象统一 404；匿名仅可读 `released + public` |
| 安全投影 | 通过 | 匿名省略 `project_code`，metadata 与 Context 按 Profile 公开字段投影；不返回 `file_path`、`schema_digest` 或标准化外部编号 |
| 草稿并发保护 | 通过 | PATCH 强制提交 64 位 `content_digest`；service 在事务锁内比较，过期写入返回 409 且不产生部分更新 |
| 关系写入 | 通过 | API 只接受 `context_code`、`target_asset_code` 和关系字段；service 在锁内解析并继续执行 Registry、Project、基数和防环校验 |
| 文件边界 | 通过 | draft PATCH 不接受文件成员、文件 ID、文件 code 或路径；文件成员仍由受控导入流程维护 |
| 生命周期 | 通过 | 状态冲突映射 409、角色不足映射 403；contributor 只能提交自己创建的 draft；返回当前可执行动作 |
| 旧结构隔离 | 通过 | 新增调用面不读取或写入 Dataset、FileRelation、旧专业实体或旧 Token |
| schema 边界 | 通过 | 未修改 model，`makemigrations --check --dry-run files` 报告无变化 |

未发现阻断交付的问题。

## 3. 验证记录

已执行并通过：

- 相关 API、契约、查询、写服务和生命周期测试：47 项通过；
- `python manage.py check`：通过；
- `python manage.py makemigrations --check --dry-run files`：通过，未检测到 migration 变化；
- `python manage.py test files --noinput`：291 项通过，1 项按环境跳过；
- `python manage.py check --deploy --fail-level ERROR --settings=filemanager.settings_production`：通过 ERROR 门槛，保留现有 HSTS 与 SSL redirect 两项 warning；
- `git diff --check`：通过。

验证未连接生产数据库，生产设置检查只使用本机临时检查值和临时日志路径。

## 4. 明确未完成

- 本批尚未提交、推送或运行远程 CI；
- ExternalIdentifier 写 API、文件内容交付、JBrowse、Context 和审核队列端点尚未实现；
- Gate C 前端页面与 G7 未获授权；
- 未执行任何开发或生产 migration，未部署生产，未导入真实数据；
- 机器 Token、网页上传、AnalysisRun 和新仓生产切换不在本批范围内。

## 5. 后续步骤

下一步应只暂存本批代码、测试、契约和治理文档，独立提交并推送，再运行普通 CI。CI 成功后另做纯状态记录，然后再决定 Gate B 下一批实施顺序。
