---
title: GeneData API 使用说明
status: active
owner: 徐杨珂
last_reviewed: 2026-11-30
supersedes:
  - GeneData_外部工具数据API_使用手册.md
---

# GeneData API 使用说明

## 1. 当前状态

ADR-005 第三阶段 Gate A1-A3 已在开发分支清除旧 Dataset、Accession、Sample、Assembly、Annotation、查询、文件详情/下载、旧 dashboard 和外部 API v1 的活动入口及其专用 view、serializer、service 和 command。旧 OpenAPI、旧 Token API、自定义旧管理 API 以及对应前端入口也不再注册。

这只是开发状态，不表示生产已部署。阶段三成果不得单独部署生产；普通科研用户使用的新 DataAsset API 和前端属于 ADR-005 第四阶段。

旧 URL 不会在原地址下静默改成 DataAsset 语义，也不提供长期 fallback。客户端在第四阶段新契约发布前不得继续依赖旧接口。

## 2. 当前保留的后端入口

| 能力 | 入口 | 边界 |
| --- | --- | --- |
| JBrowse 资产文件交付 | `GET/HEAD /gd/api/files/browser-assets/<file_id>/?asset_code=<asset_code>` | 必须重新授权 DataAsset、membership 和 DataFile 物理状态；使用受控内部重定向，不返回绝对路径 |
| CodonW 独立任务接口 | `/gd/api/files/codonw/...` | 只保留已验证不直接依赖旧科研实体的任务能力；旧数据选择入口已注销 |
| integrations | `/gd/api/integrations/...` | 独立集成应用，不是科研资产正式 API |
| Django admin | `/admin/` | 仅框架管理入口；旧 Accession 已取消注册 |

同一组文件路由也在 `/api/files/` 下注册，供现有本地部署前缀使用。正式第四阶段 API 必须选择并记录唯一公开前缀，不能继续增加平行入口。

## 3. 明确退役的旧入口

以下类别在开发分支不再解析：

- `/gd/api/v1/**` 和 `/docs/api/`；
- `/gd/api/files/accessions/**`；
- `/gd/api/files/assemblies/**`；
- `/gd/api/files/query/**`；
- `/gd/api/files/data-files/<id>/detail/`；
- `/gd/api/files/data-files/<id>/download/`；
- `/gd/api/warehouse/dashboard/` 和 `/api/warehouse/dashboard/`；
- `/gd/api/admin/**`、`/api/admin/**`；
- `/gd/api/manual_download/**` 和 `/gd/api/download/`。

对应旧 model 和数据库结构仍暂时保留，供 Gate B 建立删除卡片并逐项审批；历史 migration 必须继续保留。活动运行代码已不再提供旧 view、service 或 command。

开发分支前端当前只保留中性首页应用壳和 CodonW 工具入口。旧科研对象、数据查询、JBrowse、旧自定义后台页面及其 API client 已退出；正式 DataAsset 检索与管理界面尚未建设。

## 4. GenomeFile 独立归档边界

GenomeFile 已删除，其既有归档路由继续稳定返回 `410 Gone`。这些 410 adapter 由独立退役边界管理，不是旧 Dataset/专业实体 API 的兼容层，也不能被重新用于活动数据访问。

## 5. 新仓文件安全边界

- `DataFile` 是唯一物理文件实体；
- 文件必须通过明确的 `AssetFileMembership` 和可见 DataAsset 授权；
- `DataFile` 物理状态只能进一步拒绝访问，不能授予访问；
- 返回不得包含服务器绝对 `file_path`；
- JBrowse 文件交付必须位于配置允许根目录，并通过受控内部重定向完成；
- 不可见、无 membership、物理阻断、路径越界和不存在统一按不泄露对象存在性的方式拒绝。

## 6. 第四阶段前不得使用的能力

以下能力尚未形成正式契约：

- DataAsset 搜索、详情和 manifest；
- 普通用户文件浏览和下载；
- Context、ExternalIdentifier 和资产关系 API；
- Project 成员和审核管理 API；
- 服务账号、机器 Token、scope 和凭证审计。

新的机器访问方案必须先通过独立 Token ADR，不能继续使用旧 `DataAccessToken` 语义。
