---
title: GeneData ADR-005 第四阶段正式 API 与前端实施方案
status: active
owner: 徐杨珂
last_reviewed: 2026-12-22
supersedes: null
---

# GeneData ADR-005 第四阶段正式 API 与前端实施方案

## 1. 文档状态

本文依据已完成开发与 CI 收口的 ADR-005 前三阶段，规划第四阶段正式用户 API 和前端。本文于 2026-12-08 正式批准为 `active`，并先批准完成 Gate A“契约、授权与页面边界固定”。Gate A 通过独立评审后，用户于同日另行批准进入 Gate B“正式后端 API”。

当前批准允许按 Gate A 契约分批实施和评审 Gate B 后端 API；第一批 Session、Registry 和 Project API 已由 commit `ddcee87c9067ba1711dd564ced6b6d70ba0ad697` 独立提交推送，普通 CI run `47966590216` 成功。第二批 DataAsset 核心 API 已由 commit `1b062022406b7f04ff5d90a48a59386256d7bef9` 独立提交推送，普通 CI #65 / `50242257245` 成功，详见 [第二批交付状态](../audits/GeneData_ADR005_第四阶段GateB第二批交付状态_20261218.md)。第三批 Context/ExternalIdentifier 共 8 个端点经修复复评后，由 commit `a2e9255aa19880caf74243a3d393cdb4c85a7537` 独立提交推送，普通 CI #66 / `50941453663` 成功，详见[第三批交付状态](../audits/GeneData_ADR005_第四阶段GateB第三批交付状态_20261222.md)。第四批文件内容、JBrowse 状态/配置及审核队列共 4 个端点已在工作区本地实现并通过[修复复评](../audits/GeneData_ADR005_第四阶段GateB第四批修复复评_20261222.md)，当前机器契约为 31/31；第四批尚未提交、推送或运行远程 CI。本地实现不等于开发或生产业务数据库验收。仍不授权 Gate C 前端页面与 G7、model、migration、开发或生产数据库操作、生产部署、真实数据导入、网页上传或 Token 实现。Gate B 详细授权边界见 [Gate B 批准记录](../audits/GeneData_ADR005_第四阶段GateB批准记录_20261208.md)。

正式 API 与页面逐项清单见 [第四阶段正式 API 与前端页面清单](GeneData_ADR005_第四阶段正式API与前端页面清单.md)。

## 2. 当前事实与阶段目标

当前代码已经具备：

- `DataAsset`、`DataFile`、`AssetFileMembership`、`ContextEntity`、三类通用关系、`ExternalIdentifier` 和 `ProjectMembership`；
- 唯一的 Project、DataAsset、Context、ExternalIdentifier、授权、查询、导入和审计 service；
- JBrowse 的 DataAsset 配置、索引和受控文件交付 service；
- 受控批量导入命令和 G5/G6 验收；
- 中性前端应用壳与保留的 CodonW 工具。

当前尚未具备普通科研用户使用的新仓正式 API 和前端。第四阶段目标是让用户围绕“我需要什么数据、这些数据由什么文件组成、与什么上下文和参考资产关联、能否使用以及如何审核发布”完成发现和治理，不把系统重新做成以实验记录或科研对象为主的电子实验记录平台。

## 3. 本阶段范围

### 3.1 纳入范围

1. Django Session 登录、退出和当前用户状态；
2. DataAsset 列表、筛选、详情和受控文件下载；
3. Project 工作区、成员列表和成员角色管理；
4. Context 列表、详情、草稿维护、激活和归档；
5. DataAsset 草稿的非文件内容维护及生命周期操作；
6. ExternalIdentifier 的受控维护；
7. 审核队列、批准、退回、撤回批准、发布和归档；
8. 当前 Registry/Profile 的安全展示，供表单和详情页解释数据类型；
9. DataAsset 驱动的 JBrowse 入口；
10. API、前端行为、权限和端到端验收测试。

### 3.2 明确不纳入

- 不执行 `0033` 至 `0036` 的开发或生产 migration；
- 不部署生产，不导入或迁移旧生产数据；
- 不恢复 Dataset、FileRelation、旧专业实体、旧页面或 `/gd/api/v1/`；
- 不新增长期兼容层、双读、双写或旧表 fallback；
- 不设计或实现机器 Token、服务账号、scope、签名 URL或凭证管理；
- 不实现用户网页上传、任意服务器路径选择或未挂接 DataFile 浏览；
- 不实现 Profile 在线编辑、发布或动态执行规则；
- 不实现 AnalysisRun/ProcessingRun 血缘；
- 不增加对象级 ACL、私有跨 Project 共享或多 Project 共同所有；
- 不把 CodonW 重写为新仓核心，也不把具体工具字段放入通用核心模型。

## 4. 强制架构边界

### 4.1 唯一 API 前缀

正式用户 API 统一使用：

```text
/gd/api/catalog/
```

不得复活旧 `/gd/api/v1/`，不得同时增加 `/api/catalog/`、`/gd/api/v2/` 等平行公开前缀。现有 `/gd/api/files/browser-assets/...` 只作为 JBrowse 受控内部文件交付继续保留，不作为普通用户目录 API。

### 4.2 人类用户认证

- 第四阶段只使用 Django Session 和 CSRF；
- 所有写操作要求有效登录、有效 CSRF 和 service 级权限复核；
- 匿名调用只允许读取 `released + public` 的资产及其批准公开的投影；
- 登录失败采用通用错误并限流，不泄露用户名是否存在；
- 不使用 Basic Authentication 作为正式前端契约；
- 机器访问必须等待独立 Token ADR，不得临时复用已退出的 `DataAccessToken`。

### 4.3 Service 是唯一业务写边界

View/serializer 只做协议解析、字段白名单和错误映射，不得直接 `model.save()` 或直接增删关系。所有写操作必须调用现有唯一 service；确需补充能力时扩展 owning service，不创建 `*_v2`、平行 service 或第二套授权逻辑。

DataAsset 草稿更新采用一个原子契约，统一更新 metadata、Context 链接和资产关系。API 不提供绕过 Profile/Registry 校验的零散关系写入口。

### 4.4 文件成员边界

当前 `DataFile` 没有独立的 owning Project，也没有“未挂接文件对哪个用户可见”的授权事实，因此：

- 正式 API 只返回用户已获授权 DataAsset 下的文件成员；
- 文件内容必须同时重新校验 DataAsset、`AssetFileMembership`、Profile 文件角色、DataFile 当前性、物理状态、校验值和允许根目录；
- API 永不返回 `file_path`、服务器绝对路径或内部重定向地址；
- DataAsset 草稿 API不得接收任意 `data_file_id`、`file_code` 或服务器路径来新增/替换文件成员；
- 第四阶段文件成员只读，新增文件继续走 `import_data_batch` 等受控导入流程；
- 网页上传、暂存区、病毒/完整性检查、Project 归属和失败清理须由独立摄取方案批准后再实施。

### 4.5 不泄露对象存在性

- 列表必须先执行授权过滤，再执行筛选、排序和分页；
- 详情、关系、Context 投影和文件逐节点重新授权；
- 不可见对象、无 membership 文件和物理阻断文件统一返回不泄露存在性的 `404`；
- 已可见对象上的角色不足返回 `403`；
- 参数错误返回 `400`，并发或生命周期冲突返回 `409`；
- 响应不得包含私有 Project 成员、私有 Context、内部路径、未授权校验值或调试信息。

### 4.6 稳定标识与并发

- URL 使用 `project_code`、`asset_code`、`context_code` 和 `file_code`，不把数据库主键作为科研对象公开身份；
- 列表采用当前查询 service 的 `limit + offset`，响应固定为 `items/total/limit/offset`；
- DataAsset 和 Context 草稿响应提供基于内容快照的 opaque `content_digest`；
- 草稿写入必须提交预期 digest，service 在事务锁内比较；过期写入返回 `409`，避免页面覆盖其他用户修改；
- 生命周期操作在 service 事务内重新校验状态、内容、角色和跨 Project 目标。

## 5. 用户与主要流程

### 5.1 访客

搜索和查看已发布公开资产，查看批准公开的 metadata、Context 投影、外部编号、关系和可用文件，按授权下载文件或进入可用的 JBrowse 页面。

### 5.2 Project viewer/contributor

查看所在 Project 的内部资产和完整 Context；contributor 可维护自己创建的 draft、提交审核和维护允许的外部编号，但不能批准或发布。

### 5.3 Project manager/owner

查看审核队列，退回或批准资产；owner 可发布和归档。manager/owner 可激活或归档 Context；成员管理严格遵守最后 owner 保护和角色边界。

### 5.4 平台运维人员

继续通过受控批量导入、Registry Git 变更和 Django 管理边界完成文件摄取、Profile 维护及运维工作；第四阶段不新增动态 Profile 管理后台。

## 6. 三个实施 Gate

### Gate A：契约、授权与页面边界固定

Gate A 的已评审交付基线见 [第四阶段 Gate A 契约与实施矩阵](GeneData_ADR005_第四阶段GateA契约与实施矩阵.md)及其机器契约。Gate A 本身只形成申请条件；后续 Gate B 已由独立批准记录正式授权。

只固定契约和测试骨架，不批量实施业务代码：

1. 批准正式 API 和页面清单；
2. 固定 Session/CSRF、匿名读取、错误码、字段投影、分页和审计边界；
3. 为每个端点标明调用的唯一 service、允许角色和公开字段；
4. 固定 DataAsset/Context 草稿 `content_digest` 并发契约；
5. 固定 API 响应示例和前端 route name；
6. 建立契约测试，证明旧 URL 不恢复、响应不含路径、匿名不越权、写操作不绕过 service；
7. 形成 implementation matrix，列出新增 view/serializer/API client/page 与复用对象。

Gate A 完成标准：契约没有未决安全语义，文件摄取和 Token 明确排除，允许申请 Gate B。

### Gate B：正式后端 API

按清单分为小提交实施：

1. Session、Registry 只读投影和 Project API；
2. DataAsset 授权列表、详情、草稿非文件内容更新和生命周期 API；
3. Context、ExternalIdentifier、成员管理和审核队列 API；
4. 文件详情/内容交付及 DataAsset JBrowse 状态/配置 API；
5. 项目审计事件的受控查询；
6. OpenAPI 或等价机器可读契约，只描述当前已实现端点；
7. 权限矩阵、事务、并发、查询数和敏感字段回归。

Gate B 不新增 model 或 migration。若实施发现必须改变稳定数据结构、增加文件摄取身份或建立新授权事实，立即停止并另行评审。

Gate B 完成标准：全部端点调用新仓唯一 service，授权测试覆盖匿名、停用用户和四类 Project 角色，不存在旧结构 fallback。

### Gate C：正式前端与 G7 收口

1. 在现有 Vue 应用壳和集中 API 层内实现清单中的页面；
2. 路由、导航、按钮和字段按当前用户能力显示，但后端始终独立授权；
3. Profile 表单由 Registry 投影驱动，不在组件中重复硬编码类型规则；
4. 空状态、加载、分页、无权限、并发冲突、校验失败和文件阻断均有明确反馈；
5. 复用同一资产详情组件完成普通查看与审核，不复制 ReviewAssetV2 等页面；
6. JBrowse 只能从有权限且配置就绪的 DataAsset 进入；
7. 运行前端行为测试、构建和后端完整回归；
8. 在一次性 MySQL 中以合成用户运行 G7 端到端流程，验证搜索、详情、成员、审核、发布、公开读取、文件交付及旧表零访问。

Gate C 完成标准：普通用户可以使用新仓正式入口完成发现、查看和治理流程，API 与前端只使用新核心身份、关系和授权路径。

## 7. G7 验收场景

至少覆盖：

1. 匿名用户只能发现和查看 `released + public` 资产；
2. public metadata 和 Context 只返回 Profile 声明的公开字段；
3. viewer、contributor、manager、owner 的页面和 API 能力与 ADR-005 权限矩阵一致；
4. contributor 提交，manager/owner 退回或批准，owner 发布和归档；
5. 过期 `content_digest` 写入被拒绝且不产生部分修改；
6. 跨 Project `uses_reference` 每次读取重新验证公开发布状态；
7. 文件列表和下载逐文件授权，阻断、隔离、缺失和校验值无效文件不可交付；
8. 响应和日志不包含 `file_path`、凭据、内部 URI 或非授权对象信息；
9. Project 成员变更保留最后 owner，敏感变更要求原因并写审计；
10. 所有页面刷新和直接访问均能恢复权限状态；
11. 旧 Dataset/FileRelation/专业实体/Token 表不进入运行调用面；
12. 生产未部署、生产数据库未迁移的边界被保留。

## 8. 验证要求

后端至少执行：

```bash
cd django2
python manage.py check
python manage.py makemigrations --check --dry-run files
python manage.py test files --noinput
python manage.py check --deploy --fail-level ERROR --settings=filemanager.settings_production
```

前端至少执行：

```bash
cd vue_project
npm test
npm run build
```

另需执行 API 契约测试、逐角色权限矩阵、敏感字段扫描、运行时旧表访问断言、`git diff --check` 和普通远程 CI。G7 首次运行必须单独批准，固定 commit，使用一次性 MySQL 和合成数据，并独立下载校验证据。

## 9. 提交、回滚和部署边界

- Gate A 文档与测试契约独立提交；
- Gate B 按 Session/Project、Asset、Context/Identifier、文件/JBrowse 分小提交；
- Gate C 的 API client、页面、导航和测试按用户流程提交；
- 不把依赖升级、格式化、migration 或生产配置夹带进 Gate；
- 尚未部署的 Gate 通过回退对应提交恢复；
- 已发布 API 不通过静默改义回滚，必须保持契约或发布明确替代决策；
- 第四阶段收口后仍须单独制定新库部署、migration、回滚和真实数据验收方案，不能因 G7 成功直接操作生产。

## 10. 停止条件

出现以下任一情况立即停止并请求决策：

- 需要暴露未挂接 DataFile、服务器路径或新建文件上传能力；
- 需要恢复旧模型、旧 URL、双读、双写或 fallback；
- 需要新的核心 model、migration、对象级 ACL 或私有跨 Project 授权；
- 需要机器 Token、服务账号或对外批量下载；
- serializer/view 无法复用唯一 service；
- 匿名投影无法证明不泄露私有 metadata、Context、关系或 Project 信息；
- 阶段范围扩大到生产部署、真实数据或血缘模型。

## 11. 阶段完成标准

1. API 和页面清单中的首发项全部实现并有契约测试；
2. 正式前缀唯一，旧 URL 未恢复；
3. 所有写入通过唯一 service，所有读取先授权后投影；
4. 文件访问逐节点校验且不泄露路径；
5. 四类角色、匿名和停用用户权限矩阵通过；
6. G7 端到端验收和普通 CI 通过；
7. 不存在 Dataset、FileRelation、旧专业实体或旧 Token fallback；
8. Token、文件摄取、AnalysisRun 和生产部署继续标记为未完成；
9. 文档明确记录“第四阶段开发与 CI 收口完成，生产尚未部署”；
10. 生产 migration、部署和真实数据验收继续作为独立 Gate。
