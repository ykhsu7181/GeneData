---
title: GeneData Active Documents
status: active
owner: 徐杨珂
last_reviewed: 2026-12-22
supersedes: null
---

# GeneData Active Documents

以下内容是当前项目允许作为实施依据的规则和文档。

| 主题 | 当前有效依据 | 状态 |
| --- | --- | --- |
| 仓库开发规则 | `/AGENTS.md` | active |
| 当前实现状态 | 代码、migration、测试和 CI | active |
| 文件管理主链路 | `DataFile + FileRelation` 是当前遗留实现；新仓目标由 ADR-004 及空库代码审计决定 | active implementation fact；不是目标设计 |
| DataAsset 统一科研数据身份 | `docs/adr/ADR-001-dataasset-unified-identity.md` | active；旧数据迁移段落已被 ADR-004 替代，固定专业实体目标已被 ADR-005 修订 |
| DataAsset 最小 schema、文件成员和发布边界 | `docs/adr/ADR-002-dataasset-minimum-schema.md` | active；旧数据回填段落已被 ADR-004 替代，DataAssetAccession 目标已被 ADR-005 替代 |
| DataAsset T3 新增结构实施历史 | `docs/architecture/GeneData_DataAsset_T3新增结构实施方案.md` | reference；开发结果保留，固定专业关系目标已被 ADR-005 替代，生产未部署 |
| 通用科研数据仓库总体设计 | `docs/architecture/GeneData_通用科研数据仓库重新定位说明.md` | active；替代原总体设计 |
| 新仓空库启用与旧系统离线收口 | `docs/adr/ADR-004-greenfield-data-layer-and-legacy-archive.md` | active；旧数据库要求独立备份恢复，`manual_files` 原地保留且不保证恢复；未授权生产操作 |
| DataAsset 核心载荷与专业上下文边界 | `docs/adr/ADR-003-dataasset-payload-and-context-boundaries.md` | active；迁移实施段落已被 ADR-004 替代，固定专业实体关系目标已被 ADR-005 替代 |
| DataAsset 通用上下文、外部标识与 Project 授权 | `docs/adr/ADR-005-dataasset-context-identifiers-and-project-authorization.md` | active；阶段一至三已完成开发与 CI 收口；阶段三 migration 尚未在开发或生产数据库执行，生产尚未部署；阶段四 API、前端和新 Token 方案未完成 |
| ADR-005 第一阶段新核心基础实施 | `docs/architecture/GeneData_ADR005_阶段一新核心基础实施方案.md` | reference；阶段一开发与 CI 已完成，未发生业务入口切换、生产部署或旧表删除 |
| ADR-005 第二阶段权限与保留能力切换 | `docs/architecture/GeneData_ADR005_阶段二权限与保留能力切换实施方案.md` | active；P0 与 Gate A-D 已完成开发、独立评审、提交、推送和远程 CI；GeneData CI #51 已在 commit `33dfb97` 成功；生产尚未部署，未授权旧表删除 |
| ADR-005 Gate D 新仓导入与内部查询 | `docs/architecture/GeneData_ADR005_GateD新仓导入与内部查询实施方案.md` | active；D0-D3 已完成开发、独立评审、提交、推送和远程 CI；生产尚未部署 |
| ADR-005 Gate D 阶段二收口评审 | `docs/audits/GeneData_ADR005_GateD阶段二收口评审_20261130.md` | reference；阶段二开发与 CI 收口证据；不代表生产部署或真实数据验收完成 |
| ADR-005 第二阶段 P0 调用面处置矩阵 | `docs/audits/GeneData_ADR005_阶段二P0调用面处置矩阵_20261127.md` | active；基于 commit `1de5530`，规定阶段二各能力入口的唯一去向 |
| ADR-005 第三阶段旧结构退出与空库验收 | `docs/architecture/GeneData_ADR005_阶段三旧结构退出与空库验收实施方案.md` | active；Gate A、C1-C4、Gate D/G5 和 Gate E/G6 已完成开发与 CI 验收；第三阶段总体收口评审通过；开发和生产数据库未执行阶段三 migration，生产尚未部署 |
| ADR-005 第三阶段 P0 调用面处置矩阵 | `docs/audits/GeneData_ADR005_阶段三P0调用面处置矩阵_20261130.md` | reference；基于 commit `9a2f24d` 的 Gate A 实施前基线；当前调用面以 Gate A 收口评审为准 |
| ADR-005 第三阶段实施方案评审 | `docs/audits/GeneData_ADR005_阶段三实施方案评审_20261130.md` | reference；修订后通过文档评审，不代表任何 schema 删除或生产操作完成 |
| ADR-005 第三阶段 Gate A1 后端旧路由清理评审 | `docs/audits/GeneData_ADR005_阶段三GateA1后端旧路由清理评审_20261130.md` | reference；A1 本地实现与回归证据；A2 后续已完成，A3、提交推送、远程 CI、生产部署和 schema 删除均未完成 |
| ADR-005 第三阶段 Gate A2 前端旧入口清理评审 | `docs/audits/GeneData_ADR005_阶段三GateA2前端旧入口清理评审_20261130.md` | reference；A2 本地实现与回归证据；A3、提交推送、远程 CI、生产部署和 schema 删除均未完成 |
| ADR-005 第三阶段 Gate A3 后端旧运行代码清理评审 | `docs/audits/GeneData_ADR005_阶段三GateA3后端旧运行代码清理评审_20261130.md` | reference；A3 实现位于 commit `905c6d3`，GeneData CI #52 成功；生产部署和 schema 删除均未完成 |
| ADR-005 第三阶段 Gate A 收口评审 | `docs/audits/GeneData_ADR005_阶段三GateA收口评审_20261130.md` | reference；Gate A1-A3 已完成开发、评审、独立提交推送和远程 CI；不授权 schema 删除或生产部署 |
| ADR-005 第三阶段 Gate B 旧结构删除附录 | `docs/architecture/GeneData_ADR005_阶段三GateB旧结构删除附录.md` | draft；C1-C4 已完成独立交付与 CI；C1-C4 migration 均未在开发或生产数据库执行；不授权 migration 应用或生产操作 |
| ADR-005 第三阶段 Gate B 删除卡片评审 | `docs/audits/GeneData_ADR005_阶段三GateB删除卡片评审_20261130.md` | reference；历史实施前评审；C1-C4 后续均已完成独立提交、推送和 CI，当前状态以各批次交付记录为准 |
| ADR-005 第三阶段 Gate C1 过渡字段退出实施评审 | `docs/audits/GeneData_ADR005_阶段三GateC1过渡字段退出实施评审_20261130.md` | reference；commit `2e7cdda` 已提交推送，GeneData CI #53 成功；开发/生产未应用 migration，生产尚未部署 |
| ADR-005 第三阶段 Gate C2 关系与 Dataset 身份退出审批及实施记录 | `docs/architecture/GeneData_ADR005_阶段三GateC2关系与Dataset身份退出审批申请.md` | active；commit `4af4bec5fb165c024199d57246e310f5860ccf2c` 已提交推送，GeneData CI run `46375027052` 成功；开发/生产数据库未执行 migration，生产尚未部署 |
| ADR-005 第三阶段 Gate C2 关系与 Dataset 身份退出交付评审 | `docs/audits/GeneData_ADR005_阶段三GateC2关系与Dataset身份退出交付评审_20261130.md` | reference；C2 独立交付与远程 CI 已完成；不代表数据库应用或生产部署 |
| ADR-005 第三阶段 Gate C3 专业实体退出实施前审计与审批申请 | `docs/architecture/GeneData_ADR005_阶段三GateC3专业实体退出审批申请.md` | draft；历史审批输入；C3 后续已获批准并完成开发、提交、推送和 CI，当前状态以 C3 独立交付评审为准 |
| ADR-005 第三阶段 Gate C3 专业实体退出独立交付评审 | `docs/audits/GeneData_ADR005_阶段三GateC3专业实体退出独立交付评审_20261202.md` | reference；commit `a56d04a` 已提交推送，GeneData CI run `46844477491` 成功；开发和生产数据库均未执行 `0035`，生产尚未部署 |
| ADR-005 第三阶段 Gate C4 旧 Token 退出审批及实施记录 | `docs/architecture/GeneData_ADR005_阶段三GateC4旧Token退出实施前审计与审批申请.md` | active；commit `5a2e482` 已提交推送，GeneData CI run `47005053343` 成功；开发和生产数据库未执行 migration，生产尚未部署 |
| ADR-005 第三阶段 Gate C4 旧 Token 退出独立交付评审 | `docs/audits/GeneData_ADR005_阶段三GateC4旧Token退出独立交付评审_20261203.md` | reference；独立评审通过；不授权开发或生产 migration、生产部署或真实数据操作 |
| ADR-005 第三阶段 Gate C4 交付状态记录 | `docs/audits/GeneData_ADR005_阶段三GateC4交付状态记录_20261203.md` | reference；C4 提交、推送和远程 CI 已完成；开发和生产数据库未执行 migration，生产尚未部署 |
| ADR-005 第三阶段 Gate D / G5 空库验证实施方案 | `docs/architecture/GeneData_ADR005_阶段三GateD_G5空库验证实施方案.md` | active；首次 G5 run `47011177034` 基于固定 commit 成功，独立证据评审通过；开发和生产数据库未执行 migration，生产尚未部署 |
| ADR-005 第三阶段 Gate D / G5 空库验证实施方案评审 | `docs/audits/GeneData_ADR005_阶段三GateD_G5空库验证实施方案评审_20261203.md` | reference；修订后通过；建议分开批准工作流实现和首次 G5 运行，不授权开发或生产数据库操作 |
| ADR-005 第三阶段 Gate D / G5 工作流实现独立交付评审 | `docs/audits/GeneData_ADR005_阶段三GateD_G5工作流实现独立交付评审_20261203.md` | reference；独立评审通过，无阻断项；允许精确暂存并独立提交推送，推送后仅运行普通 CI，不授权首次 G5 |
| ADR-005 第三阶段 Gate D 工作流交付状态记录 | `docs/audits/GeneData_ADR005_阶段三GateD工作流交付状态记录_20261203.md` | reference；实现已提交推送，普通 CI 成功且 G5 skipped；首次 G5 已批准，等待以状态提交固定 SHA 触发；不授权开发或生产数据库操作 |
| ADR-005 第三阶段首次 G5 运行独立评审与状态记录 | `docs/audits/GeneData_ADR005_阶段三首次G5运行独立评审与状态记录_20261203.md` | reference；run `47011177034` 与固定 commit 匹配，D0-D2、证据校验和独立评审通过；开发和生产数据库未执行 migration，生产尚未部署 |
| ADR-005 第三阶段 Gate E / G6 最小后端流程验证实施方案 | `docs/architecture/GeneData_ADR005_阶段三GateE_G6最小后端流程验证实施方案.md` | draft；历史实施输入；E0、E1、普通 CI 和首次 G6 已完成，当前结果以 G6 独立评审及第三阶段总体收口记录为准 |
| ADR-005 第三阶段 Gate E / G6 实施方案独立评审 | `docs/audits/GeneData_ADR005_阶段三GateE_G6实施方案独立评审_20261203.md` | reference；首次评审的 4 项阻断问题和 3 项重要澄清项均已关闭；方案可申请 E0，尚未批准任何实施或运行 |
| ADR-005 第三阶段 Gate E / G6 E0 验收契约 | `docs/architecture/GeneData_ADR005_阶段三GateE_E0验收契约.md` | active；E0 验收契约已用于首次 G6，运行及独立证据评审通过；不授权 migration 或生产部署 |
| ADR-005 第三阶段 Gate E / G6 E0 验收契约独立评审 | `docs/audits/GeneData_ADR005_阶段三GateE_E0验收契约独立评审_20261203.md` | reference；E0 评审通过；允许单独申请 E1，不授权测试/CI 实现、G6、migration 或生产操作 |
| ADR-005 第三阶段 Gate E / G6 E1 独立交付评审 | `docs/audits/GeneData_ADR005_阶段三GateE_E1独立交付评审_20261204.md` | reference；历史运行前交付评审；E1 后续已提交推送并通过普通 CI，首次 G6 结果以独立证据评审为准 |
| ADR-005 第三阶段 Gate E E1 交付状态与首次 G6 运行批准 | `docs/audits/GeneData_ADR005_阶段三GateE_E1交付状态与首次G6运行批准_20261204.md` | reference；历史首次运行批准记录；首次 G6 后续已按固定 commit 运行并通过独立证据评审 |
| ADR-005 第三阶段首次 G6 运行独立评审与状态记录 | `docs/audits/GeneData_ADR005_阶段三首次G6运行独立评审与状态记录_20261204.md` | reference；CI #63 基于固定 commit `7bc6886` 成功，artifact 外层及内部校验、最小业务闭环、权限、幂等、旧表零访问和脱敏复核均通过；开发/生产未执行 migration，生产尚未部署 |
| ADR-005 第三阶段总体收口评审 | `docs/audits/GeneData_ADR005_阶段三总体收口评审_20261204.md` | reference；Gate A、C1-C4、G5、G6 及本地回归满足阶段完成标准；开发与 CI 收口完成，开发和生产数据库未执行阶段三 migration，生产尚未部署 |
| ADR-005 第四阶段正式 API 与前端实施 | `docs/architecture/GeneData_ADR005_第四阶段正式API与前端实施方案.md` | active；Gate B 31 个端点及权限补测已独立提交推送，普通 CI #67、#68 成功；Gate B 开发与普通 CI 收口完成；Gate C、migration、开发/生产数据库和生产均未授权 |
| ADR-005 第四阶段正式 API 与前端页面清单 | `docs/architecture/GeneData_ADR005_第四阶段正式API与前端页面清单.md` | active；Gate A 契约基线，不代表 API 或页面已经实现，不构成 Gate B/C 实施授权 |
| ADR-005 第四阶段 Gate A 契约与实施矩阵 | `docs/architecture/GeneData_ADR005_第四阶段GateA契约与实施矩阵.md` | active；31 个端点、权限投影、并发、错误、唯一 service 去向和前端复用边界已固定；四批代码及总体补测已交付，普通 CI #68 成功；Gate C 未授权 |
| ADR-005 第四阶段 Gate A 机器契约 | `docs/contracts/GeneData_catalog_api_v1.json` | active；状态为 `gate-b-all-endpoints-implemented`，仅描述 31 个端点均已实现；增量测试在普通 CI #68 通过，其他验收状态以独立记录为准 |
| ADR-005 第四阶段 Gate A 独立交付评审 | `docs/audits/GeneData_ADR005_第四阶段GateA独立交付评审_20261208.md` | reference；Gate A 评审通过，后续 Gate B 已获独立批准；不构成 Gate C、migration、数据库或生产授权 |
| ADR-005 第四阶段实施方案独立评审 | `docs/audits/GeneData_ADR005_第四阶段实施方案独立评审_20261204.md` | reference；修订后评审通过，建议并已获批仅进入 Gate A |
| ADR-005 第四阶段方案与 Gate A 批准记录 | `docs/audits/GeneData_ADR005_第四阶段方案与GateA批准记录_20261208.md` | reference；2026-12-08 正式批准第四阶段方案，仅授权 Gate A；Gate B/C 需分别重新申请 |
| ADR-005 第四阶段 Gate B 批准记录 | `docs/audits/GeneData_ADR005_第四阶段GateB批准记录_20261208.md` | reference；Gate A 评审通过后正式批准 Gate B 后端 API 实施；Gate C、migration、开发/生产数据库、生产和真实数据均未授权 |
| ADR-005 第四阶段 Gate B 第一批独立交付评审 | `docs/audits/GeneData_ADR005_第四阶段GateB第一批独立交付评审_20261208.md` | reference；Session、Registry、Project 共 15 个端点已完成本地实现、独立评审和完整后端回归；尚未提交、推送或运行远程 CI；Gate B 其他批次未实施 |
| ADR-005 第四阶段 Gate B 第一批交付状态 | `docs/audits/GeneData_ADR005_第四阶段GateB第一批交付状态_20261208.md` | reference；commit `ddcee87` 已提交推送，普通 CI run `47966590216` 成功；G5/G6 未运行；DataAsset 核心 API 为下一独立批次 |
| ADR-005 第四阶段 Gate B 第二批 DataAsset 核心 API 独立交付评审 | `docs/audits/GeneData_ADR005_第四阶段GateB第二批DataAsset核心API独立交付评审_20261208.md` | reference；历史提交前评审，4 个 DataAsset 核心端点通过本地评审和回归；后续提交、推送与 CI 状态见第二批交付状态记录 |
| ADR-005 第四阶段 Gate B 第三批 Context 与外部编号实施记录 | `docs/audits/GeneData_ADR005_第四阶段GateB第三批Context与外部编号实施记录_20261221.md` | reference；提交前本地实施、测试和自评记录；首次独立评审未通过，修复后复评通过；后续提交和 CI 事实见第三批交付状态 |
| ADR-005 第四阶段 Gate B 第三批 Context 与外部编号修复复评 | `docs/audits/GeneData_ADR005_第四阶段GateB第三批Context与外部编号修复复评_20261222.md` | reference；两项摘要错配窗口已修复，隔离 MySQL 交错测试与 311 项回归通过；仅本地复评，尚未提交、推送或运行远程 CI |
| ADR-005 第四阶段 Gate B 第三批交付状态 | `docs/audits/GeneData_ADR005_第四阶段GateB第三批交付状态_20261222.md` | reference；commit `a2e9255` 已独立提交推送，普通 CI #66 / `50941453663` 成功；G5/G6 未运行，数据库 migration 和生产部署未执行 |
| ADR-005 第四阶段 Gate B 第四批本地实施记录 | `docs/audits/GeneData_ADR005_第四阶段GateB第四批本地实施记录_20261222.md` | reference；最后 4 个端点本地实现、机器契约 31/31、隔离 MySQL 315 项回归通过；尚未独立交付评审、提交推送或远程 CI，代理和生产均未验收 |
| ADR-005 第四阶段 Gate B 第四批修复复评 | `docs/audits/GeneData_ADR005_第四阶段GateB第四批修复复评_20261222.md` | reference；JBrowse 关联对象状态泄露已修复，本地复评通过；隔离 MySQL 316 项回归通过，尚未提交推送或运行远程 CI，代理和生产仍未验收 |
| ADR-005 第四阶段 Gate B 总体补测复评与收口记录 | `docs/audits/GeneData_ADR005_第四阶段GateB总体补测复评与收口记录_20261222.md` | reference；提交前本地复评记录，317 项本地回归通过（1 项既有 skip）；后续交付与 CI 结果见总体增量交付状态 |
| ADR-005 第四阶段 Gate B 总体增量交付与 CI 状态 | `docs/audits/GeneData_ADR005_第四阶段GateB总体增量交付与CI状态_20261222.md` | reference；commit `37c5815` 已独立提交推送，普通 CI #68 / `50989234562` 成功；Gate B 开发与普通 CI 收口，Gate C 未授权，数据库和生产未验收 |
| ADR-005 第四阶段 Gate B 第二批交付状态 | `docs/audits/GeneData_ADR005_第四阶段GateB第二批交付状态_20261218.md` | reference；commit `1b06202` 已提交推送，普通 CI #65 / `50242257245` 成功；G5/G6 未运行；下一批为 Context/ExternalIdentifier，开发和生产业务数据库未执行 migration |
| ADR-005 第三阶段 Gate C3 材料上下文与外部标识设计 | `docs/architecture/GeneData_ADR005_阶段三GateC3材料上下文与外部标识设计.md` | active；Registry/Profile 前置能力和通用 Namespace 资产 Profile 约束已获批准；不授权旧模型删除或生产操作 |
| ADR-005 第三阶段 Gate C3 材料上下文与外部标识设计评审 | `docs/audits/GeneData_ADR005_阶段三GateC3材料上下文与外部标识设计评审_20261201.md` | reference；修订后技术评审通过，并记录实施前发现的 Namespace Profile 约束缺口及批准处置；C3 删除尚未批准 |
| ADR-005 第三阶段 Gate C3 Registry 前置能力实施评审 | `docs/audits/GeneData_ADR005_阶段三GateC3Registry前置能力实施评审_20261201.md` | reference；commit `0c86c81` 与 CI run `46552573447` 成功；C3-T0 后续也已完成交付，不授权旧模型删除或生产操作 |
| ADR-005 第三阶段 Gate C3-T0 测试去耦交付评审 | `docs/audits/GeneData_ADR005_阶段三GateC3T0测试去耦交付评审_20261201.md` | reference；commit `169a254` 已提交推送，GeneData CI #56 成功；允许申请 C3 删除批准，但本身不构成删除或生产授权 |
| Dataset 到 DataAsset 代码审计 | `docs/audits/GeneData_Dataset到DataAsset实施前审计_20261118.md` | reference |
| ADR-004 G4 代码适用性与调用面审计 | `docs/audits/GeneData_ADR004_G4代码适用性与调用面审计_20261126.md` | reference；本地审计交付物完成，G2 隔离恢复和 G3 仍未验收，不授权删除或实施 |
| API 使用与接口边界 | `docs/api_pages.md` | active |
| 开发、CI、部署与运维 | `docs/OPERATIONS.md` | active |
| ADR-004 G1/G2 离线收口操作 | `docs/GeneData_ADR004_G1_G2离线收口操作清单.md` | active；文档评审通过，G1 已由生产输出验证；G2 备份、清单和隔离恢复仍待验收 |
| Metadata TSV 数据准备 | `docs/metadata_tsv_source_guide.md` | active |
| 已知安全例外 | `docs/security_exceptions.md` | active |
| 旧生产数据审计 | T0、T1、T4 生产只读证据作为历史决策依据保留；全量迁移、回填和切换路线已由 ADR-004 终止 | reference |
| GenomeFile 退役 | 当前代码与 `0025_delete_genomefile`；生产 migration 和数据状态独立验收 | active |
| 数据血缘模型 | 尚未批准最终模型 | draft |

未列入本表的历史实施方案、评审意见、阶段记录和发布执行单不能指导当前实现。需要追溯时使用 Git 历史；
新的长期文档必须替代或更新现有主题入口，不得再创建平行“最终版”。
