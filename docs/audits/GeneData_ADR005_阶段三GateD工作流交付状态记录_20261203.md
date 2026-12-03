---
title: GeneData ADR-005 第三阶段 Gate D 工作流交付状态记录
status: reference
owner: 徐杨珂
last_reviewed: 2026-12-03
supersedes: null
---

# GeneData ADR-005 第三阶段 Gate D 工作流交付状态记录

## 1. 已完成事项

- Gate D0/G5 工作流实现已在 commit `51a7507dc26f94e73bb7ba753413e0bbc8d12de9` 独立提交并推送；
- 推送后本地分支与远程上游差异为 `0 0`；
- 普通 CI run `47010170795` 成功：Django job 与前端 job 均成功；
- 本次普通 CI 未启用 `run_g5`，G5 job 为 `skipped`，因此不能作为 G5 验收证据；
- 未在开发数据库或生产数据库执行 migration，未进行生产部署或真实数据操作。

普通 CI 运行链接：<https://github.com/ykhsu7181/GeneData/actions/runs/47010170795>

## 2. 首次 G5 批准

2026-12-03，首次 G5 运行获得人工批准，批准范围仅包括一次受控运行：

1. 在当前功能分支上手动触发既有 `ci.yml`；
2. 输入 `run_g5=true`；
3. `expected_commit` 必须等于本状态记录独立提交并推送后的完整 commit SHA；
4. 只使用 GitHub Actions job 内一次性 MySQL 8.0 service 和白名单临时数据库；
5. commit、预检、数据库目标、守卫或敏感信息扫描任一检查失败即停止；
6. 不连接、不迁移开发或生产数据库，不部署生产环境，不导入真实数据；
7. 本次批准不自动授权重跑；若首次运行失败，应先评审失败原因，再决定是否重新批准。

## 3. 记录时状态

**Gate D 工作流实现已提交、推送、普通 CI 完成；G5 尚未运行。首次 G5 已批准，等待状态提交固定 SHA 后触发。**
