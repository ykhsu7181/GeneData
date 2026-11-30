---
title: GeneData ADR-005 第三阶段 Gate B 删除卡片评审
status: reference
owner: 徐杨珂
last_reviewed: 2026-11-30
supersedes: null
---

# GeneData ADR-005 第三阶段 Gate B 删除卡片评审

## 1. 评审结论

Gate B 删除附录已覆盖实施方案列出的全部候选，并按 C1 至 C4 拆开依赖、替代结构、测试处置和恢复边界。技术评审通过。用户随后于 2026-11-30 正式批准其中的 C1；C2-C4 仍未获得删除授权。

## 2. 证据复核

| 检查项 | 结论 |
| --- | --- |
| 基线 | `1a1798b69b2c97c812fd0365ef7b560615489ff7`，与远程分支分歧为 `0 0` |
| 活动运行调用 | 排除 model、历史 migration、测试和文档后，旧 model 无导入或 ORM 调用 |
| 旧字段调用 | 未发现运行代码读取 C1 待删字段；`DataAsset.published_at` 明确不在删除范围 |
| 外键依赖 | C1 先断开字段，C2 先删关系再删 Dataset，C3 先删叶子专业实体再删 Accession，C4 独立 |
| 新核心保护 | `DataFile`、`AssetFileMembership`、`DataAsset`、Context/Relation、ExternalIdentifier、ProjectMembership、Annotation Feature 结构均明确保留 |
| 测试调用 | 已区分旧模型自身测试、需要改写的过渡测试和必须保留的负向回归 |
| 数据边界 | 不迁移旧生产业务数据；历史 migration 保留；后续只新增正向 migration |
| 恢复边界 | 未部署可回退本批代码；已应用破坏性 migration 后依赖备份或前向恢复，不承诺自动恢复旧值 |

## 3. 评审中纠正的风险

1. `AnnotationFeatureIndex` 不能随旧 Annotation 删除，只移除旧外键并把 `annotation_asset` 收紧为唯一必填目标。
2. `DataFile` 不能删除；文件级旧授权字段退出后仍保留物理文件、可用性和校验事实。
3. `FileRelation` 的测试不能继续查询待删表来证明“不写入”，应改成运行 SQL/结构性负向回归。
4. `DataAccessToken` 的删除不代表新机器 Token 已设计完成，第四阶段边界保持不变。
5. `Species` 没有被 ADR-005 本阶段批准退出，不得夹带删除。

## 4. 未执行项

- 本评审形成时未修改 model 或 migration；后续 C1 实施状态由 C1 实施评审记录；
- 本评审形成时未运行 migration、后端全量测试或前端测试；
- 未访问生产数据库；
- C2 后续已于 2026-11-30 获批并完成本地实现、测试及独立交付评审；C3-C4 未批准；
- C1 后续已在 commit `2e7cdda` 独立提交并推送，GeneData CI #53 成功；开发和生产数据库未执行 migration。

## 5. 下一步

C1 已完成独立提交、推送和远程 CI。C2 已获批并完成本地实现、测试及独立交付评审，下一步是独立提交、推送和远程 CI；C3 依赖 C1/C2，C4 虽无 schema 外键依赖，但为保持退役顺序仍最后实施。不得把四批合成一个 migration。
