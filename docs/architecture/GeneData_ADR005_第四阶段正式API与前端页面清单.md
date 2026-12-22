---
title: GeneData ADR-005 第四阶段正式 API 与前端页面清单
status: active
owner: 徐杨珂
last_reviewed: 2026-12-22
supersedes: null
---

# GeneData ADR-005 第四阶段正式 API 与前端页面清单

## 1. 使用说明

本清单于 2026-12-08 批准为第四阶段 Gate A 的契约基线，不代表端点或页面已经实现，也不构成 Gate B/C 实施授权。首发 API 统一位于 `/gd/api/catalog/`，前端统一复用现有 Vue 应用、路由、组件和集中 API client。

字段、错误、授权、唯一 service 和前端复用边界见 [第四阶段 Gate A 契约与实施矩阵](GeneData_ADR005_第四阶段GateA契约与实施矩阵.md)，机器可校验版本见 [`GeneData_catalog_api_v1.json`](../contracts/GeneData_catalog_api_v1.json)。

状态含义：

- `首发`：第四阶段必须实现并验收；
- `保留`：已有独立能力，继续使用但不复制；
- `延后`：本阶段禁止顺带实现。

## 2. 通用响应规则

- 列表：`items`、`total`、`limit`、`offset`；
- 科研对象 URL 使用 code，不使用数据库主键作为公开身份；
- 时间使用带时区 ISO 8601；
- 写入只接受字段白名单，未知字段返回 `400`；
- 不可见对象统一 `404`，可见但角色不足返回 `403`；
- 生命周期或 stale digest 冲突返回 `409`；
- 响应不出现 `file_path`、服务器绝对路径、内部 URI、密码、Token 或未授权对象摘要；
- public detail 只返回 Profile 声明的公开 metadata 和 Context 投影。

## 3. Session API

| 方法与路径 | 状态 | 调用者 | 用途与边界 |
| --- | --- | --- | --- |
| `GET /gd/api/catalog/session/` | 首发 | 所有人 | 设置/刷新 CSRF cookie；返回认证状态，登录时返回最小用户信息和可见导航能力 |
| `POST /gd/api/catalog/session/login/` | 首发 | 匿名 | Django Session 登录；通用失败信息、限流、session rotation，不泄露账号存在性 |
| `POST /gd/api/catalog/session/logout/` | 首发 | 已登录 | CSRF 保护并注销当前 Session |

不提供自助注册、密码重置、Basic Auth 或机器 Token API。

## 4. Registry/Profile 只读 API

| 方法与路径 | 状态 | 调用者 | 用途与边界 |
| --- | --- | --- | --- |
| `GET /gd/api/catalog/registry/asset-profiles/` | 首发 | 已登录 | 返回当前、未弃用的资产 Profile 安全摘要和表单 schema |
| `GET /gd/api/catalog/registry/context-profiles/` | 首发 | 已登录 | 返回当前、未弃用的 Context Profile 安全摘要和表单 schema |
| `GET /gd/api/catalog/registry/namespaces/` | 首发 | 已登录 | 返回名称、格式提示、允许目标和 resolver 模板，不返回内部路径 |
| `GET /gd/api/catalog/registry/relations/` | 首发 | 已登录 | 返回关系显示名、方向和安全说明；具体可用关系仍由 source Profile 决定 |

Profile 的创建、修改、弃用和发布继续使用 Git 管理，不提供网页写入 API。

## 5. Project 与成员 API

| 方法与路径 | 状态 | 调用者 | 用途与边界 |
| --- | --- | --- | --- |
| `GET /gd/api/catalog/projects/` | 首发 | 已登录 | 只列出当前用户所属 Project |
| `POST /gd/api/catalog/projects/` | 首发 | 已登录 | 调用 `create_project`，创建者同时成为唯一 owner |
| `GET /gd/api/catalog/projects/{project_code}/` | 首发 | Project 成员 | Project 基本信息和当前用户角色 |
| `GET /gd/api/catalog/projects/{project_code}/members/` | 首发 | Project 成员 | 成员列表；不提供全站用户目录 |
| `POST /gd/api/catalog/projects/{project_code}/members/` | 首发 | owner/manager | 使用精确 username 添加成员；权限和原因规则由 service 执行 |
| `PATCH /gd/api/catalog/projects/{project_code}/members/{user_id}/` | 首发 | owner/manager | 调整角色；manager 不得管理 owner |
| `DELETE /gd/api/catalog/projects/{project_code}/members/{user_id}/` | 首发 | owner/manager | 移除成员；最后 owner 保护，敏感操作要求原因 |
| `GET /gd/api/catalog/projects/{project_code}/audit-events/` | 首发 | Project 成员 | 分页读取授权范围内的不可变审计事件，可按 asset/context/event type 筛选 |

Project 详情可展示名称、描述及受控导入已有的 BioProject 等外部编号，但首发不提供 Project 内容或外部编号更新 API：当前核心审计事件没有 Project 内容变更目标，不能在无审计事实的情况下开放在线维护。不提供 Project 删除 API。

## 6. DataAsset API

| 方法与路径 | 状态 | 调用者 | 用途与边界 |
| --- | --- | --- | --- |
| `GET /gd/api/catalog/assets/` | 首发 | 所有人 | 授权后筛选；支持受限 `q`、`asset_code`、`project_code`、`data_type_key`、`profile_key`、`status`、`visibility`、`context_code`、namespace/value、`limit/offset`；不做无界 metadata JSON 搜索 |
| `GET /gd/api/catalog/assets/{asset_code}/` | 首发 | 有读取权限者 | 资产详情、公开/完整 metadata 投影、文件、Context、关系和外部编号 |
| `PATCH /gd/api/catalog/assets/{asset_code}/draft/` | 首发 | 有编辑权限者 | 只维护 draft 的名称、版本、描述、visibility、metadata、Context 链接和资产关系；要求 `content_digest` |
| `POST /gd/api/catalog/assets/{asset_code}/transitions/` | 首发 | 按生命周期角色 | body 中 action 仅允许 submit/return/approve/withdraw_approval/release/archive；按规则要求 reason |
| `POST /gd/api/catalog/assets/{asset_code}/external-identifiers/` | 首发 | 有编辑权限者 | 调用 ExternalIdentifier service；目标固定为该资产 |
| `DELETE /gd/api/catalog/assets/{asset_code}/external-identifiers/{identifier_id}/` | 首发 | 有编辑权限者 | 受生命周期、权限和审计约束，不允许直接 ORM 删除 |
| `GET /gd/api/catalog/assets/{asset_code}/files/{file_code}/content/` | 首发 | 有文件读取权限者 | `GET/HEAD` 受控交付；逐节点授权；内部重定向头仅供可信代理使用，最终客户端不收到内部地址或服务器路径 |
| `GET /gd/api/catalog/assets/{asset_code}/jbrowse/status/` | 首发 | 有资产读取权限者 | 返回是否可进入、阻断原因的安全代码和必要版本信息 |
| `GET /gd/api/catalog/assets/{asset_code}/jbrowse/config/` | 首发 | 有资产读取权限者 | 复用 DataAsset JBrowse service；配置中的文件 URI 只能指向受控交付入口 |

首发不提供普通用户 `POST /assets/` 和文件成员写 API。资产及文件成员继续由受控批量导入建立；网页创建/上传须先解决文件摄取授权。也不提供 DataAsset 物理删除 API，退出使用 archive 和新版本 `supersedes`。

## 7. Context API

| 方法与路径 | 状态 | 调用者 | 用途与边界 |
| --- | --- | --- | --- |
| `GET /gd/api/catalog/contexts/` | 首发 | 已登录 Project 成员 | 支持 project、type、profile、status、code 和分页；匿名不提供全局 Context 目录 |
| `GET /gd/api/catalog/contexts/{context_code}/` | 首发 | 所属 Project 成员 | 完整 Context 详情、关系和外部编号 |
| `PATCH /gd/api/catalog/contexts/{context_code}/draft/` | 首发 | 有编辑权限者 | 维护 draft metadata、名称、描述及 Context 关系；要求 `content_digest` |
| `POST /gd/api/catalog/contexts/{context_code}/transitions/` | 首发 | owner/manager | action 仅允许 activate/archive；归档要求 reason 并检查活动资产引用 |
| `POST /gd/api/catalog/contexts/{context_code}/external-identifiers/` | 首发 | 有编辑权限者 | 调用 ExternalIdentifier service，目标固定为该 Context |
| `DELETE /gd/api/catalog/contexts/{context_code}/external-identifiers/{identifier_id}/` | 首发 | 有编辑权限者 | 受状态、权限和审计约束 |

首发不提供普通用户 Context 创建和物理删除；Context 由受控导入建立，身份变化创建新 Context，不覆盖或删除历史事实。公开 Context 只作为公开 DataAsset 详情中的受控投影返回。

## 8. 审核队列 API

| 方法与路径 | 状态 | 调用者 | 用途与边界 |
| --- | --- | --- | --- |
| `GET /gd/api/catalog/reviews/` | 首发 | owner/manager | 返回其可审核 Project 中 submitted/approved 资产；支持 project/status/type 和分页 |

`submitted_at` 来自资产最近一次 `asset_submitted` 审计事件；重新提交时更新为新一次提交时间，无对应事件时为 `null`，不以 `updated_at` 替代，也不新增字段。

审核详情复用 DataAsset 详情，审核动作复用 transition API，不创建平行 review serializer、service 或资产页面。

## 9. 保留与延后 API

| 能力 | 状态 | 处理 |
| --- | --- | --- |
| `/gd/api/files/browser-assets/<file_id>/` | 保留 | 只供 JBrowse 配置生成的受控文件交付，不加入普通导航 |
| `/gd/api/files/codonw/...` | 保留 | 独立工具能力；不作为新仓资产事实来源 |
| `/gd/api/integrations/...` | 保留 | 独立集成应用，需继续遵守文件和授权边界 |
| 文件上传、暂存、未挂接文件目录 | 延后 | 需要独立摄取与 Project 归属设计 |
| 机器 Token、服务账号、scope、Manifest/批量选择 | 延后 | 等待独立 Token/API ADR |
| AnalysisRun/ProcessingRun | 延后 | 等待血缘 ADR |
| Profile/Registry 网页写入 | 延后 | 继续 Git 版本管理 |

## 10. 前端导航

首发顶部导航只设置：

1. 数据资产；
2. 我的项目；
3. 审核队列（仅 owner/manager 显示）；
4. 工具；
5. 用户菜单。

不恢复 Accession、Sample、Assembly、Annotation、Dataset 或旧 JBrowse 导航。

## 11. 前端页面清单

| 路由 | 页面 | 状态 | 主要内容与边界 |
| --- | --- | --- | --- |
| `/login` | 登录页 | 首发 | Session 登录、通用失败信息；不提供注册或 Token |
| `/assets` | 数据资产目录 | 首发 | 搜索、筛选、分页、公开/成员可见资产；首页 `/` 重定向至此 |
| `/assets/:assetCode` | 数据资产详情 | 首发 | 概览、metadata、文件、Context、外部编号、资产关系、版本和可用操作；逐节点投影 |
| `/assets/:assetCode/edit` | DataAsset 草稿编辑 | 首发 | 仅 draft 非文件内容；文件成员只读并提示由受控导入维护；并发冲突不静默覆盖 |
| `/assets/:assetCode/browser` | DataAsset JBrowse | 首发 | 仅状态 ready 且用户有权限时进入；配置按 asset_code 获取 |
| `/projects` | 我的项目 | 首发 | 只显示用户所属 Project 和角色 |
| `/projects/:projectCode` | Project 工作区 | 首发 | Overview、Assets、Contexts、Members、Audit 五个 tab；tab 复用组件，不拆重复页面 |
| `/projects/:projectCode/contexts/:contextCode` | Context 详情 | 首发 | 完整 metadata、关系、外部编号、状态和允许操作 |
| `/projects/:projectCode/contexts/:contextCode/edit` | Context 草稿编辑 | 首发 | Profile 驱动表单、关系和标识维护；要求 content digest |
| `/reviews` | 审核队列 | 首发 | owner/manager 的 submitted/approved 资产；点击后复用资产详情和生命周期动作 |
| `/tools/codonw` | CodonW 工具 | 保留 | 现有独立工具，不复制或重构为新仓核心页面 |
| `/403`、`/404` | 权限与不存在 | 首发 | 不泄露对象存在性；统一返回首页/资产目录路径 |

## 12. 页面中不单独建立的对象

- 文件没有独立全局目录页，只在 DataAsset 详情中展示；
- ExternalIdentifier 没有全局页面，只在其 Project/DataAsset/Context 下展示和维护；
- 关系没有全局图谱页，首发只在资产或 Context 详情中展示；
- Profile 没有管理页面，只在表单中作为受控选项和字段说明；
- 审核详情不复制资产详情页；
- Project Context 列表使用 Project 工作区 tab，不再创建平行入口；
- 不创建 `New`、`V2`、`Final` 页面或组件。

## 13. 首发页面共同状态

每个页面必须处理：loading、empty、forbidden/not-found、validation error、stale conflict、server error 和 retry。按钮隐藏只改善体验，不能替代后端授权。公开页面不得先请求私有 Project、成员或完整 Context 后再由前端过滤。
