---
title: GeneData ADR-005 第三阶段：旧结构退出与空库验收实施方案
status: active
owner: 徐杨珂
last_reviewed: 2026-12-04
supersedes: null
---

# GeneData ADR-005 第三阶段：旧结构退出与空库验收实施方案

## 1. 文档状态

本文将已批准的 [ADR-005](../adr/ADR-005-dataasset-context-identifiers-and-project-authorization.md) 第三阶段拆分为可审计、可测试和可独立回滚的 Gate。本文已经完成文档评审并吸收评审修订，用户于 2026-11-30 正式批准为 `active`。该批准允许按本文顺序进行本地分 Gate 实施；只允许 Gate A 清除旧活动入口，不自动授权任何字段、模型或表的删除。每个 Gate C 删除批次仍须依据 Gate B 删除卡片单独批准。

基线为 commit `9a2f24d94a986551054337fe09fcc529bd6f4998`：

- ADR-005 第一、第二阶段已完成开发与 CI 收口；
- GeneData CI #51 已在阶段二 Gate D commit `33dfb97` 成功；
- 当前生产尚未部署新仓结构；
- 在该基线中，正式 API、旧页面、旧命令和旧模型仍存在；
- 当前工作区中的用户文档、实验材料、生产清单、构建和临时目录不属于本阶段范围。

批准时基线的只读调用面证据见 [阶段三 P0 调用面处置矩阵](../audits/GeneData_ADR005_阶段三P0调用面处置矩阵_20261130.md)；Gate A 实施后的当前事实以收口评审为准。

## 2. 阶段目标

第三阶段只解决四件事：

1. 清除依赖 `Dataset`、`FileRelation`、旧专业实体和旧 Token 的活动入口；
2. 逐项证明旧结构已有替代、没有活动调用者，并通过新的正向 migration 退出；
3. 在新的空 MySQL 8.0 实例从 `0001` 执行完整 migration 链并核对最终 schema；
4. 从零验证用户、Project、成员、Profile、Context、DataAsset、文件成员、授权和生命周期最小后端流程。

完成第三阶段不表示新仓已经向普通用户开放。正式 DataAsset API、前端页面和机器访问 Token 仍属于第四阶段或独立 ADR。

## 3. 不做什么

第三阶段不实施：

- 生产部署、生产 migration 或生产真实数据导入；
- 旧生产业务数据、关系或 `manual_files` 的迁移与回填；
- 新的正式 DataAsset REST API 或普通用户前端；
- 新 Token、服务账号、scope 或机器凭证方案；
- AnalysisRun/ProcessingRun 血缘；
- migration squash、改写或删除历史 migration；
- 用兼容层、双读、双写或 fallback 延长旧结构生命周期；
- 删除 `AnnotationFeatureIndex`、`AnnotationFeature` 或 GenomeFile 独立归档边界。

## 4. 不变量

所有 Gate 必须同时满足：

1. `DataFile` 继续是唯一物理文件事实来源，不能新增平行文件模型；
2. 新仓运行路径只使用 `DataAsset`、`AssetFileMembership`、通用 Context/Relation、ExternalIdentifier 和唯一授权 service；
3. 已切换的 JBrowse、索引、导入、内部查询和仓库 dashboard 不得退回旧实体；
4. 每个删除候选必须具备“调用者为零、替代结构明确、测试覆盖、正向 migration、回滚边界”五项证据；
5. 历史 migration 和历史审计报告永久保留；
6. 任何旧表、字段或模型的删除都必须单独批准，不能因本文获批而自动获得删除授权；
7. 阶段三撤下旧入口后、阶段四新入口完成前，形成的是受控开发间隔，阶段三产物不得单独部署到生产；
8. 失败时只允许回退本 Gate 的代码和新 migration，不允许恢复双写或让新仓 fallback 到旧表。

## 5. Gate 划分

### P0：当前 HEAD 调用面冻结

P0 只读扫描当前 HEAD，并将命中项分为：

| 处置 | 含义 |
| --- | --- |
| `remove-phase3` | 只服务旧入口或旧事实来源，本阶段删除活动代码 |
| `refactor-then-remove` | 文件中混有应保留能力，先拆除旧分支，再删除旧依赖 |
| `keep-new-core` | 阶段二已切换的新仓能力，必须保留并增加无旧表回归 |
| `archive-only` | 历史 migration、报告或恢复证据，只保留追溯 |
| `defer-phase4` | 新正式 API、前端或 Token 方案留到第四阶段/独立 ADR |
| `separate-boundary` | 由 GenomeFile 等独立退役决策管理，不随本阶段处理 |

P0 已形成矩阵，但不授权修改或删除。

### Gate A：旧运行入口清除

Gate A 先清入口，再动 schema。

#### A1 后端入口

- 从 `files/urls.py` 和 `api_v1/urls.py` 注销旧 Dataset、Accession、Sample、Assembly、Annotation、旧查询、旧文件详情/下载和旧 Token API；
- 保留已切换的新仓 dashboard、DataAsset JBrowse browser-asset 受控交付及阶段二内部 service；
- 旧 Assembly/Annotation JBrowse status/config/location 路由退出，但不能误删同模块中的 DataAsset browser-asset 路径；
- 旧接口直接移除，不在原 URL 下静默改成新语义，也不新增无期限 410 兼容层；
- GenomeFile archive 路由保持独立，不在本阶段扩大处理。

#### A2 前端入口

- 删除指向旧 Accession、Assembly、Annotation、Dataset/Data Overview、raw/transcriptome 查询和旧 JBrowse 的路由、导航、搜索入口和 API 调用；
- 同步删除只服务这些入口的组件、service、测试和文案；
- 保留不依赖旧科研实体的应用壳、登录、经复核可保留的工具入口和新仓 dashboard；
- 不创建临时 DataAsset 页面冒充阶段四正式入口。

#### A3 旧命令与 service

- 删除旧 Dataset 迁移/回填、旧层级导入、旧专业 manifest、发布和关系修复命令；
- 历史审计命令的代码可退出，但其报告和历史证据保留；
- `validate_manual_files` 等混合能力只能在移除 Accession/旧关系数据库语义后保留纯文件审计部分；
- 保留 `import_data_batch`、DataAsset JBrowse/索引构建、内部查询和唯一授权；A2 复核已证明旧 dashboard 直接读取专业实体，因此不再保留；
- 不能保留 `*_v2`、旧授权 fallback 或“以后再删”的无期限兼容 service。

Gate A 完成标准：应用活动 URL、命令帮助列表、前端路由和被保留 service 不再提供旧业务入口；尚未删除数据库结构。

#### Gate A1 当前状态（2026-11-30）

Gate A1 后端旧路由清理已完成本地开发与独立评审：旧 `/gd/api/v1/**`、Accession、Assembly、旧查询、旧 DataFile 详情/下载、旧自定义后台和旧 JBrowse status/config/location 路由已经注销；DataAsset JBrowse browser-asset、CodonW 任务接口和 GenomeFile 独立 410 归档边界继续保留。A2 复核发现原 warehouse dashboard 仍直接读取旧专业实体，因此其路由也已补充注销，service 留待 A3 删除。旧 HTTP 契约测试已经由“路由必须不存在”的回归测试替代，旧 model、service、command 和数据库结构尚未删除。

#### Gate A2 当前状态（2026-11-30）

Gate A2 前端旧入口清理已完成本地开发与评审：Vue 路由、导航、页面、组件、API client 和旧契约测试已经移除；中性首页应用壳和不直接依赖旧科研实体的 CodonW 工具继续保留。首页不再查询旧 dashboard，也没有创建临时 DataAsset 页面。仅服务已删除页面的 `d3`、`echarts` 和 `xlsx` 依赖已经退出。

#### Gate A3 当前状态（2026-11-30）

Gate A3 已完成本地开发与评审：未注册的旧 view、serializer、API v1、旧 Dataset/专业实体/Token service 和 39 个旧 management command 已退出；`validate_manual_files` 已收缩为不查询数据库的纯文件只读审计，`file_write_service` 已移除 FileRelation 写入。`files` 应用命令帮助面仅保留 7 个新仓或通用文件命令。

Gate A 的活动 URL、前端路由、命令帮助面和保留 service 已满足本方案的完成标准，详见 Gate A3 及 Gate A 收口评审。Gate A1-A3 已在 commit `905c6d3` 独立提交并推送，GeneData CI #52 的 Django 与前端 job 均成功，因此 Gate A 交付已经收口。该结论不表示生产已部署；Gate B 和 Gate C 后续已按独立审批边界完成，当前状态见下文。

### Gate B：G5 删除附录与逐项审批

Gate B 为每个候选建立删除卡片，至少记录：

- model/字段/表名及所有外键依赖；
- 当前 HEAD 运行调用者和测试调用者；
- 替代事实来源和唯一 service；
- API、前端、JBrowse、索引、导入和权限影响；
- 预期新 migration 操作和依赖顺序；
- 前滚、回退以及已应用 migration 后的恢复边界；
- 定向测试和全量测试；
- 是否获准进入具体删除批次。

候选至少包括：

1. `DataFile.dataset`、`DatasetAccession`、`FileRelation`、`Dataset`；
2. `DataAssetAccession`、`DataAssetSample`、`DataAssetAssembly`、`DataAssetAnnotation`；
3. `AccessionExternalMapping`、`Accession`、`Sample`、`Assembly`、`Annotation`；
4. `AnnotationFeatureIndex.annotation` 旧外键，但保留 `annotation_asset`、`AnnotationFeatureIndex` 和 `AnnotationFeature`；
5. `DataFile.access_level`、`publication_status`、`published_at`、`published_by`；
6. `Project.owner` 字符串；
7. 旧 `DataAccessToken`、认证类、throttle、签发/列出/撤销命令和旧 scope。新 Token 设计不在本阶段补建。

Gate B 只能批准删除批次，不能把所有候选合并成一个破坏性 migration。

#### Gate B 当前状态（2026-11-30）

G5 删除附录和独立评审已经基于 commit `1a1798b` 编写完成，四个候选批次的外键依赖、替代事实来源、测试处置和恢复边界已经明确。C1-C4 后续均已完成开发、独立交付评审、提交、推送和远程 CI；各批次的详细 commit 与 CI 证据见下方 Gate C 状态及独立交付记录。开发及生产数据库均未应用 `0033` 至 `0036`，生产尚未部署。

### Gate C：正向 schema 退出

Gate C 按依赖顺序分批实施，每批独立评审、migration、测试、提交和回滚说明。建议顺序如下，但最终以 Gate B 删除附录为准：

1. **C1 过渡引用退出**：移除旧路由/service 后不再需要的 `AnnotationFeatureIndex.annotation`、`DataFile.dataset` 和重复授权/发布字段，以及 `Project.owner`；
2. **C2 关系与旧身份退出**：先删除 `DatasetAccession`、`FileRelation` 和四张固定 DataAsset 专业关系表，再删除 `Dataset`；
3. **C3 旧专业实体退出**：按外键顺序处理 `AccessionExternalMapping`、`Sample`、`Annotation`、`Assembly`、`Accession`；
4. **C4 旧 Token 退出**：在所有旧 API、认证、throttle、命令和测试调用为零后，独立删除 `DataAccessToken`。

每批 migration 必须是新的正向 migration；禁止修改 `0001` 至当前历史 migration。migration 不读取生产数据、网络或未版本化文件，也不执行旧数据回填。

#### Gate C1 当前状态（2026-11-30）

C1 已获正式批准并完成开发交付：新增正向 migration `0033_phase3_c1_remove_transitional_fields`，移除 `AnnotationFeatureIndex.annotation`、`DataFile.dataset`、DataFile 旧授权/发布字段和 `Project.owner`，同时把 `annotation_asset` 收紧为必填目标。migration 在删除前拒绝任何缺少 `annotation_asset` 的旧索引记录，不执行隐式回填。Django check、migration 漂移检查、42 项定向测试和 240 项 `files` 全量测试已通过；commit `2e7cdda` 已独立提交并推送，GeneData CI #53 成功。开发和生产数据库均未应用该 migration，生产尚未部署。

#### Gate C2 当前状态（2026-11-30）

C2 已获正式批准并完成开发与 CI 收口：新增正向 migration `0034_phase3_c2_remove_legacy_relations_and_dataset`，在删除前检查七张候选表均为空，然后按依赖顺序退出 `DatasetAccession`、`FileRelation`、四张固定 DataAsset 专业关系表和 `Dataset`。独立交付评审修复了 migration 数据库别名和无关格式变化后通过；修复后 Django check、migration 漂移检查、29 项定向测试以及 236 项 `files` 全量测试通过，1 项既有测试跳过。commit `4af4bec5fb165c024199d57246e310f5860ccf2c` 已独立提交并推送，GeneData CI run `46375027052` 的 Django 与前端 job 均成功。开发和生产数据库均未执行该 migration，生产尚未部署。

#### Gate C3 当前状态（2026-12-02）

C3 已获正式批准并完成开发、独立交付评审、提交、推送和远程 CI。当前 model 已移除 `AccessionExternalMapping`、`Sample`、`Annotation`、`Assembly` 和 `Accession`，新增正向 migration `0035_phase3_c3_remove_legacy_domain_entities`，在任何 `DeleteModel` 前检查五张候选表均为空，并按外键依赖顺序删除。`Species` 及 DataAsset、ContextEntity、ExternalIdentifier 等替代结构继续保留。commit `a56d04a611d6491f400f1c9ef0f093be27b0ae43` 已独立提交并推送，GeneData CI run `46844477491` 的 Django 与前端 job 均成功。本地与远程分支分歧为 `0 0`。开发和生产数据库均未执行 `0035`，生产尚未部署，也未迁移或删除任何真实数据。

#### Gate C4 当前状态（2026-12-02）

C4 已获正式批准并完成限定实施、独立交付评审、提交、推送和远程 CI。当前 model 已移除 `DataAccessToken`，新增正向 migration `0036_phase3_c4_remove_legacy_data_access_token`，在 `DeleteModel` 前使用实际数据库别名检查 `data_access_token` 表为空；旧 Token 行为测试已退出，非用户 principal 拒绝、schema 退出和 migration 守卫回归已经补充。Django check 与 migration 漂移检查通过，25 项定向测试及 245 项 `files` 完整回归通过，1 项既有测试跳过；生产设置检查为 0 个错误并保留既有两项安全警告。commit `5a2e482fad0a2ecb75d6a351399a4d3c6d2c18a1` 已独立提交并推送，GeneData CI run `47005053343` 的 Django 与前端 job 均成功。开发和生产数据库均未执行 `0036` 或其他待执行 migration，生产尚未部署。

Gate C 完成标准：当前 model 与目标 schema 一致，活动代码扫描只允许历史 migration、文档和明确归档证据出现旧名称。

### Gate D：G5 空库验证

Gate D/G5 已完成工作流实现、独立交付、普通 CI、首次固定版本运行和证据独立复核。首次 G5 run `47011177034` 基于 commit `8dfda255028a29935f7b495dba6ae58ad25d4211`，在一次性 MySQL 8.0.45 中从零执行完整 migration 链至 `0036`；最终 schema、旧表/旧字段退出、保留结构和 `0036` 非空守卫均通过。该结果只证明隔离空库的开发与 CI 验收，开发和生产数据库均未执行阶段三 migration，生产尚未部署。

在独立的空 MySQL 8.0 实例执行：

1. 从零运行完整 migration 链；
2. 运行 `check`、`makemigrations --check --dry-run files` 和完整后端测试；
3. 导出最终表、字段、约束和索引清单；
4. 断言目标 schema 不含 Gate B 已批准退出的旧表和字段；
5. 断言 `DataFile`、DataAsset 核心、Context/Relation、ExternalIdentifier、Registry、审计和 AnnotationFeature 新路径仍完整；
6. 验证 migration 正向执行失败时不会留下无法识别的半成品状态。

该实例不能是生产 MySQL，也不能复用旧生产业务库。

### Gate E：G6 最小后端流程

使用真实测试用户而不是旧 Token，从零验证：

1. 创建用户、Project 和唯一 owner；
2. 增加 manager/contributor/viewer 并验证最后 owner 保护；
3. 加载固定 Registry/Profile；
4. 创建 Context、DataAsset、ExternalIdentifier、关系和文件成员；
5. 验证 draft、submitted、approved、released、archived 状态转换；
6. 验证 private、lab_internal、released/public 与匿名读取矩阵；
7. 验证 `uses_reference` 同项目和受控跨项目规则；
8. 验证导入、内部查询、JBrowse/索引和受控文件交付不访问旧表；
9. 记录 SQL 表访问或等价证据，证明不存在旧关系 fallback。

#### Gate E 当前状态（2026-12-04）

Gate E/G6 已完成 E0 验收契约、E1 测试与 CI 工作流、独立交付、普通 CI、首次固定版本运行和证据独立复核。首次 G6 run `47244609340` 基于 commit `7bc6886c9b4866a851c5b6739e2fa3bf03bc68fa`，在一次性 MySQL 8.0.45 中以合成用户、Project、Context、DataAsset、DataFile 和外部标识完成最小后端闭环；专项测试 6 项和完整 `files` 测试 256 项通过，权限、生命周期、跨 Project 引用、导入幂等、事务回滚、文件校验、旧表零访问和证据脱敏均通过。该结果不包含正式 API/前端、真实数据导入、真实外部工具、生产容量或生产部署验收。

## 6. 验证基线

每个代码 Gate 至少运行对应专项测试。阶段收口运行：

```bash
cd django2
python manage.py check
python manage.py makemigrations --check --dry-run files
python manage.py test files --noinput
```

前端入口有变化时运行：

```bash
cd vue_project
npm test
npm run build
```

另需执行：

- 生产 settings 的 `check --deploy --fail-level ERROR`，只验证设置，不连接或修改生产数据；
- 旧名称运行调用扫描；
- `git diff --check`；
- 远程 CI。

测试删除必须由新仓等价或更严格的回归覆盖替代，不能靠弱化断言、skip 或删除 CI 检查通过。

## 7. 提交与回滚边界

- P0/方案文档独立提交；
- Gate A 的后端入口、前端入口和旧命令/service 可再拆分小提交，不能与删除 migration 混交；
- Gate B 删除附录独立批准；
- C1 至 C4 每批 migration 独立提交，显式暂存文件；
- G5/G6 证据和阶段收口状态独立提交；
- 每次提交排除用户文档、实验材料、真实数据、生产清单、构建物和临时目录。

代码回滚只能回退尚未部署的对应 Gate。任何已应用的破坏性 migration 若需恢复，必须使用已验证的数据库备份或新的前向恢复 migration；不得依赖旧业务数据自动重建。

## 8. 阶段完成标准

只有全部满足时，第三阶段才可收口：

1. 旧 API、旧前端和旧管理命令不再是活动入口；
2. 每个删除候选都有获批的 G5 删除卡片；
3. 最终 model、migration 状态和空库 schema 一致；
4. 目标 schema 不含获准退出的 Dataset/FileRelation、固定专业关系和旧专业实体；
5. `AnnotationFeatureIndex` 已只指向 Annotation DataAsset，Feature 数据结构保留；
6. G5 空 MySQL 完整 migration 链通过；
7. G6 最小后端流程通过；
8. 后端、前端和 CI 通过；
9. 文档明确记录“开发与 CI 收口完成，生产尚未部署”；
10. 第四阶段 API/前端和 Token ADR 仍明确标记为未完成。

## 9. 停止条件

出现以下情况立即停止实施并请求决策：

- 某个旧结构仍有无法替代的活动调用者；
- 删除会损失尚未进入 DataAsset/Context/ExternalIdentifier 的专业事实；
- 必须增加双读、双写或旧表 fallback 才能继续；
- 新 JBrowse/索引/导入/查询被证明仍依赖旧表；
- 需要连接生产数据库或处理生产真实数据；
- 一个删除批次无法提供独立回滚边界；
- 前端移除旧入口后被要求立即生产部署，但阶段四入口尚未完成。

## 10. 评审结论

2026-12-04 第三阶段总体收口评审完成。Gate A、Gate C1-C4、Gate D/G5 和 Gate E/G6 的开发与 CI 证据满足本方案第 8 节全部完成标准，结论为：**第三阶段开发与 CI 收口完成；开发和生产数据库尚未执行阶段三 migration，生产尚未部署。**

该收口不表示 ADR-005 全部完成，也不授权开发或生产 migration、生产部署、旧数据迁移或真实数据导入。阶段四正式 API、前端和新 Token 方案仍须另行实施与验收。
