---
title: GeneData ADR-005 第四阶段 Gate B 第三批 Context 与外部编号实施记录
status: reference
owner: 徐杨珂
last_reviewed: 2026-12-22
supersedes: null
---

# 第三批 Context 与外部编号实施记录

## 1. 授权与状态

基线 HEAD：`10885d9bb68f6251692bbc9ed3adf4ed1dba8683`。

用户批准“开始实施这一批”，范围为已经核对的 Context/ExternalIdentifier 共 8 个端点。实施依据是 active 的第四阶段方案、Gate A 契约和 Gate B 批准记录。

本文记录工作区本地实施与作者自评；后续首次独立评审发现两项并发缺陷，修复后复评结论见[独立记录](GeneData_ADR005_第四阶段GateB第三批Context与外部编号修复复评_20261222.md)。本批尚未暂存、提交、推送或运行远程 CI。前两批的提交及 CI 证据保持不变。

## 2. 本批实现

| 端点 | 行为与唯一实现 |
| --- | --- |
| GET `/contexts/` | 必须提供所属项目 code；复用已有可见性过滤，先授权后筛选、计数及分页 |
| GET `/contexts/{context_code}/` | 项目成员详情；每个关系目标再次授权，安全字段投影 |
| PATCH `/contexts/{context_code}/draft/` | owning Context service 锁内检查摘要；原子修改字段及出向关系 |
| POST `/contexts/{context_code}/transitions/` | 复用现有激活/归档、角色、完整性和引用检查 |
| POST `/contexts/{context_code}/external-identifiers/` | 复用编号 service、固定 Namespace、目标类型及唯一性校验 |
| DELETE `/contexts/{context_code}/external-identifiers/{identifier_id}/` | 按 URL 对象绑定编号，锁内再次验证编辑权限及生命周期 |
| POST `/assets/{asset_code}/external-identifiers/` | 同一编号 service，无平行写路径 |
| DELETE `/assets/{asset_code}/external-identifiers/{identifier_id}/` | 同一编号 service，不允许用别的目标编号删除 |

统一前缀为 `/gd/api/catalog/`。机器契约已更新为 27/31 个端点实现；剩余 4 个为文件内容、JBrowse 状态、JBrowse 配置及审核队列。

## 3. 文件清单

新增：

- `django2/files/services/context_query_service.py`：方案已批准的唯一 Context 查询缺口。
- `django2/files/tests/api/test_phase4_gate_b_context_identifier_api.py`：本批 API 回归。
- 本实施记录。

修改：

- `django2/files/catalog_api/serializers.py`：字段白名单、Context 请求及编号请求；非对象 JSON 的安全错误。
- `django2/files/catalog_api/urls.py`：注册本批 8 个端点。
- `django2/files/catalog_api/views.py`：薄适配与安全错误映射，JSON 请求限制；没有直接业务写 ORM。
- `django2/files/services/context_service.py`：摘要锁内校验、关系集合原子更新、状态冲突分类。
- `django2/files/services/external_identifier_service.py`：安全编号投影及并发删除冲突；保留原授权与写入路径。
- `django2/files/tests/api/test_phase4_gate_a_contract.py`：27 个已实现端点逐一解析，4 个未实现端点继续不可解析。
- `django2/files/tests/unit/test_data_asset_concurrency.py`：增加 Context 写锁争用后的过期摘要检查。
- `docs/contracts/GeneData_catalog_api_v1.json`：只更新本批实现状态及已补齐的 query service 状态。
- `docs/architecture/GeneData_ADR005_第四阶段GateA契约与实施矩阵.md`、`docs/architecture/GeneData_ADR005_第四阶段正式API与前端实施方案.md`、`docs/ACTIVE_DOCUMENTS.md`：同步工作区状态，不把本地结果写成 CI 或生产完成。

没有删除文件。model、migration、依赖、前端、生产配置均未改动。用户行为变化限于新增本批后端端点及明确拒绝非法请求。

## 4. 安全与事务自评

- 复用 `filter_visible_contexts`、`resolve_context_access` 和既有 Project 读取权限，不新增授权层。
- Context 不提供匿名全局目录；不存在与无权访问的对象均隐藏为 404。
- 草稿字段只允许批准字段；Profile 固化、Project、创建者和状态不能通过 PATCH 修改。
- Context 字段及关系写入在同一事务中完成；非法目标、重复关系、Profile 校验失败和过期摘要不会留下部分写入或审计。
- 关系目标仅解析同 Project 对象；不变关系保留原 Registry 固化版本，新增关系复用现有基数、防环与目标类型校验。
- 编号写入仅允许 draft；沿用既有 service 的冻结对象编辑拒绝 403，不改变生命周期策略。编号重复、锁内发现编号已删除返回安全 409。
- 编号修改改变内容摘要；客户端旧摘要不能覆盖后续内容。编号写入口未增加契约之外的 digest 参数。
- 编号创建响应不返回标准化字段或内部路径；resolver 只使用固定 Namespace 的无凭据 HTTPS URL，插值先编码，不能解析时为 null。
- 所有本批不安全方法使用 Session/CSRF；新增端点仅接受 JSON。共用严格输入解析同时避免非对象请求触发服务端异常。
- 仅新增已批准的 Context 查询 service；没有新 model、兼容层、fallback、双读双写或临时 TODO。

## 5. 验证记录

- `python manage.py check`：通过。
- `python manage.py makemigrations --check --dry-run files`：SQLite 测试设置下通过，无模型变化。最初使用不存在的隔离 MySQL 基库执行此检查时提示无法检查数据库历史；未将该警告解释为真实数据库历史验证成功。
- SQLite 针对性测试：37 项通过，覆盖本批 API、契约和 Context 写服务。
- 首轮隔离本地 MySQL 完整 `files` 回归：运行 309 项，结果 `OK (skipped=1)`；包含真实行锁竞争后的 Context 摘要冲突测试。1 项既有环境跳过，既有 `mysql.W003` 长唯一字符字段警告仍存在，未隐藏或修改。后续修复新增两项时序测试，复评时完整回归为 311 项，结果 `OK (skipped=1)`；证据见复评记录。
- 本次测试库命名为 `test_genedata_gateb_context_20261221`，由 Django 测试运行器创建/销毁；未连接开发业务库或生产数据库。
- `git diff --check`：本批路径通过；文档 UTF-8 文本与相对 Markdown 链接检查通过；机器契约 27/31 与逐端点测试一致。模型、migration、前端、CI 工作流 diff 为空，暂存区为空。
- 没有改生产设置，未运行生产部署检查；没有改前端，未运行前端测试与构建；远程 CI、G5/G6/G7 均未运行。

修复过程：首轮发现非对象 JSON 的错误对象格式不符合 DRF、旧契约断言未同步，均已修正。补充资产角色测试时，测试数据误用了 `internal` 字符串而非模型定义的 visibility 常量；已改为模型常量，同时保留“private 对象隐藏为 404”和“可读 internal 对象缺少编辑权为 403”两组断言，未放宽实际授权。

## 6. 未包含内容与下一步

- 首次独立评审未通过，两项并发缺陷已修复，复评通过；精确暂存、独立提交、推送及普通 CI 仍需另行执行。
- 本批不授权进入前端 Gate C；剩余文件/JBrowse/审核队列另批实施。
- 没有执行开发或生产 migration，没有真实数据导入、部署或生产验收；生产上线与回滚继续是独立 Gate。
- 已存在的 archive/410 路由不属于本批，未恢复任何旧表业务路径。
- 工作区既有阶段三 8 份治理文档、`开发环境启动流程.md`、实验记录、本地材料、临时目录、`derived_data`、`manual_files_quarantine` 和 `release_packages` 等均排除，未暂存或修改。
- 本批未部署，当前无需数据库回滚；后续如批准交付，仅回退本批代码提交，不操作历史数据库。
