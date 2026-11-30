---
title: GeneData ADR-005 第三阶段 Gate A2 前端旧入口清理评审
status: reference
owner: 徐杨珂
last_reviewed: 2026-11-30
supersedes: null
---

# GeneData ADR-005 第三阶段 Gate A2 前端旧入口清理评审

## 1. 评审结论

Gate A2 已通过本地独立评审。活动 Vue 路由、顶部导航、页面、组件和 API client 不再提供旧 Accession、Assembly、Annotation、Dataset/Data Overview、raw/transcriptome 查询、旧 JBrowse 或旧自定义后台入口。

当前只允许进入 Gate A3 旧命令与 service 清理。本评审不授权删除 model/schema、创建正式 DataAsset 前端、生产部署或真实数据操作。

## 2. 保留边界

前端仅保留：

- 通用应用壳、语言切换和中性建设状态首页；
- 不直接读取旧科研实体的 CodonW 任务界面；
- `/dashboard`、`/tools/codonw` 及未知地址回首页的最小路由。

中性首页不读取业务数据，不展示旧对象统计，也不冒充阶段四正式 DataAsset 页面。

## 3. 退出内容

- 旧 Accession、Assembly、Annotation、数据一览、原始数据、转录组、区块、旧 Codon 页面和 JBrowse 页面；
- 对应导航、搜索、地图、表格、偏好、详情抽屉和管理后台组件；
- 对应 API client、导航 helper、旧页面测试和本地偏好 service；
- CodonW 中跳转到已删除 `/codon-card` 的详情按钮；
- 只服务已删除页面的 `d3`、`echarts` 和 `xlsx` 依赖。

## 4. A1 事实纠正

A2 扫描确认原 `/warehouse/dashboard/` 实现仍直接查询 `Accession`、`Assembly` 和 `Annotation`，与 P0 中“新仓 dashboard”的判断不一致。已补充注销该后端路由，首页改为中性应用壳；`dashboard_service.py` 等未注册旧 service 留待 A3 统一删除。

## 5. 回归保护

新增前端回归测试，断言：

- 活动 router 只包含中性首页、CodonW 和 catch-all；
- 活动前端源码不调用旧科研对象、旧查询、旧 dashboard 和旧后台 API；
- 代表性旧页面、组件、service 和 JBrowse helper 已删除；
- 中性首页不调用 API，也不出现 DataAsset 临时界面；
- 所有保留的静态 i18n 引用均存在。

## 6. 验证结果

| 检查 | 结果 |
| --- | --- |
| `npm ci` | 通过；本机 Node 25 对旧 `node-ipc` 报 engine warning，CI 使用 Node 20 |
| `npm test` | 通过，8 项 |
| `npm run lint` | 通过 |
| `npm run build` | 通过；仅有 vendor/entrypoint 体积警告 |
| `python manage.py check` | 通过，0 个问题 |
| `python manage.py makemigrations --check --dry-run files` | 通过，无 migration 变化 |
| `python manage.py test files --noinput --verbosity 0` | 通过，453 项；跳过 2 项 |

远程 CI、提交和推送尚未执行。npm 在依赖清理时报告当前依赖树仍有安全告警，本 Gate 未执行破坏性 `npm audit fix --force` 或夹带依赖升级。

## 7. 未完成

- 旧 view、serializer、service、command 和 dashboard service 仍存在于后端源码，属于 Gate A3；
- model、migration 和数据库 schema 未改变；
- 正式 DataAsset API、普通用户前端和 Token 方案仍属于后续阶段。
