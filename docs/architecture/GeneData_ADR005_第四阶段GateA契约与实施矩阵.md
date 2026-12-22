---
title: GeneData ADR-005 第四阶段 Gate A 契约与实施矩阵
status: active
owner: 徐杨珂
last_reviewed: 2026-12-22
supersedes: null
---

# GeneData ADR-005 第四阶段 Gate A 契约与实施矩阵

## 1. 状态与边界

本文落实已批准的第四阶段 Gate A，只固定正式 API、授权、字段投影、并发、错误、前端复用和后续实现去向。基线为 commit `2dc17ee942b4b6ee5c1ba651a378cc05f69aef10`。

当前事实：Gate B 已由 [独立批准记录](../audits/GeneData_ADR005_第四阶段GateB批准记录_20261208.md)正式授权，`/gd/api/catalog/` 前三批共 27 个端点已提交推送，第三批普通 CI #66 成功，详见[交付状态](../audits/GeneData_ADR005_第四阶段GateB第三批交付状态_20261222.md)；第四批文件/JBrowse/Review 共 4 个端点已在工作区本地实现并通过[修复复评](../audits/GeneData_ADR005_第四阶段GateB第四批修复复评_20261222.md)，尚未提交推送或运行远程 CI。机器契约当前为 31/31 个端点。本身不授权 Gate C；页面、model、migration、开发或生产数据库仍未获授权。

机器可校验的端点清单位于 [`docs/contracts/GeneData_catalog_api_v1.json`](../contracts/GeneData_catalog_api_v1.json)。JSON 中逐端点 `implemented` 是当前实现事实；不能由 Gate B 获批推断所有端点已完成。

## 2. 全局契约

### 2.1 身份与传输

- 正式前缀唯一为 `/gd/api/catalog/`；旧 `/gd/api/v1/`、Dataset、FileRelation 和旧专业实体路由不得恢复。
- 人工界面只使用 Django Session；所有不安全方法，包括登录，必须验证 CSRF。
- `GET`、`HEAD` 不改变状态；`POST`、`PATCH`、`DELETE` 要求 JSON 请求，文件内容响应除外。
- 科研对象 URL 使用 `asset_code`、`context_code`、`project_code` 和 `file_code`；不使用科研对象数据库主键作为公开身份。
- 机器 Token、服务账号和 scope 不属于第四阶段，等待独立 ADR。

### 2.2 成功响应

- 列表统一为 `items`、`total`、`limit`、`offset`；Registry 小列表允许省略分页但仍返回 `items`、`total`。
- 单对象直接返回对象字段，不再套一层动态模型名。
- 创建成功返回 `201`；读取或修改成功返回 `200`；无响应体的注销和删除返回 `204`。
- 时间均为带时区 ISO 8601；空值用 JSON `null`，不使用空字符串冒充未知时间。
- DataAsset、Context 和 Project 的公开身份只使用 code；用户成员操作允许使用内部 `user_id`，但不提供全站用户目录。

### 2.3 错误响应

统一结构：

```json
{
  "error": {
    "code": "validation_error",
    "message": "Request validation failed.",
    "fields": {"profile_key": ["This field is required."]}
  }
}
```

`fields` 只在安全的字段校验错误中出现。不得返回异常类、SQL、文件路径、对象是否存在的额外线索或 Python traceback。

| HTTP | `error.code` | 适用情形 |
| --- | --- | --- |
| 400 | `validation_error`、`unsupported_action` | 语法、字段、筛选或动作不合法 |
| 401 | `authentication_required`、`invalid_credentials` | 未登录或登录失败；登录失败不区分用户名和密码 |
| 403 | `permission_denied`、`csrf_failed` | 已识别用户无权操作，或 CSRF 失败 |
| 404 | `not_found` | 对象不存在，或为避免泄露而隐藏对象存在性 |
| 409 | `content_conflict`、`state_conflict`、`last_owner_required` | 过期摘要、状态冲突或最后 owner 保护 |
| 429 | `rate_limited` | 登录或高频查询限流 |
| 500 | `internal_error` | 未预期错误；客户端只看到通用文本 |

未登录访问非公开对象返回 `404`，不得通过 `401/403` 暴露对象存在。已登录但无成员资格的私有对象同样返回 `404`。只有用户已经有对象读取权而缺少某个动作权限时才返回 `403`。

### 2.4 禁止响应字段

任何 JSON、错误、下载头或 Registry schema 都不得包含：`file_path`、服务器绝对路径、内部重定向地址、`normalized_value`、`schema_digest`、密码、secret、完整 token 或可执行规则。Registry 只输出声明式字段、显示信息、允许关系和 resolver 模板。

## 3. Session 与授权契约

### 3.1 Session 响应

匿名 `GET /session/`：

```json
{"authenticated": false, "user": null, "capabilities": {"catalog_read": true}}
```

登录后只返回：

```json
{
  "authenticated": true,
  "user": {"username": "researcher", "display_name": "Researcher"},
  "capabilities": {"catalog_read": true, "project_create": true, "review_queue": true}
}
```

不返回邮箱、用户数据库主键、权限全集、密码状态或后台管理员信息。登录成功必须轮换 Session；登录接口使用独立 throttle scope；停用用户与错误凭据都返回同一个 `invalid_credentials`。

### 3.2 角色矩阵

| 能力 | 匿名 | viewer | contributor | manager | owner |
| --- | --- | --- | --- | --- | --- |
| released + public 资产读取 | 是 | 是 | 是 | 是 | 是 |
| Project 内部资产、Context 和审计读取 | 否 | 是 | 是 | 是 | 是 |
| 创建 Project | 否 | 是 | 是 | 是 | 是 |
| 创建/维护本人创建的 draft | 否 | 否 | 是 | 是 | 是 |
| 提交资产审核 | 否 | 否 | 是 | 是 | 是 |
| 退回、批准资产 | 否 | 否 | 否 | 是 | 是 |
| 发布、归档资产 | 否 | 否 | 否 | 否 | 是 |
| 激活、归档 Context | 否 | 否 | 否 | 是 | 是 |
| 管理 viewer/contributor/manager | 否 | 否 | 否 | 是，不能管理 owner | 是 |
| 授予、变更、移除 owner | 否 | 否 | 否 | 否 | 是，且保留最后 owner |

前端可以按能力隐藏按钮，但后端必须在每次请求重新调用唯一 service 校验，不能信任前端状态。

## 4. `content_digest` 并发契约

`content_digest` 不是数据库字段，也不是第二份事实来源。它按现有 `asset_content_snapshot` 或 `context_content_snapshot` 取得当前可编辑内容，再使用现有 `canonical-json-sha256-v1` 算法计算。

读取详情时返回当前 `content_digest`。修改 draft 时客户端必须原样提交；后续 Gate B 只能在 owning write service 内按以下顺序处理：

1. 开启事务并 `select_for_update` 锁定目标对象；
2. 重新读取关系、标识和成员内容，计算当前摘要；
3. 使用常量时间比较客户端摘要与当前摘要；
4. 不一致则返回 `409 content_conflict`，不得产生任何部分修改或审计事件；
5. 一致才执行现有校验和写入，响应返回新的摘要。

摘要覆盖名称、描述、metadata、Profile 固化引用、外部编号及稳定关系。DataAsset 摘要还覆盖版本、visibility 和文件成员；Context 摘要覆盖 Context 关系。状态转换不使用 `content_digest`，继续由生命周期 service、事务锁和状态机负责。

## 5. 端点到唯一实现矩阵

字段级请求和响应由机器契约完整列出；下表固定 owning service 和当前缺口。`扩展`表示只能扩展现有 owning service，不能新建平行实现；`Gate B 新增`表示当前没有读取 service，后续只能在指定模块增加一份实现。

| 端点组 | 唯一 service 去向 | 当前状态 | Gate B 约束 |
| --- | --- | --- | --- |
| Session 3 项 | Django `authenticate/login/logout/get_user` | 框架现有 | 只增加薄适配、CSRF、轮换和限流，不复制认证 |
| Registry 4 项 | `data_asset_registry_service.load_data_asset_registry` | 已存在 | 只做安全投影，不返回路径、digest 或可执行内容 |
| Project 列表/详情/成员读取/审计 | `project_query_service` | 第一批已新增 | 一个只读模块；先按成员过滤，再投影和分页 |
| Project 创建/成员写入 | `project_service` | 已存在 | view 不直接写 ORM；保持最后 owner 和 reason 规则 |
| Asset 列表/详情/审核队列 | `data_asset_query_service` | 第二批已扩展列表与详情；审核队列待后续批次 | 加受限搜索、状态筛选、详情和审核查询，不新建第二查询层 |
| Asset draft/生命周期/关系 | `data_asset_service` | 第二批已扩展核心 draft 与生命周期 | 摘要比较必须在锁内；view 不拼接关系写入 |
| Asset/Context 外部编号 | `external_identifier_service` | 已存在 | 不返回 `normalized_value`，删除前重验目标及生命周期 |
| 文件内容 | `data_asset_access_service` | 已存在 | 逐文件重新授权；只通过受控响应，不返回路径 |
| JBrowse 状态/配置 | `jbrowse_asset_config_service` | 已存在 | URI 只指向受控文件入口；失败只返回安全原因码 |
| Context 列表/详情 | `context_query_service` | 第三批已新增 | 一个只读模块；不提供匿名全局 Context 目录 |
| Context draft/关系/生命周期 | `context_service` | 扩展或已存在 | 摘要比较在锁内；不得绕过 Profile 和引用检查 |

Gate B 只能新增 `project_query_service.py` 和 `context_query_service.py` 两个已识别的只读缺口；其他能力必须扩展表中 owning service。若实际需要新的核心 service、稳定模型或授权事实，应停止并重新评审。

## 6. 端点字段与错误补充

### 6.1 Registry

Profile 响应只输出 key、family、version、声明式 `metadata_schema`、`public_metadata_fields`、文件角色和关系基数。Namespace 响应只输出显示值、格式提示、允许目标和安全 resolver 模板。未知或已弃用项不作为当前可选项；查询参数不合法返回 `400 validation_error`。

### 6.2 Project

Project 创建请求只接受 `project_code`、`project_name`、`description`，创建者由 Session 决定并成为唯一 owner。成员新增只接受精确 `username`、`role`、`reason`，不提供模糊用户搜索。成员写入直接映射 `ProjectServiceError`、`ProjectPermissionDenied`、`ProjectMembershipConflict` 和 `LastProjectOwnerError`，分别转为安全的 400/403/409；不得原样返回异常文本。

### 6.3 DataAsset

列表只允许机器契约中的显式筛选字段；`q` 仅匹配 code、名称和描述，不扫描任意 metadata JSON。详情对匿名用户使用 Profile 的公开 metadata 和 Context 投影，并省略 `project_code`、当前用户角色、创建者和审计信息；成员读取完整投影。当前内部 `data_asset_query_service` 会统一投影 `project_code`，Gate B 必须在扩展该 owning service 时修正，不能直接把内部投影暴露给匿名 API。文件只返回 `file_code`、角色、顺序、主文件标记和安全可用状态，不返回路径或内部文件主键。

draft PATCH 不接受文件成员、`project_code`、状态、创建者、Profile 固化字段或服务器路径。Context 链接和资产关系使用 code、关系 key 和 position；写入仍由 `data_asset_service` 验证同 Project、跨 Project 公开参考、基数和防环。

### 6.4 Context

Context 目录必须有当前用户可访问的 `project_code`，匿名没有全局列表。详情只对所属 Project 成员开放。draft PATCH 不接受 Project、状态、创建者或 Profile 固化字段；关系使用 `target_context_code` 和 `relation_type`。外部编号输入使用 namespace key 与用户显示值，标准化值只在 service 内使用。

第三批实施补充：

- Context 草稿 `relations` 是完整替换的出向关系集合；省略表示不改，空数组表示清空。全部修改在同一事务中验证并只生成一条内容变更审计；不允许跨 Project、重复关系或不可用目标。
- 未变化的关系保留原 Registry 版本；新增关系使用当前 Registry 规则，继续执行既有 Profile、基数及防环校验。
- 外部编号 POST/DELETE 不新增摘要参数；复用目标锁、draft 限制和权限复核。其修改会改变下一次草稿摘要，旧草稿 PATCH 返回 `409 content_conflict`。
- 编号删除必须同时匹配 URL 对象及编号 ID；目标不可见或编号不属于该目标均返回 `404`。冻结对象沿用既有 identifier service 的编辑拒绝语义（`403`），编号重复或并发删除冲突返回安全 `409`。
- 创建编号返回的 `resolver_url` 使用固定 Namespace 版本和 URL 编码，仅允许无凭据的 HTTPS 链接；不可解析或不安全时为 `null`，不访问外部网络。
- 本批写入口仅接受 JSON；非对象、未知字段和非法请求格式均返回安全校验错误。

### 6.5 文件和 JBrowse

文件内容请求同时绑定 `asset_code` 与 `file_code`，授权失败统一隐藏存在性。`HEAD` 与 `GET` 使用相同授权；Range、缓存和内部加速不得绕过授权。JBrowse `status` 只返回安全状态码；`config` 中所有数据 URI 必须指向受控交付端点。

JBrowse 关联参考资产不存在、关系不明确或当前用户无权读取时，对外均返回 `asset_unavailable`；不得把 service 内部的关系或授权失败原因直接返回给客户端。已授权关联资产的文件就绪错误可返回固定允许清单中的安全状态码，未知错误同样折叠为 `asset_unavailable`。

交付语义补充：Django 仅向可信反向代理发送 `X-Accel-Redirect` 内部头，由反向代理解析受保护路径并在最终客户端响应中移除该头；浏览器不得收到内部重定向地址或服务器路径。本地测试只证明 Django 授权与受控响应生成，不证明真实代理的 `HEAD`、Range/206、内部 location 与响应头过滤。后者必须在部署验收中单独验证。

### 6.6 审核队列

`GET /reviews/` 只查询当前用户为 owner 或 manager 的 Project，先完成授权限定，再进行 submitted/approved 状态、数据类型和项目筛选、计数及分页。`submitted_at` 取该资产最近一次 `asset_submitted` 不可变审计事件的 `created_at`；退回后重新提交则显示重新提交时间。缺少对应事件时为 `null`，不得用 `updated_at` 冒充，不新增数据库字段。审核详情及动作继续复用资产详情与生命周期接口。

## 7. 前端复用矩阵

| 目标 | 复用现有实现 | Gate C 唯一新增位置 | Gate A 决定 |
| --- | --- | --- | --- |
| 应用壳和语言 | `App.vue`、现有 i18n | 无平行 App | 所有新页面进入同一壳 |
| 顶部导航 | `TopNavBar.vue`、`topNavConfig.mjs` | 原文件扩展 | 不创建第二导航系统 |
| 路由 | `src/router/index.js` | 原文件扩展 | `/` 最终指向 `/assets`；Gate A 不改路由 |
| HTTP | 已安装 axios，目前无集中业务 client | `src/api/catalogClient.js` | 只允许一份 Session/CSRF/error 适配器 |
| Session 状态 | 当前无正式实现 | `src/composables/useCatalogSession.js` | 不把权限散落到页面本地存储 |
| 列表筛选分页 | 当前无通用组件 | `CatalogFilterBar.vue`、`CatalogPagination.vue` | Assets/Contexts/Reviews 共用 |
| 生命周期动作 | 当前无正式实现 | `AssetLifecycleActions.vue` | 详情和审核队列共用，不复制审核页动作 |
| Profile 表单 | 当前无正式实现 | `ProfileMetadataForm.vue` | 只渲染安全声明式 schema，不执行规则代码 |
| 关系/标识编辑 | 当前无正式实现 | `RelationEditor.vue`、`ExternalIdentifierEditor.vue` | Asset/Context 共用，目标类型由 props 限定 |
| Project 工作区 | 当前无正式实现 | 一个 `ProjectWorkspaceView.vue` | Overview/Assets/Contexts/Members/Audit 使用 tab，不拆重复页面 |
| JBrowse | 现有受控后端能力 | 一个 DataAsset browser view | 只从 asset_code 获取状态和配置 |
| CodonW | `CodonWTool.vue` | 无 | 保留独立工具，不改成核心事实来源 |

`New`、`V2`、`Final` 页面或第二套 API client 均禁止。页面清单以已批准的第四阶段清单为唯一范围。

## 8. Gate A 可执行契约测试

`files.tests.api.test_phase4_gate_a_contract` 验证：

1. 机器契约恰好包含批准的 31 个端点且没有重复；
2. 不安全方法全部要求 CSRF，匿名只出现在明确端点；
3. JSON 投影不包含禁止字段；
4. draft PATCH 强制要求 `content_digest`；
5. 摘要算法确定，内容变化必然改变摘要；
6. 前三批 27 个端点与第四批文件内容、JBrowse 状态/配置、审核队列 4 个端点均标记为已实现并可解析；第四批目前仅为工作区本地状态；
7. `project_query_service` 与 `context_query_service` 均已实现，Gate B 不再存在计划新增的 query service 缺口。

现有 `test_data_asset_access_service`、`test_data_asset_query_service`、`test_project_service`、`test_context_write_service` 和 `test_data_asset_concurrency` 继续作为 service 边界证据。Gate A 不重复这些业务测试。

上述临时断言已在第一至三批实现中替换为逐端点实现状态、路由解析、Session/CSRF、权限投影、内容摘要并发保护、错误映射和查询测试；未实现端点继续保持不可解析断言。

## 9. Gate A 完成与后续审批

Gate A 完成需要：机器契约和本文一致、契约测试通过、独立评审确认无未决安全语义，并由用户另行批准 Gate B。以上条件已满足，Gate B 已获独立批准；前三批均已完成独立提交推送和普通 CI；第三批 Context/ExternalIdentifier 的本地验证与复评见[复评记录](../audits/GeneData_ADR005_第四阶段GateB第三批Context与外部编号修复复评_20261222.md)，提交与 CI 见[交付状态](../audits/GeneData_ADR005_第四阶段GateB第三批交付状态_20261222.md)。这不代表其余正式 API、前端页面、migration、数据库或生产部署已经完成。
