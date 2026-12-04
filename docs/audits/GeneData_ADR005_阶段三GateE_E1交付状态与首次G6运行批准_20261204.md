---
title: GeneData ADR-005 第三阶段 Gate E E1 交付状态与首次 G6 运行批准
status: reference
owner: 徐杨珂
last_reviewed: 2026-12-04
supersedes: null
---

# GeneData ADR-005 第三阶段 Gate E E1 交付状态与首次 G6 运行批准

## 1. E1 交付状态

- E1 主实现已在 commit `af073a3270999eff9416babd93bf1e5bf39f8ef1` 独立提交并推送；
- 首次普通 CI run `47239971625`（GeneData CI #61）发现测试证据中的路径分隔符只适配 Windows，Django 作业失败；该失败未运行 G5 或 G6，也未访问开发或生产数据库；
- 跨平台路径归一化修复已在 commit `0f6bda080f12c3faec91f893eaaf8a917a849c8e` 独立提交并推送；
- 普通 CI run `47240492218`（GeneData CI #62）基于 commit `0f6bda080f12c3faec91f893eaaf8a917a849c8e` 成功；
- CI #62 中普通模式预检、Django checks and tests、Frontend behavior and build 均成功，G5 和 G6 job 均为 `skipped`；
- 推送后本地分支与远端上游分叉为 `0 0`；
- 未在开发或生产数据库执行 migration，未部署生产环境，首次 G6 尚未运行。

普通 CI 地址：<https://github.com/ykhsu7181/GeneData/actions/runs/47240492218>

## 2. 首次 G6 运行批准

2026-12-04，首次 G6 运行获得人工批准。批准范围仅包括一次受控运行：

1. 先将本状态记录和活动文档索引独立提交并推送；
2. 在 `feature/external-tool-data-api-v1` 分支手动触发既有 `.github/workflows/ci.yml`；
3. 输入必须为 `run_g6=true`、`run_g5=false`；
4. `expected_commit` 必须严格等于本状态记录独立提交并推送后的完整 commit SHA，实际运行 HEAD 必须与其一致；
5. 只允许使用 GitHub Actions 中的一次性 MySQL 8.0.45 service、白名单数据库 `gene_manage_g6_flow` 及 Django 自动创建的测试数据库 `test_gene_manage_g6_flow`；
6. 不连接、不迁移开发或生产数据库，不读取生产文件，不导入真实数据，不部署生产环境；
7. 固定 commit、运行模式、数据库目标、测试、旧表零访问、证据完整性或敏感信息扫描任一检查失败即停止；
8. 仅在证据终检通过时上传 `adr005-g6-<commit>` artifact；运行完成后必须独立下载并复核证据，不能仅凭工作流绿色状态批准 Gate E 收口；
9. 本次批准不授权自动或人工重跑。若首次运行失败，应先评审失败原因，再决定是否重新批准。

## 3. 未授权事项

本记录不授权：

- 第二次或后续 G6 运行；
- 修改 G6 验收契约、测试数据、Registry/Profile、业务 model、service、API 或前端；
- 在开发或生产数据库执行 migration；
- 生产部署、旧库升级、旧数据迁移或真实数据导入；
- 将 G6 结果直接解释为生产验收完成。

## 4. 当前状态

**E1 已提交、推送并通过普通 CI；首次 G6 已批准，等待本状态记录独立提交推送并固定新的完整 commit SHA 后触发。开发和生产数据库均未执行 migration，生产尚未部署。**
