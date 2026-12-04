---
title: GeneData ADR-005 第三阶段 Gate E / G6 E0 验收契约
status: active
owner: 徐杨珂
last_reviewed: 2026-12-03
supersedes: null
---

# GeneData ADR-005 第三阶段 Gate E / G6 E0 验收契约

## 1. 批准范围与当前事实

用户于 2026-12-03 单独批准 E0“验收契约固定”。本文件只冻结后续 E1 必须实现的测试调用面、合成数据、数据库白名单、证据协议、旧表零访问和脱敏规则。

E0 不修改业务代码、测试、`.github/workflows/ci.yml`、model、migration、Registry/Profile、API、前端或生产配置，也不运行 G6。当前审计基线为 HEAD `779f7826109dcd63c000945491ed23b183152341`；后续 E1 和首次 G6 必须分别使用其提交后的新固定 commit，不能把本基线当作运行 commit。

本文件不授权：

- E1 测试或 CI 工作流实现；
- 首次 G6；
- 开发或生产 migration；
- 真实数据导入、生产部署或真实文件操作。

## 2. 唯一调用面

G6 测试只能编排下列现有入口，不得直接写 model 绕过规则，也不得新增第二套生产写入 service。

| 能力 | 唯一入口 | G6 用途 |
| --- | --- | --- |
| Project | `project_service.create_project` | 创建两个合成 Project |
| 成员 | `add_project_member`、`change_project_member_role`、`remove_project_member` | 角色、权限和最后 owner 保护 |
| Context | `create_context`、`transition_context` | draft 创建、激活和归档 |
| Context 关系 | `create_context_relation`、`replace_context_relation`、`remove_context_relation` | `collected_from` 等关系规则 |
| 外部编号 | `add_external_identifier`、`remove_external_identifier` | Project、draft Context、draft DataAsset 编号 |
| DataFile 登记 | `import_data_batch` 内部复用 `create_or_get_datafile_from_path` | 由唯一批量导入入口登记预期 SHA-256，保持默认 `blocked`；测试不得直接补写摘要 |
| DataFile 完整性 | `verify_and_mark_datafile_available` | 唯一 `available` 转换入口 |
| DataAsset | `create_data_asset`、`update_data_asset_draft`、`transition_data_asset` | 创建、校验和生命周期 |
| 资产关系 | `add_asset_relation`、`remove_asset_relation` | `uses_reference` 等关系 |
| 资产上下文 | `add_asset_context_link`、`remove_asset_context_link` | `source_sample`、`produced_by_experiment` |
| 可见性与文件授权 | `resolve_data_asset_access`、`resolve_context_access`、`resolve_data_asset_relation_access`、`resolve_data_asset_file_content_access` | 逐节点和指定 membership 授权 |
| 内部查询 | `query_data_assets` | 授权优先过滤和公开投影 |
| JBrowse | `get_jbrowse_asset_status`、`get_jbrowse_asset_config`、`resolve_jbrowse_asset_context`、`resolve_jbrowse_reference_asset`、`resolve_jbrowse_browser_file` | 仓库内 wiring 和授权回归 |
| 导入 | `import_data_batch --dry-run/--apply` | dry-run、幂等和冲突回滚 |
| 审计 | `append_core_audit_event` 的既有业务调用 | 核对事件，不由 recorder 代写 |

`build_jbrowse_indexes` 只验证现有 command 编排和 service 调用；E0 不要求安装或真实运行 `samtools`、`bgzip`、`tabix`，也不声称完成浏览器端到端验收。

## 3. Registry 固定快照

E1 实施前必须核对以下文件 SHA-256 和 current versions。任一值变化都应停止 E1，先评审 Registry 变化是否改变 G6 场景，不得静默更新期望值。

| 文件 | SHA-256 | registry_version |
| --- | --- | --- |
| `asset_profiles.json` | `eedc518309c0cc79b4a4d21c6936735e719195fd51f5c5b792d4ec792204adb8` | `3` |
| `context_profiles.json` | `476fb38ae6a9f3d2ea7a5b39f629338271ce775fb802170e4f7b3b5a73d42238` | `3` |
| `namespace_registry.json` | `f7bb683464cf2806c2a8b604a3c68cc1e66c41646554bcbb5802cc304d843220` | `3` |
| `relation_registry.json` | `2dfd3376186665fdd5b99802a80aa3a69e06439630cf947ba6f5a1fe5ee93718` | `3` |

G6 使用的 current versions 固定为：

- 资产 Profile：`sequence/reference_genome@4.0.0`、`sequence/raw_read_collection@1.0.0`、`table/research_table@3.0.0`；
- Context Profile：`material/basic_material@1.0.0`、`sample/basic_sample@2.0.0`、`experiment/basic_experiment@1.0.0`；
- Namespace：`bioproject@1.0.0`、`biosample@1.0.0`、`assembly_accession@2.0.0`、`sra_run@2.0.0`、`sra_study@1.0.0`、`sra_sample@1.0.0`、`sra_experiment@1.0.0`；
- Relation：`uses_reference@1.0.0`、`source_sample@1.0.0`、`produced_by_experiment@1.0.0`、`collected_from@1.0.0`。

`registry_snapshot.txt` 只保存以上文件 SHA-256、registry version、current version key 和运行时解析出的条目 digest，不复制完整 Registry JSON。

## 4. 固定合成对象

### 4.1 用户和 Project

| 用途 | 固定值 |
| --- | --- |
| 参考 Project owner | `g6_ref_owner` |
| 研究 Project owner | `g6_research_owner` |
| 第二 owner | `g6_second_owner` |
| manager | `g6_manager` |
| contributor | `g6_contributor` |
| viewer | `g6_viewer` |
| outsider | `g6_outsider` |
| inactive | `g6_inactive` |
| 参考 Project | `G6-REF` |
| 研究 Project | `G6-RESEARCH` |

所有账号均由 Django 用户模型在一次性测试库内创建，不使用真实邮箱、姓名或密码。密码字段使用 Django unusable password；证据只记录上述用户名或角色，不记录 password hash。

### 4.2 Context、资产和外部编号

| 对象 | 固定 code | Profile | visibility | 最小 metadata |
| --- | --- | --- | --- | --- |
| 材料 | `G6-MATERIAL-001` | `material/basic_material` | — | `material_type=cultivar`；`taxon.scientific_name=Oryza sativa` |
| 样本 | `G6-SAMPLE-001` | `sample/basic_sample` | — | `scientific_name=Oryza sativa`；`tissue=leaf` |
| 实验 | `G6-EXPERIMENT-001` | `experiment/basic_experiment` | — | `instrument=G6 sequencer`；`protocol=synthetic` |
| 参考基因组 | `G6-REFERENCE-001` | `sequence/reference_genome` | `public` | `assembly_method=synthetic`；`coverage=1` |
| 原始测序 | `G6-READS-001` | `sequence/raw_read_collection` | `lab_internal` | `library_layout=single`；`library_strategy=WGS`；`platform=G6` |
| 研究表格 | `G6-TABLE-001` | `table/research_table` | `public` | `delimiter=tab` |
| 退回场景资产 | `G6-RETURN-001` | `table/research_table` | `private` | `delimiter=tab` |
| 撤销批准资产 | `G6-WITHDRAW-001` | `table/research_table` | `lab_internal` | `delimiter=tab` |

固定关系：

- `G6-SAMPLE-001 --collected_from--> G6-MATERIAL-001`；
- `G6-READS-001 --source_sample--> G6-SAMPLE-001`；
- `G6-READS-001 --produced_by_experiment--> G6-EXPERIMENT-001`；
- `G6-TABLE-001 --uses_reference--> G6-REFERENCE-001`，目标位于另一个 Project 且必须先达到 `released + public`。

固定外部编号：

| namespace | display value | 目标 |
| --- | --- | --- |
| `bioproject` | `PRJNA9000001` | `G6-RESEARCH` Project |
| `sra_study` | `SRP9000001` | `G6-RESEARCH` Project |
| `biosample` | `SAMN90000001` | `G6-SAMPLE-001` draft Context |
| `sra_sample` | `SRS9000001` | `G6-SAMPLE-001` draft Context |
| `sra_experiment` | `SRX9000001` | `G6-EXPERIMENT-001` draft Context |
| `sra_run` | `SRR9000001` | `G6-READS-001` draft DataAsset |
| `assembly_accession` | `GCA_900000001.1` | `G6-REFERENCE-001` draft DataAsset |

Context 与 DataAsset 必须先登记编号和 draft 关系，再激活或提交。负向场景使用同一目标的合成替代编号，断言非 draft 状态拒绝变更；不得为负向场景写入随机或真实编号。

### 4.3 固定合成文件

以下内容均为 UTF-8、无 BOM、LF 换行。E1 必须按字节创建并断言大小及 SHA-256：

| 文件 | 内容转义表示 | 字节 | SHA-256 | file role |
| --- | --- | ---: | --- | --- |
| `g6_reference.fa` | `>chrG6\nACGTACGT\n` | 16 | `6382ac7aa85a8cf833d04d6943105103c3b1e5050655c5f9393fd031f73234ef` | `genome_fasta` |
| `g6_reads.fastq` | `@G6\nACGT\n+\nIIII\n` | 16 | `b0c23ae6103d10a2853fe5834599f89ee9c094d1a7c0e30bdf8676a99c1e9fe7` | `read_fastq` |
| `g6_table.tsv` | `sample\tvalue\nS01\t1\n` | 19 | `d38621fa6315c09f82f9a2db56be0c956c0bab4df2d40fa824b5b3d4f0f598f1` | `primary_table` |
| `g6_corrupt.tsv` | 初始与 `g6_table.tsv` 完全相同 | 19 | `d38621fa6315c09f82f9a2db56be0c956c0bab4df2d40fa824b5b3d4f0f598f1` | 不加入资产，仅用于完整性负向用例 |

四个文件只能创建在 `GENEDATA_G6_TEMP_ROOT` 下，并由第4.4节固定的 `import_data_batch` 基础批次登记。当前 `file_write_service` 不接收 SHA-256 参数，因此 G6 不允许测试代码直接修改 `DataFile.sha256`；由现有批量导入入口在验证清单摘要后登记该值。登记后 DataFile 必须为 `blocked`，随后调用 `verify_and_mark_datafile_available(..., roots=[GENEDATA_G6_TEMP_ROOT])`；只有大小与 SHA-256 同时匹配才允许变为 `available`。

负向完整性用例在基础批次成功登记 `g6_corrupt.tsv` 后、完整性复算前修改其物理内容，使登记摘要与实际内容不一致；预期 `verify_and_mark_datafile_available` 将其标记为 `quarantined`。不得直接更新 `sha256` 或 `availability_status`。结构化证据只保存相对文件名、字节数、期望摘要、实际摘要匹配结果和最终状态。

### 4.4 固定导入及后续生命周期顺序

由于 `import_data_batch` 每次只接受一个 `--username`，两个 Project 使用两个固定基础批次，避免把同一账号错误地变成两个 Project 的初始 owner：

- `G6-REFERENCE-BATCH-001` 由 `g6_ref_owner` 执行，包含 `G6-REF`、`G6-REFERENCE-001`、`g6_reference.fa`、对应 membership 和 Assembly accession；
- `G6-RESEARCH-BATCH-001` 由 `g6_research_owner` 执行，包含 `G6-RESEARCH`、三个 Context、`G6-READS-001`、`G6-TABLE-001`、其余三个 DataFile、两个主 membership、Context关系、资产上下文关系和其余外部编号。

两个基础批次均不包含跨 Project `uses_reference`，因为参考资产在导入时仍为 draft。`G6-RETURN-001` 与 `G6-WITHDRAW-001` 不放入导入批次；在成员和文件可用状态建立后，由 `g6_contributor` 通过 `create_data_asset` 分别创建并复用 `g6_table.tsv` 作为 `primary_table`，从而真实验证非特权 creator 规则。

执行顺序固定为：

1. 分别 `--dry-run` 两个基础批次，断言相对于执行前基线没有业务对象增量；
2. 分别首次 `--apply`，由各自 owner 创建 Project、draft Context、draft DataAsset 和 blocked DataFile，并完成 draft 外部编号登记；
3. 分别原样第二次 `--apply`，断言只复用对象且数量不增加；
4. 执行冲突批次并断言整批回滚；
5. 对三个主文件执行完整性复算并转为 `available`；修改 `g6_corrupt.tsv` 后执行负向复算并得到 `quarantined`；
6. 使用 Project service 为研究 Project 添加第二 owner、manager、contributor、viewer；先以 active 状态添加 `g6_inactive` 为 viewer，再通过 Django 用户模型将其停用，以验证已有成员停用后的 fail closed；
7. 激活 material、sample、experiment Context；
8. 将 `G6-REFERENCE-001` 提交、批准并发布为 public；
9. 通过 `add_asset_relation` 为 `G6-TABLE-001` 增加跨 Project `uses_reference`；
10. 由 `g6_contributor` 创建 `G6-RETURN-001` 和 `G6-WITHDRAW-001`，分别完成退回和撤销批准路径；主资产完成发布、归档及权限矩阵。

冲突批次 `G6-CONFLICT-BATCH-001` 固定先尝试创建 Project `G6-ROLLBACK` 和 sample Context `G6-ROLLBACK-SAMPLE`，最后把已经属于 `G6-SAMPLE-001` 的 `biosample:SAMN90000001` 登记到新 Context。预期在外部编号阶段产生冲突，并回滚该批次此前创建的 Project、Context 和审计记录。

基础批次第二次 apply 后的固定计数检查点为：8个用户、2个 Project、2个初始 owner membership、3个 Context、4个 DataFile、3个 DataAsset、3个 AssetFileMembership、2个 AssetContextLink、1个 ContextRelation、0个 DataAssetRelation 和7个 ExternalIdentifier。角色成员、两个独立生命周期资产和 `uses_reference` 建立后的检查点为：7个 ProjectMembership、5个 DataAsset、5个 AssetFileMembership 和1个 DataAssetRelation；冲突批次前后所有业务计数必须相同。

### 4.5 确定性规则

- 对象 code、用户名、编号、文件内容和场景顺序必须使用本文件固定值；
- 结构化证据用单调 `sequence` 表达顺序，不保存数据库自增主键；
- 自动生成时间只断言存在且顺序合理，不写入可比较的 TSV；
- `environment.txt` 可以记录 GitHub run ID 和 commit，但不得把当前时间作为业务验收条件；
- E1 不得为固定时间引入新的运行时依赖。

### 4.6 固定权限矩阵

`permission_matrix.tsv` 至少覆盖以下结果；“creator”固定为 `g6_contributor`：

| 资产状态/可见性 | owner/manager | creator | viewer | outsider | anonymous |
| --- | --- | --- | --- | --- | --- |
| draft/private | 允许 | 允许 | 拒绝 | 拒绝 | 拒绝 |
| draft/lab_internal | 允许 | 允许 | 允许 | 拒绝 | 拒绝 |
| released/public | 允许 | 允许 | 允许 | 允许 | 允许 |
| archived/public | 允许 | 允许 | 拒绝 | 拒绝 | 拒绝 |

另固定以下拒绝场景：

- inactive user 即使存在成员记录也不得访问；
- viewer、outsider 和 anonymous 均不得修改资产、Context、外部编号或成员；
- 文件不是指定资产 membership、文件不是 `available/current`、摘要不可解析或路径越出允许根时，内容访问必须拒绝；
- 跨 Project 私有或未发布目标不得成为 `uses_reference` 目标；
- 查询、关系投影和文件交付都必须重新授权目标节点，不能因入口资产可见而自动公开其他对象。

## 5. 数据库与运行模式白名单

G6 只允许：

| 用途 | 精确数据库名 |
| --- | --- |
| G6 MySQL service 基础库 | `gene_manage_g6_flow` |
| Django test runner 数据库 | `test_gene_manage_g6_flow` |

G6 必须拒绝其他数据库名，尤其不得使用 `gene_manage`、`gene_manage_ci`、`gene_manage_g5_empty`、`gene_manage_g5_guard`。连接 host 必须为 job 内 `127.0.0.1`，MySQL image 固定 `mysql:8.0.45`。

运行模式固定为：

| run_g5 | run_g6 | mode | 结果 |
| --- | --- | --- | --- |
| false | false | `standard` | 普通 CI，不生成 G6 artifact |
| true | false | `g5` | 只允许 G5 |
| false | true | `g6` | 只允许 G6 |
| true | true | 无 | 公共预检失败；G5/G6 job 均不得启动 |

`expected_commit` 是 G5/G6 共用的完整 commit SHA。G6 首次运行固定为 `run_g5=false`、`run_g6=true`，并要求实际 HEAD 完全匹配。

## 6. 精确旧表清单与 SQL 捕获

E0 冻结以下 14 个数据库表标识，来源为 G5 最终 schema 回归中的 `RETIRED_TABLES`：

```text
accession
accession_external_mapping
annotation
assembly
data_access_token
data_asset_accession
data_asset_annotation
data_asset_assembly
data_asset_sample
dataset
dataset_accession
file_relation
files_genomefile
sample
```

捕获规则：

1. migration 全部完成、最终 schema 断言通过后才开始运行期捕获；
2. 历史 migration 建库时对上述表的创建、查询或删除不计为 G6 运行期访问；
3. 使用 `CaptureQueriesContext` 或等价测试工具分别包围下列五类调用面，不保存 SQL 参数；
4. test-only extractor 从 SQL 的 `FROM`、`JOIN`、`UPDATE`、`INSERT INTO`、`DELETE FROM` 和 `DESCRIBE` 位置提取表标识，去除反引号、schema 前缀并转为小写；
5. 只与上述14项做精确集合交集，不使用 `annotation`、`sample` 等子串搜索；
6. extractor 必须有正负测试：命中 `` `dataset` `` 时拒绝，`annotation_feature` 和 `data_asset` 不得误报；
7. 每类调用面产生一组去重表名，写入 `runtime_tables.tsv`。

五类调用面固定为：

- `service_flow`：Project、Context、ExternalIdentifier、DataFile、DataAsset、生命周期和审计；
- `batch_import`：dry-run、首次 apply、重复 apply、冲突回滚；
- `internal_query`：成员、outsider 和 anonymous 查询；
- `jbrowse_index`：当前仓库内 JBrowse service 和 command wiring；
- `file_delivery`：指定 DataAsset membership 下的元数据和内容访问授权。

任何一类出现旧表标识都必须使 G6 失败，不允许以“只读”或“兼容查询”为理由放行。

## 7. 证据 recorder 协议

### 7.1 生命周期

- 只有显式设置 `GENEDATA_G6_EVIDENCE_DIR` 时启用；
- 只在第一次 G6 专项测试运行启用；
- 业务断言全部完成且测试数据库仍可读时生成；
- 在 test teardown 和数据库销毁前完成必需字段校验；
- 完整 `files` 测试再次执行同一测试时不设置该变量，不得覆盖第一次证据；
- 普通 CI、本地测试和 G5 未设置该变量时不得创建证据目录或文件；
- recorder 只读取测试结果，不创建或修改业务对象。

每个文件先写入同目录 `<name>.tmp`，flush、关闭并完成字段检查后再原子替换正式文件。遗留 `.tmp`、缺列、重复主键或空必需值均使 G6 失败。

### 7.2 固定文件与字段

| 文件 | 必需字段或列 |
| --- | --- |
| `environment.txt` | `actual_commit`、`expected_commit`、`python_version`、`django_version`、`mysql_client_version`、`mysql_server_version`、`database_name`、`run_mode` |
| `registry_snapshot.txt` | `file`、`sha256`、`registry_version`、`current_key`、`current_version`、`entry_digest` |
| `g6_tests.txt` | 专项测试命令、返回码、测试数量和结论，不含 traceback 之外的环境转储 |
| `files_tests.txt` | 完整测试命令、返回码、测试数量和结论 |
| `object_counts.tsv` | `object_type`、`expected_count`、`actual_count`、`result` |
| `lifecycle_events.tsv` | `sequence`、`target_code`、`operation`、`before_status`、`after_status`、`audit_event_type`、`result` |
| `permission_matrix.tsv` | `scenario`、`actor_role`、`target_code`、`operation`、`expected`、`actual`、`reason_code` |
| `import_idempotency.tsv` | `phase`、`object_type`、`before_count`、`after_count`、`created`、`reused`、`result` |
| `runtime_tables.tsv` | `call_surface`、`table_name` |
| `legacy_table_assertions.txt` | 14个固定表的逐项 `ABSENT_RUNTIME_ACCESS` 结果和 extractor 正负测试结果 |
| `run_summary.md` | 各阶段返回码、证据完整性、敏感扫描、总体结论和未执行边界 |
| `SHA256SUMS` | 除自身外全部正式证据文件的相对文件名和 SHA-256 |

所有 TSV 使用 UTF-8、无 BOM、LF 和固定表头；记录按业务 code 和场景顺序排序。不得写入数据库主键、完整 SQL、请求 cookie、授权头、密码散列或物理文件内容。

## 8. 路径归一化与敏感扫描

### 8.1 允许和归一化

- 原始 GitHub job 日志可以出现 runner 一次性工作目录和 `GENEDATA_G6_TEMP_ROOT`；
- artifact 中所有 G6 临时根统一替换为 `<G6_TEMP_ROOT>`，其余只保存相对文件名；
- `<G6_TEMP_ROOT>/g6_reference.fa` 等归一化值属于允许项；
- synthetic 用户、code 和第4节列出的外部编号属于明确白名单。

### 8.2 必须拒绝的标记

artifact 中出现下列任一内容必须阻止上传：

- 生产或开发受保护根：`/home/labuser/rdcheng/gd`、`/home/labuser/rdcheng/gd/manual_files`、`/var/backups/genedata-legacy`、`D:\gene_manage_system\gene_manage_system`；
- 带凭据数据库 URL，例如匹配 `mysql://user:password@` 或 `mysql+pymysql://user:password@`；
- `DJANGO_SECRET_KEY=`、`GENEDATA_DB_PASSWORD=`、`MYSQL_PWD=` 后跟非空值；
- PEM 私钥头、`Authorization: Bearer`、完整 API token；
- 不在第4节白名单中的 PRJ/SAM/SRR/SRP/SRS/SRX/GCA/GCF 形式外部编号；
- 真实姓名、邮箱或未列入固定合成用户名的人员标识。

扫描器至少包含以下契约测试：

| 输入 | 预期 |
| --- | --- |
| `<G6_TEMP_ROOT>/g6_table.tsv` | 允许 |
| GitHub 一次性路径归一化后的相对路径 | 允许 |
| `/home/labuser/rdcheng/gd/manual_files/a.fa` | 拒绝 |
| `GENEDATA_DB_PASSWORD=not-a-real-test-value` | 拒绝 |
| `SAMN12345678`（非白名单编号） | 拒绝 |

无论测试成功或失败，都先生成脱敏 `run_summary.md`。只有路径归一化、必需字段、敏感扫描和 `SHA256SUMS` 校验全部通过才允许上传 artifact；否则只保留 GitHub job 失败状态，不上传可能泄露信息的包。

## 9. E1 执行顺序契约

E1 后续必须实现以下顺序，不得合并或调整到测试库销毁之后：

1. 公共输入互斥和固定 commit 预检；
2. 数据库 host、名称和 MySQL 版本白名单预检；
3. 安装依赖并运行 Django check、migration 漂移检查；
4. 运行 G6 专项测试一次，启用 recorder；
5. 在 teardown 前完成结构化证据和运行期旧表断言；
6. 再运行完整 `files` 测试，不启用 recorder；
7. 汇总成功或失败状态并归一化路径；
8. 校验证据字段和 Registry snapshot；
9. 运行敏感扫描；
10. 生成并复核 `SHA256SUMS`；
11. 只有全部校验通过才上传 artifact。

首次 G6 不能与 E1 实现合并批准。E1 独立评审、精确提交推送和普通 CI 成功后，必须再次申请首次 G6 运行批准。

## 10. E0 完成标准

E0 只有同时满足以下条件才完成：

1. 唯一调用面固定且没有第二套生产写入入口；
2. Registry SHA-256、版本和使用条目固定；
3. 合成用户、Project、Context、资产、编号和文件固定；
4. 数据库白名单和 standard/g5/g6 模式固定；
5. 14张旧表和五类运行期捕获面固定；
6. recorder 生命周期、文件名、字段和原子写入固定；
7. 路径归一化、禁止标记和正负扫描用例固定；
8. E1顺序和后续人工 Gate 固定；
9. 独立评审确认本契约与当前代码和已批准边界一致。

## 11. 当前状态

**E0 已获单独批准、完成契约编写且独立评审通过。E1 已于 2026-12-03 获得单独批准，并于 2026-12-04 完成本地实现和独立交付评审；等待精确提交、推送和普通 CI。首次 G6、开发/生产 migration 和生产部署均未批准。**
