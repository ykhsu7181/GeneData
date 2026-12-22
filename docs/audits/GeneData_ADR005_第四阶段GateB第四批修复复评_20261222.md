---
title: GeneData ADR-005 第四阶段 Gate B 第四批修复复评
status: reference
owner: 徐杨珂
last_reviewed: 2026-12-22
supersedes: null
---

# Gate B 第四批修复复评

## 结论

此前独立交付评审指出 JBrowse 状态和配置会透传内部关联授权失败原因，可能让可见注释资产的读者推断不可见参考资产的关系或权限状态。该问题已在正式 Catalog API 响应边界修复，本次本地复评通过，**可以进入本批代码、测试和治理文档的精确暂存及独立交付**。此结论不表示已提交、推送、运行远程 CI 或完成代理及生产验收。

## 修复与复核

- `status` 和 `config` 均使用同一公开状态投影。关联参考不存在、关系不明确、参考不可见及未知内部错误统一为 `asset_unavailable`；仅允许已授权对象的固定文件就绪状态码对外返回。
- 新增 API 回归：公开注释资产关联跨项目私有参考、没有参考关系，以及同项目 viewer 无权读取私有参考时，两个接口均返回相同的安全状态；原有可就绪、索引阻断与目标资产不可见用例继续通过。
- 文件内容 `GET/HEAD` 仍按资产与文件成员关系授权，错配、缺失及阻断均为 404；审核队列仍先按 owner/manager 项目限定再筛选、计数和分页，`submitted_at` 只取最近一次提交审计事件。
- 未发现新增 model、migration、依赖、前端、生产配置、旧结构调用或平行 service。工作区其他已有文档和本地材料不属于交付范围。

## 验证与未验收项

- 隔离本地 MySQL：本批与 Gate A 契约测试 16 项通过；追加同项目权限用例后，本批 5 项通过。
- 隔离本地 MySQL：追加同项目权限断言后重新运行 `python manage.py test files --noinput`，共 316 项，`OK (skipped=1)`。
- `python manage.py check` 无问题；`python manage.py makemigrations --check --dry-run files` 无变化；本批跟踪文件 `git diff --check` 通过。测试仍显示既有 `DataFile.file_path mysql.W003` 警告。
- 真实反向代理的内部头隐藏、HEAD、Range/206、内部 location 和受控文件交付未验证；远程普通 CI、开发/生产 migration、部署及真实数据验收均未执行。上述事项不能由本次复评替代。
