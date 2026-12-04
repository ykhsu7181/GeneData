---
title: GeneData ADR-005 第三阶段 Gate E / G6 最小后端流程验证实施方案
status: draft
owner: 徐杨珂
last_reviewed: 2026-12-03
supersedes: null
---

# GeneData ADR-005 第三阶段 Gate E / G6 最小后端流程验证实施方案

## 1. 背景与当前状态

ADR-005 第三阶段 Gate D/G5 已在固定 commit `8dfda255028a29935f7b495dba6ae58ad25d4211` 上完成首次空库验证，GeneData CI run `47011177034` 及独立证据评审均通过。该结果证明最终 migration 链和 schema 可以在一次性 MySQL 8.0.45 中从零建立，但没有证明新仓最小业务流程可以被真实 Django 用户完整使用。

当前 HEAD 已有以下目标结构和唯一 service：

- `Project`、`ProjectMembership` 与 `project_service`；
- `ContextEntity`、`ContextRelation` 与 `context_service`；
- `DataAsset`、`AssetFileMembership`、`DataAssetRelation` 与 `data_asset_service`；
- `ExternalIdentifier` 与 `external_identifier_service`；
- `DataFile`、受控内容访问和 DataAsset 文件授权 service；
- 固定版本 Registry/Profile；
- `import_data_batch`、`data_asset_query_service`、JBrowse/索引相关新路径；
- `CoreAuditEvent` 及写入服务。

这些代码和单元测试证明各能力分别存在，但不能代替一次从空库开始、跨越多个 service 的业务闭环验收。Gate E/G6 的职责就是补齐这项证据。

## 2. 目标与非目标

### 2.1 目标

Gate E/G6 在新的、一次性、可销毁的 MySQL 8.0.45 环境中，使用合成 Django 用户、合成科研对象和小型合成文件，验证：

1. 新仓可以从零创建 Project、成员、Context、DataAsset、文件成员、关系和外部编号；
2. 写入只经过当前唯一 service，不直接复制业务规则；
3. 状态转换、权限、跨 Project 引用、文件访问和审计行为一致；
4. 批量导入可 dry-run、可应用、可幂等重放，并在冲突时整体回滚；
5. 内部查询、JBrowse/索引和文件交付只使用新结构；
6. 运行期不查询已退出的旧业务表，也不存在 Dataset/FileRelation fallback；
7. 形成可复核、可校验且不含凭据和真实数据的证据包。

### 2.2 非目标

本方案不授权：

- 在开发或生产数据库执行 `0033` 至 `0036` 或其他 migration；
- 生产部署、旧库升级、旧关系迁移或真实数据导入；
- 建立真实人员账号或使用旧 DataAccessToken；
- 新增正式业务 API、前端页面、Token/机器访问方案；
- 修改 model、既有 migration、Registry/Profile、生产 settings 或授权规则；
- 以 G6 结果替代后续生产部署和真实数据验收。

“真实测试用户”是指由 Django 用户模型创建、实际参与权限判定的合成账号，不是 mock 用户，也不是生产人员账号。

## 3. 实施前审计结论

### 3.1 应复用的入口

| 能力 | 唯一入口或事实来源 | G6 使用方式 |
| --- | --- | --- |
| Project 与成员 | `project_service` | 创建 Project、角色成员、最后 owner 保护 |
| Context | `context_service` | 创建、关联、激活和归档 |
| 外部编号 | `external_identifier_service` | 分别挂到 Project、Context 和 DataAsset |
| DataAsset | `data_asset_service` | 创建、更新、关系和生命周期 |
| DataFile 登记 | `file_write_service` + `DataFile` 物理事实 | 从临时受控目录登记合成文件，初始保持 `blocked` |
| DataFile 完整性转换 | `datafile_integrity_service.verify_and_mark_datafile_available` | 真实复算大小和 SHA-256 后，作为唯一入口转换为 `available` |
| 文件成员与访问 | `AssetFileMembership` + `data_asset_access_service` | 按明确资产重新授权 |
| 导入 | `import_data_batch` | dry-run、首次应用、重复应用和冲突回滚 |
| 内部查询 | `data_asset_query_service` | 权限优先过滤和安全投影 |
| Registry | `data_asset_registry/*` + registry service | 只加载当前固定版本，不在 G6 动态修改 |
| 审计 | `CoreAuditEvent` + audit service | 验证事件、目标、转换和摘要 |

### 3.2 当前边界

- 当前正式 DataAsset API 和完整前端尚未建设，G6 只验证后端 service 和已保留能力；
- 当前 Registry 是版本控制的静态文件，不把 Registry Steward 运行时管理写成已实现能力；
- 机器访问 Token 已退出，G6 只使用 Django 用户；
- DataFile 是物理文件事实来源，但业务可见性必须从指定 DataAsset membership 重新授权；
- G6 不创建新的管理命令来复制业务写入逻辑，端到端场景由测试编排现有 service。

## 4. 合成业务场景

### 4.1 用户与 Project

创建合成用户：

- 参考数据 Project owner；
- 研究 Project owner、第二 owner、manager、contributor、viewer；
- outsider；
- inactive user。

必须验证：

- `create_project` 自动建立唯一初始 owner 和审计事件；
- owner 可以添加 manager、contributor、viewer；
- manager 不能授予 owner；
- 最后一个 owner 不能被降级或删除；
- 增加第二 owner 后，符合规则的 owner 变更可以完成；
- 成员变化立即影响授权；inactive user 始终不能获得访问。

### 4.2 Context 与外部编号

在研究 Project 中按以下固定顺序创建：

```text
创建 draft Context
-> 登记并验证 ExternalIdentifier
-> 建立 draft ContextRelation
-> 完成 Profile/关系校验
-> 激活 Context
```

对象包括：

- `material/basic_material`，保存材料类型和物种信息；
- `sample/basic_sample`，通过 `collected_from` 指向 material；
- `experiment/basic_experiment`，表达实验上下文。

Project 没有 `draft` 生命周期，其 BioProject/SRA Study 编号在 Project 创建后由 owner/manager 登记；Context 与 DataAsset 的编号必须在目标仍处于 `draft` 时登记：

- BioProject 或 SRA Study 到 Project；
- BioSample/SRA Sample 到 Sample Context；
- SRA Experiment 到 Experiment Context；
- SRA Run 到原始测序 DataAsset；
- Assembly accession 到参考基因组 DataAsset。

必须验证 namespace 归属、规范化、全局唯一性和错误目标拒绝。另设负向断言，证明 `active` Context 和非 `draft` DataAsset 不能新增、修改或删除外部编号。不得为了测试绕过 `external_identifier_service`，也不得在激活 Context 或提交资产后补登记编号。

### 4.3 DataAsset、文件和关系

使用小型合成文件建立：

1. 参考 Project 中的 `sequence/reference_genome` DataAsset，包含 `genome_fasta`；
2. 研究 Project 中的 `sequence/raw_read_collection` DataAsset，包含至少一个 `read_fastq`，并通过 `source_sample` 和 `produced_by_experiment` 关联 Context；
3. 研究 Project 中的 `table/research_table` DataAsset，包含 `primary_table`，并以 `uses_reference` 引用参考 Project 的公开、已发布参考基因组。

每个合成文件必须位于 G6 专用临时允许根目录。文件处理固定为：

```text
创建小型合成文件
-> 预先计算并登记期望大小和 SHA-256
-> file_write_service 登记 DataFile（保持 blocked）
-> datafile_integrity_service.verify_and_mark_datafile_available 真实复算
-> 只有复算一致才转换为 available
```

不得直接赋值 `availability_status=available`。错误大小或错误 SHA-256 应在完整性复算阶段进入 `quarantined` 或保持 `blocked`；draft DataAsset 可以暂时包含尚不完整的候选文件，但提交、发布和内容访问必须 fail closed。测试证据不得保存未经归一化的临时绝对路径。

必须验证：

- 未声明 file role、缺少必需核心文件、错误 Context Profile 和重复成员在相应 service 校验点被拒绝；坏 checksum 在完整性复算时失败，并在资产提交和内容访问时继续被拒绝；
- `AssetFileMembership` 正确表达文件角色和主文件，不借用 `FileRelation`；
- 同 Project reference 在提交/发布时满足目标状态要求；
- 跨 Project `uses_reference` 只允许目标为 `released + public`；
- 私有或未发布的跨 Project 目标被拒绝；
- 关系两端在查询时逐节点重新授权。

### 4.4 生命周期与审计

至少覆盖：

```text
draft -> submitted -> approved -> released -> archived
```

另用独立资产覆盖 `submitted -> draft` 退回和 `approved -> draft` 撤销批准，不改变主验证资产的公开读取结论。

必须验证：

- contributor 可提交自己创建的合规资产；
- manager/owner 按策略审批、退回或撤销批准；
- 发布和归档由允许角色完成，要求 reason 的操作缺少 reason 时失败；
- 非 draft 资产不能编辑；
- 每次成功创建、修改和转换产生且只产生预期审计事件；
- 审计写入失败时业务事务回滚；审计事件不可修改或删除。

### 4.5 可见性与文件访问矩阵

| 资产状态/可见性 | owner/manager | creator | viewer | outsider | anonymous |
| --- | --- | --- | --- | --- | --- |
| draft/private | 允许 | 允许 | 拒绝 | 拒绝 | 拒绝 |
| draft/lab_internal | 允许 | 允许 | 允许 | 拒绝 | 拒绝 |
| released/public | 允许 | 允许 | 允许 | 允许 | 允许 |
| archived/public | 允许 | 允许 | 拒绝 | 拒绝 | 拒绝 |

文件访问还必须同时满足：

- 指定资产可见；
- DataFile 确实属于该资产；
- file role 在该资产固定 Profile 中有效；
- DataFile 为 current、available 且 checksum/content version 已验证；
- 物理路径位于允许根目录；
- 查询和响应不返回 `file_path`，也不泄露同一文件的其他私有资产关系。

### 4.6 导入、查询与保留能力

必须在同一次 G6 中验证：

- `import_data_batch --dry-run` 完整校验后数据库不留业务记录；
- `--apply` 首次创建成功；
- 相同批次第二次应用只复用相同对象，不产生重复 Project、DataFile、DataAsset 或 membership；
- checksum、内容或外部编号冲突使整批回滚；
- 内部查询先授权后过滤和分页，匿名只看到 `released/public`；
- Context 对匿名调用只投影 Profile 明确允许的公开字段；
- JBrowse 配置/定位、FASTA/Annotation 索引和受控文件交付的既有专项测试继续通过；G6 只验收仓库内 service/command wiring、授权和无旧表依赖，不宣称真实运行 `samtools`、`bgzip`、`tabix` 或浏览器端到端成功；
- 仅在全部 migration 完成后，对 service 主流程、批量导入、内部查询、JBrowse/索引和文件交付分别捕获运行期 SQL；根据解析后的精确数据库表标识生成 `runtime_tables.tsv`，不得使用 `annotation` 等模糊子串匹配。

E0 必须从 G5 最终退出表清单冻结禁止访问的精确数据库表名全集，至少包括 Dataset、FileRelation、旧 Accession/Sample/Assembly/Annotation、旧固定专业关系表和 `data_access_token` 的真实表名。migration 建库期间为执行历史 migration 而访问历史表不属于运行期违规；最终 schema 建立完成后的任何 G6 业务调用均不得访问这些表。

若要求真实生成 FAI、tabix 或浏览器配置，必须另列外部工具版本、合成 FASTA/GFF、执行命令和证据并单独审批。若 JBrowse 或索引验证需要安装外部程序、新增第二套写入入口或旧表 fallback，立即停止并拆为独立任务，不在 G6 中临时扩张。

## 5. 建议实施结构

### E0：固定验收契约

先新增独立 G6 测试设计和调用面清单。E0 不改业务代码，必须在实施 E1 前冻结以下契约：

1. 测试使用的唯一 service、Registry 版本、固定合成对象 code、用户名、外部编号和确定性时间字段；
2. G6 基础数据库名以及 Django 自动创建的 `test_` 数据库名白名单，均不得与 G5、开发或生产数据库重名；
3. 从 G5 退出表清单得到的精确禁止表全集，以及只从 migration 完成后开始捕获的运行期 SQL 边界；
4. `GENEDATA_G6_EVIDENCE_DIR` 证据协议、必需文件和必需字段；
5. 生产主机名、生产/开发受保护根目录、凭据和非合成标识的禁止清单，以及临时路径归一化允许规则；
6. G6 专项测试与完整 `files` 测试的执行顺序：证据 recorder 只在第一次专项运行启用，完整测试重跑同一测试时不得覆盖证据；
7. Registry snapshot 只记录文件 SHA-256、current version key 和条目 digest，不复制完整 Registry 内容。

证据由测试专用 recorder 生成。只有显式设置 `GENEDATA_G6_EVIDENCE_DIR` 时，recorder 才能在所有业务断言完成、测试数据库仍可读且 teardown 尚未开始时写出结构化临时文件；普通 CI 和本地测试未设置该变量时只执行断言，不产生任何证据文件。recorder 只读取并记录测试结果，不承担 Project、Context、DataAsset、DataFile、关系或审计事件的业务写入。所有证据采用“同目录临时文件写完并校验后原子替换”的方式，job 在数据库销毁前校验必需文件、列名和字段完整性。

E0 的精确调用面、固定合成值、数据库白名单、14张旧表、证据列结构和扫描用例以 [E0 验收契约](GeneData_ADR005_阶段三GateE_E0验收契约.md) 为实施事实来源；E1 不得自行替换。

### E1：端到端测试与 CI 工作流

批准后只允许：

1. 新增一个阶段三 G6 端到端回归测试模块；
2. 按需要增加测试专用 helper，但不得形成生产写入 service；
3. 在现有 `ci.yml` 增加默认关闭的 `run_g6` 手动输入和独立 G6 job；
4. 增加 G6 实施评审和证据说明。

G6 job 必须：

- 要求非空 `expected_commit` 并与实际 HEAD 完全一致；
- 固定使用 `mysql:8.0.45`、Python 3.11 和 CI 临时凭据；
- 使用新的白名单临时数据库名，不复用 G5、普通 CI、开发或生产数据库；
- 运行 migration 漂移检查、目标端到端测试、相关专项测试和完整 `files` 测试；
- `run_g5` 与 `run_g6` 默认均为 `false` 且必须互斥；两者同时为 `true` 时，公共预检 job 必须失败，G5 和 G6 验证 job 均不得启动；
- `expected_commit` 改为所有手动验证共用的固定 SHA 输入，不再只描述 G5；
- concurrency mode 必须确定性选择 `standard`、`g5` 或 `g6`，不得依赖多层布尔短路；三种模式使用不同 group；
- 首次 G6 只允许 `run_g6=true`、`run_g5=false`，并继续要求 `expected_commit` 与实际 HEAD 完全一致；
- 默认不运行，push、pull request 和普通手动 CI 不得自动启用；
- 失败后不自动改数据或重跑。

### E2：首次运行、独立评审与阶段三收口

首次 G6 必须在 E1 独立交付、提交、推送、普通 CI 成功后再次取得人工批准。运行必须固定 commit。完成后独立下载并复核证据，再决定第三阶段是否收口。

E0、E1、首次运行和结果评审不能合并成一次“批准全部”。

## 6. 证据包

首次 G6 至少保存：

- `environment.txt`：commit、expected commit 和运行时版本；
- `registry_snapshot.txt`：实际使用的 Registry 文件 SHA-256、current version key 和条目 digest；
- `g6_tests.txt`：端到端测试输出；
- `files_tests.txt`：完整 `files` 测试输出；
- `object_counts.tsv`：只包含合成对象分类计数；
- `lifecycle_events.tsv`：合成资产的状态和审计事件类型，不含人员真实信息；
- `permission_matrix.tsv`：各合成角色的允许/拒绝结果；
- `import_idempotency.tsv`：dry-run、首次应用、重复应用和冲突回滚结果；
- `runtime_tables.tsv`：运行期访问表名的去重清单，不保存完整 SQL 参数；
- `legacy_table_assertions.txt`；
- `run_summary.md`；
- `SHA256SUMS`。

结构化 TSV 由 recorder 在测试数据库仍可读时生成；测试完成后的 job 只汇总既有文件、归一化路径、校验字段并生成 `SHA256SUMS`，不得尝试从已销毁的测试数据库重新导出。

原始 job 日志允许出现 GitHub runner 和一次性 temp 路径，但进入 artifact 的路径必须转换为 `<G6_TEMP_ROOT>` 或仅保存相对路径。artifact 上传前必须扫描并拒绝生产主机名、生产/开发受保护根目录、密码、token、私钥、数据库 URL 和非合成标识；不得简单禁止所有绝对路径。E0 必须为敏感扫描和允许列表设计正向、负向测试：合成临时路径经归一化后允许，任一受保护路径或伪造凭据命中时必须阻止上传。

证据包不提交数据库副本、物理文件或完整 SQL。无论 G6 成功或失败，job 都先生成脱敏 `run_summary.md`；只有敏感扫描、路径归一化检查、必需字段检查和 `SHA256SUMS` 校验全部通过才允许上传 artifact。仓库只保存脱敏评审摘要、校验值和运行链接。

## 7. 验收标准

Gate E/G6 只有同时满足以下条件才通过：

1. 固定 commit 和一次性 MySQL 身份校验通过；
2. 用户、Project、成员和最后 owner 规则通过；
3. Context、关系和外部编号规则通过；
4. DataAsset 文件成员、关系、生命周期和事务审计通过；
5. 可见性、文件内容访问和逐节点授权矩阵通过；
6. 跨 Project `uses_reference` 正向和拒绝路径通过；
7. 导入 dry-run、幂等应用及冲突回滚通过；
8. 内部查询、JBrowse/索引 service/command wiring 和受控文件交付专项回归通过，且结论没有扩大为外部工具端到端验收；
9. migration 完成后的运行期 SQL 捕获覆盖约定调用面，精确旧表访问断言通过，不存在 fallback；
10. 完整 `files` 测试、Django check 和 migration 漂移检查通过；
11. 证据完整、校验通过且不含敏感信息；
12. 独立交付评审和运行结果评审均通过。

通过后只能记录“ADR-005 第三阶段开发与 CI 验收完成，生产尚未部署”。开发/生产 migration、真实数据导入、正式 API 和前端仍须后续独立批准。

## 8. 停止条件

出现以下任一情况立即停止：

- 现有唯一 service 无法完成最小流程，必须直接写 model 绕过规则；
- 运行期仍访问已退出旧表或需要旧结构 fallback；
- 当前 Registry 无法表达场景且需要临时修改 Profile/关系/Namespace；
- 文件访问需要暴露绝对路径或绕过 DataAsset membership；
- 跨 Project 规则无法逐节点授权；
- 需要新增正式 API、前端、Token 或生产配置才能继续；
- 需要连接开发、旧生产或新生产数据库；
- 证据包含敏感信息或无法证明只使用合成数据。

## 9. 当前审批状态

**状态：draft，7项评审意见已关闭；E0 已完成并通过独立评审。E1 已于 2026-12-03 单独批准，并于 2026-12-04 完成本地实现和独立交付评审，等待精确提交、推送和普通 CI；首次 G6 运行尚未批准。**

当前允许的下一步是仅精确暂存 E1 相关文件并独立提交、推送，再运行普通 CI。首次 G6 仍需在 E1 提交、推送和普通 CI 成功后另行申请；不得执行任何开发/生产 migration 或进行生产部署。
