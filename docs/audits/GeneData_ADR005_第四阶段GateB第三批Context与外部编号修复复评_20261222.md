---
title: GeneData ADR-005 第四阶段 Gate B 第三批 Context 与外部编号修复复评
status: reference
owner: 徐杨珂
last_reviewed: 2026-12-22
supersedes: null
---

# Gate B 第三批修复复评

## 结论

**本地独立交付复评通过，可以申请精确暂存与提交。** 首次[独立评审](GeneData_ADR005_第四阶段GateB第三批Context与外部编号独立交付评审_20261222.md)发现的两项摘要错配窗口已修复，新增确定性交错测试覆盖了写入竞争和过期摘要返回 409。结论仅限当前工作区代码与隔离测试数据库；本批尚未提交、推送或运行远程 CI，更不代表开发或生产数据库迁移与上线完成。

## 阻断项处置

1. Context 详情原先可能返回旧关系与新摘要。现在详情先查可见对象定位 Project，在事务中取得与写入服务相同的 Project 行锁，等待后重新验证可见性，再投影关系、外部编号和摘要。读写竞争时，详情只能返回锁保护下的同一版本。
2. Context PATCH 原先可能在事务外取得后续写入的摘要。现在 `update_context_draft()` 在写入事务内计算本次 `after` 快照摘要，与更新对象一并返回；API 只转交该值，不再重新查询。后续写入会使该响应摘要过期，下一次草稿更新返回 409。

两个测试使用独立线程与事件固定交错顺序：一项使详情读取和关系写入争同一 Project 锁，断言旧页面摘要无法覆盖新关系；另一项在第一次 PATCH 服务提交后、响应形成前安排第二次关系写入，断言前一次响应摘要不属于后一次写入，随后旧摘要 PATCH 返回 `content_conflict`。测试在 Django 创建并销毁的隔离本地 MySQL 测试库运行，未访问业务或生产数据库。

## 复评检查

- 复查 owning Context 与 ExternalIdentifier 写入服务：均使用 Project 写锁；详情复用同一锁并在等待后重新授权。API 未新增直接 ORM 写入口。
- `update_context_draft()` 的返回类型由 Context model 调整为含对象与本次摘要的不可变结果；仓库内调用已检查，API 使用结果摘要，其他调用不依赖原返回类型。
- 本地 MySQL 针对性测试（两项交错测试及第三批 API）：19 项通过。
- 本地 MySQL `python manage.py test files --noinput`：311 项，`OK (skipped=1)`；存在既有 `files.DataFile.file_path mysql.W003` 警告，未通过更改设置或跳过测试规避。
- SQLite 测试设置下 `python manage.py check`：无问题；`python manage.py makemigrations --check --dry-run files`：无模型变化。
- 本批跟踪文件 `git diff --check`：通过。机器契约仍为 27/31 个端点；未扩大接口范围。

## 边界与遗留

本次修复没有新增或修改 model、migration、依赖、前端、路由、生产配置；第三批原有 8 个后端接口范围不变。未运行远程 CI、G5/G6/G7、前端检查或生产部署检查（本批没有前端或生产设置变更）。未执行开发或生产 migration、数据导入、部署和真实数据验收；生产回滚仍须单独规划和批准。既有 archive/410 兼容路由不在本批范围，未增加新的 fallback、双读双写或待删除实现。

工作区既有阶段三文档、`开发环境启动流程.md`、实验记录、临时目录、`derived_data`、`manual_files_quarantine`、`release_packages` 等不属于本批，均排除。下一步需由用户单独要求精确暂存、复核、独立提交推送，再运行普通 CI。
