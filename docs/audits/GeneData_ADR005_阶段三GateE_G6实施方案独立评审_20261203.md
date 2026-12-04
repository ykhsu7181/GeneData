---
title: GeneData ADR-005 第三阶段 Gate E / G6 实施方案独立评审
status: reference
owner: 徐杨珂
last_reviewed: 2026-12-03
supersedes: null
---

# GeneData ADR-005 第三阶段 Gate E / G6 实施方案独立评审

## 1. 评审对象与范围

评审对象：

- `docs/architecture/GeneData_ADR005_阶段三GateE_G6最小后端流程验证实施方案.md`；
- 当前 HEAD `779f7826109dcd63c000945491ed23b183152341` 上的 model、唯一 service、Registry、测试和 `ci.yml`；
- ADR-004、ADR-005 及第三阶段已批准边界。

本次只评审方案是否可实施、可验证和不越界，不修改方案正文，不批准 E0/E1，不新增测试或工作流，也不运行 G6、migration 或生产操作。

## 2. 总体评价

方案方向与 ADR-005 一致：使用一次性 MySQL、合成 Django 用户和合成文件，通过现有唯一 service 验证 Project、Context、ExternalIdentifier、DataAsset、文件成员、权限、生命周期、导入和查询，不进入正式 API、前端、Token 或生产环境。跨 Project 公共参考资产、旧表零访问和证据包也被纳入完成标准。

但当前方案尚有四项阻断问题和三项重要澄清项。若直接批准 E1，可能出现测试场景顺序与 service 约束冲突、DataFile 始终处于 blocked、测试库销毁后无法生成约定证据，或一次手动触发同时运行 G5/G6。因此结论为：**需修订后再次评审，当前不批准实施。**

## 3. 阻断问题

### B1：证据由谁、何时生成尚未定义

方案要求 `object_counts.tsv`、`lifecycle_events.tsv`、`permission_matrix.tsv`、`import_idempotency.tsv` 和 `runtime_tables.tsv`，同时规定端到端场景由 Django 测试编排，不新增复制业务逻辑的管理命令。

当前 Django test database 在测试结束后销毁；普通测试输出不能自动生成上述结构化证据。方案没有说明：

- 证据是在测试事务内、测试 teardown 前还是 job 结束时导出；
- 由哪个测试专用组件写出；
- 目标测试和完整 `files` 测试重复运行时是否覆盖证据；
- 普通 CI 未设置 G6 环境变量时如何保证不产生本地文件副作用。

**要求修订：** E0 必须固定唯一的测试证据协议。建议端到端测试只在显式 `GENEDATA_G6_EVIDENCE_DIR` 存在时，由测试专用 recorder 在断言完成且数据库仍可读时写入脱敏临时文件；普通测试只做断言、不写证据。recorder 只记录测试结果，不承担业务写入。证据文件必须使用原子写入并在 job 内校验必需字段。

### B2：Context/资产外部编号的登记顺序与 service 约束冲突

方案先写“创建并激活” Context，再写登记 BioSample、SRA Sample 和 SRA Experiment。当前 `external_identifier_service` 明确要求 DataAsset 和 Context 目标必须仍为 `draft`，否则拒绝修改。

同样，SRA Run 和 Assembly accession 必须在资产离开 draft 前登记。若按方案文字顺序执行，Context 已 active，外部编号写入会失败。

**要求修订：** 固定顺序为“创建 draft → 登记并验证 ExternalIdentifier → 建立 draft 关系 → 激活 Context / 提交资产”。同时增加负向断言，证明 active Context 和非 draft DataAsset 的编号修改被拒绝。

### B3：DataFile 完整性状态缺少唯一转换入口

方案表格只列出 `file_write_service`。但当前 `create_or_get_datafile_from_path` 创建的 DataFile 默认是 `blocked`，且不会自动计算或验证 SHA-256。DataAsset 在提交/发布完整校验时要求文件为 `available` 且 SHA-256 有效，内容访问还要求 `content_version` 可解析。

方案目前的“坏 checksum 被拒绝”也未说明拒绝发生在文件完整性验证还是 DataAsset draft 创建阶段；当前 draft 创建允许尚未完整的合法草稿。

**要求修订：** 把 `datafile_integrity_service.verify_and_mark_datafile_available` 列为唯一完整性转换入口。G6 应在临时允许根目录创建文件、登记预期大小和 SHA-256、执行真实复算并标记 available；错误摘要应进入 quarantined/blocked，并在提交或内容访问时 fail closed。不得直接赋值 `availability_status=available`，也不得把 draft 宽松规则误写成创建即拒绝。

### B4：`run_g5` 与 `run_g6` 的互斥和 concurrency 规则不完整

当前 `ci.yml` 只有 `run_g5`，`expected_commit` 描述和 concurrency 表达式都只认识 G5。方案只要求增加 `run_g6` 和不同 group，但没有规定当两个输入同时为 `true` 时的行为。

如果实现者直接扩展条件，可能在同一 dispatch 同时启动 G5/G6，或把 G6 错分到 standard/G5 concurrency group。

**要求修订：** 明确 `run_g5` 与 `run_g6` 互斥；两者同时为真必须在预检阶段失败且不得启动任一验证 job。`expected_commit` 描述应泛化为手动验证共用固定 SHA。concurrency mode 必须确定性产生 `standard`、`g5` 或 `g6`，不得依赖含糊的布尔短路。首次 G6 只允许 `run_g6=true`、`run_g5=false`。

## 4. 重要澄清项

### M1：JBrowse/索引验收强度需要准确命名

当前 `build_jbrowse_indexes` command 测试对实际 builder 使用 mock，证明的是命令编排和新 DataAsset 路径，不证明 samtools/bgzip/tabix 或完整浏览器运行成功。方案同时写“既有专项测试继续通过”和“JBrowse/索引验证”，容易把 wiring regression 描述成外部程序端到端验收。

**要求修订：** G6 明确只验收当前仓库内 service/command wiring、授权和无旧表依赖。若要求真实建立 FAI、tabix 或浏览器配置，必须另列工具版本、合成 FASTA/GFF、运行命令和证据，并在发现依赖安装时按停止条件拆分任务。

### M2：旧表零访问需要精确表名和捕获边界

现有导入测试只在命令运行期使用 `CaptureQueriesContext`，并以带引号的精确表名检查部分旧表。G6 方案写了概念名称，但没有固定最终禁止表全集，也没有区分 migration 建库期间的历史表访问与最终运行期访问。

**要求修订：** E0 从 G5 退出表清单生成固定的数据库表名列表；只捕获 migration 完成后的 G6 运行期 SQL；按解析后的精确表标识判断，不使用 `annotation` 等模糊子串，以免误报 `annotation_feature`。至少覆盖 service 流程、导入、查询、JBrowse/索引和文件交付的调用边界。

### M3：路径脱敏规则过宽且与现有输出冲突

方案要求扫描“绝对工作路径”，但 `import_data_batch` 会输出绝对 reports 目录，Django traceback 和 GitHub runner 日志也可能包含一次性 `/home/runner/...` 路径。把所有绝对路径视为敏感信息会造成稳定误报；反之不做区分又可能遗漏真实生产路径。

**要求修订：** 只禁止生产主机名、生产/开发受保护根目录、凭据和非合成标识。一次性 runner/temp 路径允许出现在原始 job 日志，但进入 artifact 前应归一化为 `<G6_TEMP_ROOT>` 或只保存相对路径。敏感扫描规则及允许列表必须在 E0 固定并有正负测试。

## 5. 非阻断建议

- 固定所有合成 code、用户名、外部编号和时间字段，避免证据随运行漂移；
- 明确 G6 基础数据库名和 Django 自动生成的 `test_` 数据库名白名单；
- 明确目标端到端测试是否在完整 `files` 测试中再次执行；若重复执行，证据 recorder 只能由首次目标运行启用；
- `registry_snapshot.txt` 应保存 Registry 文件 SHA-256 和 current version keys，不复制全部 Registry 内容；
- artifact 仍应采用“失败时先汇总、敏感扫描通过后才上传”的 G5 模式。

## 6. 评审结论与重新评审门槛

**结论：需修订后再次评审；当前不批准 E0、E1 或首次 G6。**

方案完成以下修改后可重新申请评审：

1. 固定测试证据 recorder 的生命周期、输出目录和普通 CI 无副作用规则；
2. 调整 ExternalIdentifier、Context 激活和 DataAsset 生命周期顺序；
3. 纳入 DataFile integrity service 和正确的失败阶段；
4. 定义 G5/G6 输入互斥、固定 SHA 与 concurrency 三态规则；
5. 明确 JBrowse/索引是 wiring 验收还是外部工具端到端验收；
6. 固定运行期旧表清单、SQL 捕获边界和精确匹配方式；
7. 收窄并测试路径脱敏规则。

修订与再次评审完成前，不得修改 `ci.yml`、新增 G6 测试、触发 G6、执行开发/生产 migration 或进行生产部署。

## 7. 修订后再次独立评审

### 7.1 再评审对象与方法

再次评审对象为同一实施方案的修订工作区版本，不创建平行“最终版”文档。评审重新核对：

- 当前 HEAD `779f7826109dcd63c000945491ed23b183152341` 的 `external_identifier_service`、`file_write_service`、`datafile_integrity_service`、DataAsset 提交校验和文件访问边界；
- 当前 `.github/workflows/ci.yml` 的 `run_g5`、`expected_commit`、concurrency 和 G5 job 条件；
- 现有导入、查询、JBrowse/索引和文件访问测试的真实验证强度；
- 首次评审列出的 4 项阻断问题、3 项重要澄清项和非阻断建议是否已经进入可执行契约。

本次仍然只评审方案，不修改业务代码、测试或 CI，不运行 G6，也不访问或迁移开发/生产数据库。

### 7.2 七项意见复核

| 首次意见 | 修订结果 | 再评审结论 |
| --- | --- | --- |
| B1 证据生成者和生命周期不明确 | 固定 `GENEDATA_G6_EVIDENCE_DIR`；recorder 仅在专项运行、数据库仍可读且 teardown 前写证据；普通测试无文件副作用；采用原子写入和字段校验 | 已解决 |
| B2 外部编号登记顺序与 service 冲突 | 明确 Project 编号的独立权限规则；Context/DataAsset 固定为 draft 创建、登记编号、建关系、再激活/提交，并加入非 draft 拒绝断言 | 已解决 |
| B3 DataFile 缺少完整性转换入口 | 将 `verify_and_mark_datafile_available` 固定为唯一转换入口；登记后保持 blocked，真实复算后才 available；错误摘要进入 quarantined/blocked，提交和访问 fail closed | 已解决 |
| B4 G5/G6 互斥与并发规则不完整 | 两输入默认关闭且互斥；同时为真由公共预检阻断；固定 standard/g5/g6 三态 concurrency；首次 G6 固定输入组合和 commit | 已解决 |
| M1 JBrowse/索引验证强度含糊 | 限定为仓库内 service/command wiring、授权和零旧表依赖；明确不宣称 samtools/bgzip/tabix 或浏览器端到端成功 | 已解决 |
| M2 旧表捕获范围和匹配方式不精确 | 要求 E0 从 G5 冻结精确表名全集；只捕获 migration 后运行期 SQL；按解析表标识匹配并覆盖五类业务调用面 | 已解决 |
| M3 路径脱敏规则过宽 | 允许原始 job 日志中的一次性路径；artifact 统一为 `<G6_TEMP_ROOT>` 或相对路径；只禁止受保护根、主机名、凭据和非合成标识，并要求正负测试 | 已解决 |

### 7.3 非阻断建议复核

修订方案还固定了以下实施约束：

- 合成 code、用户名、外部编号和时间字段必须确定；
- G6 基础库和 Django `test_` 库必须使用独立白名单；
- recorder 只在首次专项运行启用，完整 `files` 测试不得覆盖证据；
- Registry snapshot 只保存 SHA-256、current version key 和条目 digest；
- 成功或失败均先形成脱敏摘要，只有敏感扫描、字段检查和内部校验全部通过才上传 artifact。

这些约束与当前代码边界一致，没有引入第二套业务写入 service、旧表 fallback、正式 API、前端、Token 或生产配置。

### 7.4 再评审结论

**结论：修订后的 Gate E/G6 实施方案独立技术评审通过，首次评审的 4 项阻断问题和 3 项重要澄清项均已关闭。**

该结论只证明方案具备进入分步审批的条件，不自动批准后续实施。下一步可以单独申请 **E0 验收契约固定**；E0 完成并评审通过后，才可申请 E1 测试与 CI 工作流实现。首次 G6 仍必须在 E1 独立交付、提交推送和普通 CI 成功后再次取得人工批准。

本次评审不授权：

- 修改 `.github/workflows/ci.yml`；
- 新增或运行 G6 测试；
- 触发首次 G6；
- 执行开发或生产 migration；
- 连接生产系统、导入真实数据或进行生产部署。
