---
title: GeneData ADR-005 第三阶段 Gate A1 后端旧路由清理评审
status: reference
owner: 徐杨珂
last_reviewed: 2026-11-30
supersedes: null
---

# GeneData ADR-005 第三阶段 Gate A1 后端旧路由清理评审

## 1. 评审结论

Gate A1 已通过本地独立评审。旧后端业务路由已从活动 URL 链移除，保留能力没有退回旧 `Dataset`、`FileRelation` 或旧专业实体路径。本次没有修改 model、migration 或数据库 schema，也没有连接生产环境。

当前只允许进入 Gate A2 前端旧入口清理。A2、A3 完成前，本次 A1 代码不得单独部署生产；本评审不授权 Gate B、删除 migration、生产部署或真实数据操作。

## 2. 已移除的活动入口

- `/gd/api/v1/**` 旧 Dataset、文件、Accession、sequence 和旧 Token 契约；
- Accession、Assembly、旧 data overview/genome/raw/transcriptome/annotation 查询；
- 旧 DataFile detail/download 和 manual download；
- 旧自定义后台创建、更新、删除和上传入口；
- 旧 Assembly/Annotation JBrowse status/config/location；
- 已注销旧业务对象的 Django admin 注册。

旧 URL 没有被静默改成新语义，也没有新增无期限兼容路由。

## 3. 明确保留的入口

- DataAsset JBrowse `browser-assets/<file_id>/` 受控交付；
- 当前 CodonW 任务接口；
- Django admin 应用壳；
- GenomeFile 独立 410 archive 边界。

为避免混合模块误删，新仓 browser-asset 已从旧 `jbrowse_api_views.py` 拆入 `jbrowse_asset_api_views.py`。旧 JBrowse view 代码暂留待 Gate A3 与相关 service 一并处置，但已经没有活动 URL。

## 4. 测试处置

只验证已退役 HTTP 契约的测试已经删除；model、service、command 和 GenomeFile 归档测试继续保留。新增 Gate A1 路由回归测试，明确断言：

- 代表性旧 URL 无法解析；
- DataAsset JBrowse、CodonW 和 GenomeFile archive 仍可解析；
- 旧 Accession 不再注册到 Django admin。

这不是通过弱化 CI 或无条件 skip 取得的结果。完整 `files` 测试套件仍执行并通过。

## 5. 验证结果

在本地开发数据库执行：

| 检查 | 结果 |
| --- | --- |
| `python manage.py check` | 通过，0 个问题 |
| `python manage.py makemigrations --check --dry-run files` | 通过，无 migration 变化 |
| `python manage.py test files --noinput --verbosity 0` | 通过，458 项；跳过 2 项 |
| `git diff --check` | 通过；仅报告工作区换行符提示，无 whitespace error |

未运行远程 CI；本次尚未提交或推送。A2 复核发现原 warehouse dashboard 仍直接查询旧专业实体，因此已补充注销该路由并更新 A1 回归断言；这项纠正不改变 schema。

## 6. 未完成与风险

- 前端仍有指向旧接口的路由、组件和 API 调用，属于 Gate A2；
- 旧 service、command、serializer 和未注册 view 仍存在，属于 Gate A3；
- 旧 model 和表仍完整存在，尚未进入 Gate B 删除卡片评审；
- 阶段四正式 DataAsset API/前端和新 Token 方案尚未完成；
- A1 与当前旧前端组合属于受控开发间隔，不能作为生产发布版本。

## 7. 下一步

进入 Gate A2，先重新扫描 `vue_project` 的路由、导航、页面、API client 和测试，形成明确删除/保留清单，再移除旧入口。A2 不创建临时 DataAsset 页面，也不扩大到 A3 或 schema 删除。
