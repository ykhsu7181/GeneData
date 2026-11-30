---
title: GeneData ADR-005 第三阶段 Gate A 收口评审
status: reference
owner: 徐杨珂
last_reviewed: 2026-11-30
supersedes: null
---

# GeneData ADR-005 第三阶段 Gate A 收口评审

## 1. 最终判断

Gate A1、A2、A3 的功能和独立交付标准均已满足。整组变更已在 commit `905c6d3` 独立提交并推送，GeneData CI #52 的 Django 与前端 job 均成功。因此 Gate A 已完成交付，可以进入 Gate B 编写逐项删除卡片；仍不能据此直接创建或执行删除 migration。

## 2. 完成标准复核

| 检查面 | 结论 | 证据 |
| --- | --- | --- |
| 后端活动 URL | 通过 | 旧 API v1、专业对象、查询、旧文件详情/下载、dashboard 和旧自定义后台路由不再解析 |
| 前端活动入口 | 通过 | 仅保留中性 `/dashboard`、CodonW 和回首页兜底；旧页面、导航和 API client 已退出 |
| management command 帮助面 | 通过 | `files` 应用仅剩 7 个新仓或通用文件命令 |
| 保留 service | 通过 | 活动 service/command 不再导入旧业务模型；FileRelation 写入和旧授权 fallback 已退出 |
| 新仓保留能力 | 通过 | DataAsset 授权、导入、内部查询、JBrowse 资产交付/索引和 Context/Identifier/Project service 仍有回归测试 |
| 独立归档边界 | 通过 | GenomeFile 410 archive 与 CodonW 独立能力继续保留 |
| schema 状态 | 符合 Gate A 边界 | 未修改 model 或 migration；旧表仍在，等待 Gate B/C |
| 独立交付 | 通过 | commit `905c6d3` 已推送；GeneData CI #52 成功 |

## 3. 评审纠正

P0 曾把旧 warehouse dashboard 和 `refresh_dashboard_cache` 判断为可保留的新仓能力。A2/A3 以代码为证确认它们直接读取 Accession、Assembly 和 Annotation，现已连同 view、service、命令和前端调用一起退出。P0 已降为实施前 reference，不再作为当前调用面。

## 4. 风险与边界

- 旧 model、字段、表、constraint 和对应模型测试仍存在，这是 Gate A 的预期状态，不是遗漏；
- 历史 migration 必须保留，不能为减少字符串命中而修改；
- GenomeFile 410 archive 属于独立批准边界，不计作 Dataset/专业实体旧活动入口；
- 正式 DataAsset 搜索、详情、manifest、普通用户文件访问及前端尚未建设；
- 当前工作区还有用户文档、实验材料、生产清单、构建和临时目录，后续独立提交必须明确排除。

## 5. 下一步门槛

进入 Gate B，为每个拟退出的旧 model、字段、constraint 和表建立删除卡片，逐项证明替代结构、活动调用为零、测试覆盖和回滚条件。Gate B 仍不自动授权任何删除 migration。
