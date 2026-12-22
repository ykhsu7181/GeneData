---
title: GeneData ADR-005 第四阶段 Gate B 第四批本地实施记录
status: reference
owner: 徐杨珂
last_reviewed: 2026-12-22
supersedes: null
---

# Gate B 第四批本地实施记录

## 范围和当前状态

按已批准的 Gate B 契约，工作区本地接入最后 4 个只读端点：DataAsset 文件内容 `GET/HEAD`、JBrowse 状态与配置 `GET`、审核队列 `GET`。机器契约标记为 31/31 个端点本地实现。这只是本地实施和作者自检，**尚未独立交付评审、暂存、提交、推送或运行远程 CI**，也未进入 Gate C。

文件内容通过已有 `data_asset_access_service` 按资产编号和文件编号重新授权、检查当前文件及保护根目录，再构造受控响应；无权、缺失、错配或阻断均隐藏为 404。`GET` 与 `HEAD` 使用同一授权链。JBrowse 状态与配置先授权目标 DataAsset，再复用现有 `jbrowse_asset_config_service`；不可就绪时配置为 `null`，配置内文件 URI 继续指向既有受控 `browser-assets` 入口。审核队列在已有 `data_asset_query_service` 中新增查询：仅 owner/manager 所属 Project 的 submitted/approved 资产进入筛选、计数和分页，投影不含 metadata 或文件路径。

按用户确认的语义，`submitted_at` 使用当前资产最近一次 `asset_submitted` 审计事件的时间，缺失则为 `null`；退回再提交采用新一次提交时间，不使用 `updated_at`，不新增数据库字段。`X-Accel-Redirect` 只供 Django 与可信反向代理交互，最终浏览器响应不得包含内部 URI。后者以及真实代理处理 `HEAD`、Range/206 的行为只能在部署验收中验证，**本地测试不能证明生产代理已符合要求**。

## 本地验证

- 新增的第四批 API 测试 4 项及 Gate A 契约测试 11 项，通过；覆盖同一授权的 GET/HEAD、隐藏和阻断文件、JBrowse 授权与未就绪、审核角色/跨项目/筛选/分页前授权，以及最近一次提交审计事件时间。
- 隔离本地 MySQL `python manage.py test files --noinput`：315 项，`OK (skipped=1)`。保留现有 `files.DataFile.file_path mysql.W003` 警告，没有隐藏或弱化测试。
- SQLite 测试设置下 `python manage.py check` 无问题，`python manage.py makemigrations --check --dry-run files` 无变化。
- 本批跟踪文件 `git diff --check` 通过；模型、migration、前端和 CI 工作流 diff 为空。测试库由 Django 创建和销毁，未使用开发或生产业务数据库。

## 边界与后续

本批没有新增 model、migration、依赖、前端、生产配置、第二套查询或授权 service，也没有恢复旧 API、fallback 或双读双写。既有 archive/410 路由不属本批。未执行开发或生产 migration、真实文件操作、生产部署和真实数据验收；当前不需要数据库回滚，未来部署与代理验收必须另设 Gate。

工作区原有阶段三文档、开发环境说明、实验材料、临时目录、衍生数据和发布包均排除，未暂存或修改。下一步先做第四批独立交付评审；通过后才可另行申请精确暂存、独立提交推送和普通 CI。
