---
title: GeneData ADR-005 第四阶段 Gate B 总体补测复评与收口记录
status: reference
owner: 徐杨珂
last_reviewed: 2026-12-22
supersedes: null
---

# Gate B 总体补测复评与收口记录

## 结论

Gate B 四批共 31 个 `/gd/api/catalog/` 端点已实现。最后一批代码由 commit `86907a8b77fa874f6fc3cd4ffa5b717f81ce6eff` 独立提交推送，普通 CI #67（run `50986320579`）成功。总体评审指出的 contributor、停用用户在文件、JBrowse 和审核队列新端点的直接权限测试缺口已补齐，**本地补测与总体复评通过**。

截至本记录撰写时，本次增量测试、机器契约状态及治理文档仍在工作区，尚未提交、推送或运行远程 CI；因此这里记录的是 Gate B **本地评审收口**，不是增量交付与 CI 收口，也不是第四阶段整体完成。后续交付状态应另行记录；Gate C 仍需用户单独批准。

## 补测与复核

- 在现有第四批 API 测试中加入同项目 contributor、停用用户。已发布的 internal 参考资产：contributor 可通过受控文件 `GET/HEAD` 和 JBrowse 状态/配置读取；停用用户不能因原有项目成员关系读取文件或推断关联参考资产。
- 审核队列：owner、manager 可读取各自项目的队列；viewer、contributor 不可读取；匿名与停用用户不能取得队列。原有跨项目 404、筛选前授权和最近提交事件断言保留。
- 机器契约状态改为 `gate-b-all-endpoints-implemented`，只表达端点实现事实，避免把提交、CI 与数据库验收混入状态值。未更改端点清单、授权实现、业务 service 或公开响应。
- 复核四批交付边界，未发现本次引入旧结构 fallback、平行 service、model、migration、前端或配置变更。

## 验证与后续边界

- 本地 Python 3.13、隔离 MySQL 测试库：第四批 API 测试 6 项通过；`python manage.py test files --noinput` 共 317 项，`OK (skipped=1)`。
- `python manage.py check` 通过；`python manage.py makemigrations --check --dry-run files` 报告 `No changes detected in app 'files'`。仍有既有 `DataFile.file_path mysql.W003` 警告。
- 本次增量文件需精确暂存、独立提交推送，再以新 commit 运行普通 CI；当前不能将 CI #67 归作新增测试的远程验证。
- 真实反向代理的内部头隐藏、HEAD、Range/206、内部 location 和受控文件交付，开发/生产数据库 migration、真实数据验收及生产部署均未由本次验证。Gate C 前端与 G7 未获批准。
