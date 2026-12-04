---
title: GeneData Active Documents
status: active
owner: 徐杨珂
last_reviewed: 2026-12-01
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
| DataAsset 通用上下文、外部标识与 Project 授权 | `docs/adr/ADR-005-dataasset-context-identifiers-and-project-authorization.md` | active；阶段一、二已完成开发与 CI 收口；阶段三 Gate A1-A3 已在 commit `905c6d3` 独立提交推送，GeneData CI #52 成功；阶段四、删除 migration 和生产验收未完成 |
| ADR-005 第一阶段新核心基础实施 | `docs/architecture/GeneData_ADR005_阶段一新核心基础实施方案.md` | reference；阶段一开发与 CI 已完成，未发生业务入口切换、生产部署或旧表删除 |
| ADR-005 第二阶段权限与保留能力切换 | `docs/architecture/GeneData_ADR005_阶段二权限与保留能力切换实施方案.md` | active；P0 与 Gate A-D 已完成开发、独立评审、提交、推送和远程 CI；GeneData CI #51 已在 commit `33dfb97` 成功；生产尚未部署，未授权旧表删除 |
| ADR-005 Gate D 新仓导入与内部查询 | `docs/architecture/GeneData_ADR005_GateD新仓导入与内部查询实施方案.md` | active；D0-D3 已完成开发、独立评审、提交、推送和远程 CI；生产尚未部署 |
| ADR-005 Gate D 阶段二收口评审 | `docs/audits/GeneData_ADR005_GateD阶段二收口评审_20261130.md` | reference；阶段二开发与 CI 收口证据；不代表生产部署或真实数据验收完成 |
| ADR-005 第二阶段 P0 调用面处置矩阵 | `docs/audits/GeneData_ADR005_阶段二P0调用面处置矩阵_20261127.md` | active；基于 commit `1de5530`，规定阶段二各能力入口的唯一去向 |
| ADR-005 第三阶段旧结构退出与空库验收 | `docs/architecture/GeneData_ADR005_阶段三旧结构退出与空库验收实施方案.md` | active；Gate A、C1-C4 及 Gate D/G5 的开发与 CI 验收已完成；首次 G5 和独立证据评审通过；开发和生产数据库未执行 migration，生产尚未部署 |
| ADR-005 第三阶段 P0 调用面处置矩阵 | `docs/audits/GeneData_ADR005_阶段三P0调用面处置矩阵_20261130.md` | reference；基于 commit `9a2f24d` 的 Gate A 实施前基线；当前调用面以 Gate A 收口评审为准 |
| ADR-005 第三阶段实施方案评审 | `docs/audits/GeneData_ADR005_阶段三实施方案评审_20261130.md` | reference；修订后通过文档评审，不代表任何 schema 删除或生产操作完成 |
| ADR-005 第三阶段 Gate A1 后端旧路由清理评审 | `docs/audits/GeneData_ADR005_阶段三GateA1后端旧路由清理评审_20261130.md` | reference；A1 本地实现与回归证据；A2 后续已完成，A3、提交推送、远程 CI、生产部署和 schema 删除均未完成 |
| ADR-005 第三阶段 Gate A2 前端旧入口清理评审 | `docs/audits/GeneData_ADR005_阶段三GateA2前端旧入口清理评审_20261130.md` | reference；A2 本地实现与回归证据；A3、提交推送、远程 CI、生产部署和 schema 删除均未完成 |
| ADR-005 第三阶段 Gate A3 后端旧运行代码清理评审 | `docs/audits/GeneData_ADR005_阶段三GateA3后端旧运行代码清理评审_20261130.md` | reference；A3 实现位于 commit `905c6d3`，GeneData CI #52 成功；生产部署和 schema 删除均未完成 |
| ADR-005 第三阶段 Gate A 收口评审 | `docs/audits/GeneData_ADR005_阶段三GateA收口评审_20261130.md` | reference；Gate A1-A3 已完成开发、评审、独立提交推送和远程 CI；不授权 schema 删除或生产部署 |
| ADR-005 第三阶段 Gate B 旧结构删除附录 | `docs/architecture/GeneData_ADR005_阶段三GateB旧结构删除附录.md` | draft；C1 已完成远程交付；C2 已获批并通过本地实施及独立交付评审，待提交、推送和 CI；C3-C4 仍待逐批批准；不授权生产操作 |
| ADR-005 第三阶段 Gate B 删除卡片评审 | `docs/audits/GeneData_ADR005_阶段三GateB删除卡片评审_20261130.md` | reference；技术评审通过；C1 已完成交付，C2 已通过独立交付评审，C3-C4 未批准 |
| ADR-005 第三阶段 Gate C1 过渡字段退出实施评审 | `docs/audits/GeneData_ADR005_阶段三GateC1过渡字段退出实施评审_20261130.md` | reference；commit `2e7cdda` 已提交推送，GeneData CI #53 成功；开发/生产未应用 migration，生产尚未部署 |
| ADR-005 第三阶段 Gate C2 关系与 Dataset 身份退出审批及实施记录 | `docs/architecture/GeneData_ADR005_阶段三GateC2关系与Dataset身份退出审批申请.md` | active；C2 已于 2026-11-30 获批并通过独立交付评审；待提交、推送和 CI；开发/生产数据库未执行 migration |
| ADR-005 第三阶段 Gate C2 关系与 Dataset 身份退出交付评审 | `docs/audits/GeneData_ADR005_阶段三GateC2关系与Dataset身份退出交付评审_20261130.md` | reference；无阻断项；允许仅暂存 C2 文件独立提交、推送并运行远程 CI |
| ADR-005 第三阶段 Gate C3 专业实体退出实施前审计与审批申请 | `docs/architecture/GeneData_ADR005_阶段三GateC3专业实体退出审批申请.md` | draft；Registry 前置能力已在 commit `0c86c81` 完成提交推送和 CI；C3-T0 独立交付评审已通过、待提交推送和 CI，尚未批准删除 migration 或生产操作 |
| ADR-005 第三阶段 Gate C3 材料上下文与外部标识设计 | `docs/architecture/GeneData_ADR005_阶段三GateC3材料上下文与外部标识设计.md` | active；Registry/Profile 前置能力和通用 Namespace 资产 Profile 约束已获批准；不授权旧模型删除或生产操作 |
| ADR-005 第三阶段 Gate C3 材料上下文与外部标识设计评审 | `docs/audits/GeneData_ADR005_阶段三GateC3材料上下文与外部标识设计评审_20261201.md` | reference；修订后技术评审通过，并记录实施前发现的 Namespace Profile 约束缺口及批准处置；C3 删除尚未批准 |
| ADR-005 第三阶段 Gate C3 Registry 前置能力实施评审 | `docs/audits/GeneData_ADR005_阶段三GateC3Registry前置能力实施评审_20261201.md` | reference；commit `0c86c81` 已提交推送，GeneData CI run `46552573447` 成功；C3-T0 独立交付评审已通过、待提交推送和 CI，不授权旧模型删除或生产操作 |
| ADR-005 第三阶段 Gate C3-T0 测试去耦交付评审 | `docs/audits/GeneData_ADR005_阶段三GateC3T0测试去耦交付评审_20261201.md` | reference；独立交付评审通过；允许仅提交 C3-T0 相关文件并运行 CI，不授权旧模型删除、migration 应用或生产操作 |
| ADR-005 第三阶段 Gate C4 旧 Token 退出审批及实施记录 | `docs/architecture/GeneData_ADR005_阶段三GateC4旧Token退出实施前审计与审批申请.md` | active；commit `5a2e482` 已提交推送，GeneData CI run `47005053343` 成功；开发和生产数据库未执行 migration，生产尚未部署 |
| ADR-005 第三阶段 Gate C4 旧 Token 退出独立交付评审 | `docs/audits/GeneData_ADR005_阶段三GateC4旧Token退出独立交付评审_20261203.md` | reference；独立评审通过，允许精确暂存并交付；不授权开发或生产 migration、生产部署或真实数据操作 |
| ADR-005 第三阶段 Gate C4 交付状态记录 | `docs/audits/GeneData_ADR005_阶段三GateC4交付状态记录_20261203.md` | reference；C4 提交、推送和远程 CI 已完成；开发和生产数据库未执行 migration，生产尚未部署 |
| ADR-005 第三阶段 Gate D / G5 空库验证实施方案 | `docs/architecture/GeneData_ADR005_阶段三GateD_G5空库验证实施方案.md` | active；首次 G5 run `47011177034` 基于固定 commit 成功，独立证据评审通过；开发和生产数据库未执行 migration，生产尚未部署 |
| ADR-005 第三阶段 Gate D / G5 空库验证实施方案评审 | `docs/audits/GeneData_ADR005_阶段三GateD_G5空库验证实施方案评审_20261203.md` | reference；修订后通过；建议分开批准工作流实现和首次 G5 运行，不授权开发或生产数据库操作 |
| ADR-005 第三阶段 Gate D / G5 工作流实现独立交付评审 | `docs/audits/GeneData_ADR005_阶段三GateD_G5工作流实现独立交付评审_20261203.md` | reference；独立评审通过，无阻断项；允许精确暂存并独立提交推送，推送后仅运行普通 CI，不授权首次 G5 |
| ADR-005 第三阶段 Gate D 工作流交付状态记录 | `docs/audits/GeneData_ADR005_阶段三GateD工作流交付状态记录_20261203.md` | reference；实现已提交推送，普通 CI 成功且 G5 skipped；首次 G5 已批准，等待以状态提交固定 SHA 触发；不授权开发或生产数据库操作 |
| ADR-005 第三阶段首次 G5 运行独立评审与状态记录 | `docs/audits/GeneData_ADR005_阶段三首次G5运行独立评审与状态记录_20261203.md` | reference；run `47011177034` 与固定 commit 匹配，D0-D2、证据校验和独立评审通过；开发和生产数据库未执行 migration，生产尚未部署 |
| ADR-005 第三阶段 Gate E / G6 最小后端流程验证实施方案 | `docs/architecture/GeneData_ADR005_阶段三GateE_G6最小后端流程验证实施方案.md` | draft；7 项评审意见已关闭；E0 已完成；E1 已单独批准并完成本地实现及独立交付评审，等待精确提交、推送和普通 CI；不授权首次 G6、开发/生产 migration 或生产部署 |
| ADR-005 第三阶段 Gate E / G6 实施方案独立评审 | `docs/audits/GeneData_ADR005_阶段三GateE_G6实施方案独立评审_20261203.md` | reference；首次评审的 4 项阻断问题和 3 项重要澄清项均已关闭；方案可申请 E0，尚未批准任何实施或运行 |
| ADR-005 第三阶段 Gate E / G6 E0 验收契约 | `docs/architecture/GeneData_ADR005_阶段三GateE_E0验收契约.md` | active；E0 已单独批准并通过独立评审；E1 已按契约单独批准并完成本地实现及独立交付评审；首次 G6 尚未批准 |
| ADR-005 第三阶段 Gate E / G6 E0 验收契约独立评审 | `docs/audits/GeneData_ADR005_阶段三GateE_E0验收契约独立评审_20261203.md` | reference；E0 评审通过；允许单独申请 E1，不授权测试/CI 实现、G6、migration 或生产操作 |
| ADR-005 第三阶段 Gate E / G6 E1 独立交付评审 | `docs/audits/GeneData_ADR005_阶段三GateE_E1独立交付评审_20261204.md` | reference；E1 本地实现与独立评审通过；等待精确提交、推送和普通 CI；不授权首次 G6、migration 或生产部署 |
| ADR-005 第三阶段 Gate E E1 交付状态与首次 G6 运行批准 | `docs/audits/GeneData_ADR005_阶段三GateE_E1交付状态与首次G6运行批准_20261204.md` | reference；E1 commits `af073a3`、`0f6bda0` 已推送，普通 CI #62 成功且 G5/G6 skipped；首次 G6 已批准，等待本状态记录提交后固定 SHA 运行；不授权 migration 或生产部署 |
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
