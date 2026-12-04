---
title: GeneData ADR-005 第三阶段 Gate E / G6 E0 验收契约独立评审
status: reference
owner: 徐杨珂
last_reviewed: 2026-12-03
supersedes: null
---

# GeneData ADR-005 第三阶段 Gate E / G6 E0 验收契约独立评审

## 1. 评审范围

评审对象：

- `docs/architecture/GeneData_ADR005_阶段三GateE_E0验收契约.md`；
- 已通过技术评审的 Gate E/G6 总体实施方案；
- 当前 HEAD `779f7826109dcd63c000945491ed23b183152341` 的 service、Registry、migration、测试和 `ci.yml`。

本次只评审 E0 是否把后续 E1 所需验收输入固定为可实施、可验证且不越界的契约。未修改业务代码、测试或 CI，未运行 G6，未访问或迁移开发/生产数据库。

## 2. 调用面与唯一事实来源

逐项核对 E0 列出的 Project、Context、ExternalIdentifier、DataFile、DataAsset、查询、文件访问、JBrowse、导入和审计入口，结果如下：

- Project 和成员操作指向现有 `project_service`，包含最后 owner 保护；
- Context 和资产只通过现有 write service 创建、关联和转换；
- 外部编号顺序符合当前 service 对 draft Context/DataAsset 的要求；
- 文件 `available` 状态只由 `verify_and_mark_datafile_available` 转换；
- 查询和文件内容访问复用现有授权入口；
- JBrowse 范围明确限制为仓库内 wiring 与授权，不冒充外部工具端到端验收；
- recorder 只读取测试结果，不成为第二套业务写入入口。

结论：调用面与当前唯一实现一致。

## 3. 导入、SHA-256 与生命周期可执行性

评审中发现当前 `file_write_service.create_or_get_datafile_from_path` 不接受 SHA-256 参数；若让测试直接补写 `DataFile.sha256`，将违反 E0 的唯一写入边界。E0 已将流程收敛为：

1. 由现有 `import_data_batch` 校验清单 SHA-256；
2. 命令内部复用 `create_or_get_datafile_from_path` 登记文件，并保存已经验证的摘要；
3. DataFile 保持默认 `blocked`；
4. 再由 `verify_and_mark_datafile_available` 对允许根内的真实文件复算大小和 SHA-256；
5. 只有复算一致才变为 `available`。

负向用例使用“登记成功后物理内容改变”模拟摘要不一致，预期进入 `quarantined`，不需要测试代码直接更新摘要或状态。

单个 `import_data_batch` 只能使用一个 actor。E0 因此拆成参考和研究两个基础批次，分别由各自 Project owner 执行，避免错误地把同一账号变成两个 Project 的初始 owner。导入完成后才添加研究 Project 角色，并由 contributor 创建退回和撤销批准场景资产。该顺序与当前权限、draft、完整性和生命周期约束一致。

结论：原有潜在实施歧义已在 E0 内关闭，不需要扩大 E1 为业务 service 修改。

## 4. Registry 与合成数据核对

- 四个 Registry 文件 SHA-256 与当前工作区文件重新计算结果一致；
- 资产、Context、Namespace 和 Relation current version 与 Registry 内容一致；
- `PRJNA9000001`、`SAMN90000001`、`SRP9000001`、`SRS9000001`、`SRX9000001`、`SRR9000001` 和 `GCA_900000001.1` 均符合对应格式；
- Namespace 的允许目标与 E0 目标一致；
- `uses_reference`、`source_sample`、`produced_by_experiment` 和 `collected_from` 的 source/target Profile 与当前 Registry 一致；
- 三个主文件的字节数和 SHA-256 已独立复算，与 E0 固定值一致；
- `lab_internal` 使用当前 model 的真实枚举值，没有沿用显示名称 `internal`。

结论：Registry 与合成输入具备确定性；任一 Registry 摘要变化都被定义为 E1 停止条件。

## 5. 数据库、旧表与SQL捕获核对

- G6 仅允许 `gene_manage_g6_flow` 和 Django test runner 的 `test_gene_manage_g6_flow`；
- 明确拒绝生产库、普通 CI、G5 empty 和 G5 guard 数据库名；
- 14项禁止表与 Gate D `RETIRED_TABLES` 完全一致；
- SQL 捕获从 migration 完成后开始，不把历史 migration 的必要旧表访问误判为业务 fallback；
- 捕获覆盖 service、导入、查询、JBrowse/索引和文件交付五类边界；
- 表名使用解析后的精确集合匹配，并要求 extractor 正负测试，避免把 `annotation_feature` 误报为 `annotation`。

结论：数据库身份与零旧表访问契约明确。

## 6. 证据、脱敏与运行顺序核对

E0 已固定：

- recorder 仅在显式证据目录存在时启用；
- 在数据库仍可读且 teardown 前写出结构化证据；
- 普通测试、完整测试重跑和 G5 不产生或覆盖 G6 证据；
- 临时文件原子替换、固定表头、排序和必需字段校验；
- runner 临时路径进入 artifact 前归一化为 `<G6_TEMP_ROOT>`；
- 受保护根、凭据、非合成编号和人员标识的拒绝规则及正负测试；
- 失败先形成脱敏摘要，只有扫描和内部校验均通过才上传 artifact；
- E1 实现、普通 CI 和首次 G6 仍为三个独立 Gate。

结论：证据生命周期和安全边界满足首次评审要求。

## 7. 遗留风险与实施检查点

未发现阻断 E0 的问题。E1 实施时仍必须重点检查：

1. 不得为了简化测试直接写 `DataFile.sha256`、`availability_status` 或 DataAsset/Context 状态；
2. 两个基础批次的 dry-run 以“相对基线零增量”判断，不错误要求用户表为空；
3. `g6_inactive` 必须先作为 active user 加入成员，再停用账号；
4. `uses_reference` 只能在参考资产达到 `released + public` 后创建；
5. recorder 必须在专项测试第一次运行且数据库未销毁时输出；
6. E1 若发现必须修改现有业务 service、Registry/Profile 或 model，应立即停止并申请独立修复，不得夹带到测试工作流。

## 8. 评审结论

**E0 验收契约独立评审通过，E0 完成标准满足。**

本结论允许将 E0 状态记录为“已批准、已实施、独立评审通过”，并允许下一步单独申请 E1“端到端测试与 CI 工作流实现”。本结论本身不批准 E1，不批准首次 G6，也不授权开发/生产 migration、真实数据导入或生产部署。
