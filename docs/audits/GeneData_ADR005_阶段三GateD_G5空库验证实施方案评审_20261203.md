---
title: GeneData ADR-005 第三阶段 Gate D / G5 空库验证实施方案评审
status: reference
owner: 徐杨珂
last_reviewed: 2026-12-03
supersedes: null
---

# GeneData ADR-005 第三阶段 Gate D / G5 空库验证实施方案评审

## 1. 评审结论

修订后的 Gate D/G5 方案通过实施前技术评审，可以提交用户审批；当前仍**不允许执行**。

方案选择现有 `ci.yml` 中默认关闭的手动 G5 job + 一次性 MySQL 8.0 service，能够避免连接开发库、旧业务库或生产数据库，也比在当前 Windows 主机复用现有 MySQL 服务更容易复现和审计。方案没有把现有 CI 成功误写成 G5 已完成，并明确 Gate D 只验证 schema/migration，最小业务流程留给 Gate E/G6。

## 2. 评审范围

本次评审检查：

- 空库实例是否真正隔离；
- source commit、Python 和 MySQL 版本是否固定；
- migration 是否从零完整前滚；
- 退出表、保留表和退出字段是否有明确断言；
- 非空守卫是否有真实 MySQL 负向证据；
- MySQL DDL 失败后的处理是否安全；
- artifact 是否可能泄露凭据或真实数据；
- Gate D 是否越界进入 Gate E、生产部署或真实数据导入。

## 3. 发现的问题及修订

### 3.1 本机环境不适合作为首选隔离实例

本机没有 Docker，虽然存在 MySQL 8.0.45 二进制，但复用现有服务容易把开发库和 G5 混淆；本机 Python 3.11 也未安装项目依赖。方案已改为在现有 `ci.yml` 中增加默认关闭的 G5 job，并使用一次性 MySQL service，不要求安装本地软件。

### 3.2 现有 CI 证据不足

现有 CI 已在 MySQL 8.0 上运行完整测试，但没有显式迁移正式空库、导出最终 schema、验证 guard 失败状态或生成证据包。方案在现有 `workflow_dispatch` 中增加默认关闭的 G5 job，而不是把普通 CI 成功直接当作 Gate D 通过。

### 3.3 新工作流在功能分支无法可靠首次触发

初稿计划新建独立 G5 工作流，但 [GitHub 官方事件文档](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#workflow_dispatch) 和 [手动运行文档](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow) 明确说明，`workflow_dispatch` 要求工作流文件存在于默认分支。新文件尚未进入默认分支，因此初稿无法保证从当前功能分支首次运行。方案已修订为扩展默认分支已注册的 `ci.yml`，用 `run_g5=false` 默认值和 job 条件保持普通 CI 行为不变，并用独立 concurrency mode 防止 G5 与普通 CI 互相取消。

### 3.4 分支可能在审批后继续移动

如果只选择分支运行，证据对应的代码可能漂移。方案增加必填 `expected_commit` 并在执行前进行完全一致校验，不一致立即停止。

### 3.5 MySQL DDL 不能依赖事务回滚

方案不在失败实例上继续修补，而是保存证据后销毁整个一次性 service。C4 guard 还使用第二逻辑数据库做真实非空失败验证，确认 `0036` 未登记且旧表和测试记录仍在。

### 3.6 证据包可能泄露敏感信息

方案限制为 CI 专用临时凭据和合成记录，要求上传前扫描，不允许数据库密码、token、生产主机、真实路径和真实业务数据进入 artifact；仓库只保留脱敏摘要、校验值和运行链接。

### 3.7 范围可能扩大到业务流程或生产

方案明确 Gate D 只验证 schema/migration，Gate E/G6 才验证测试用户和最小业务流程；任何开发/生产 migration、生产部署、旧数据导入均不在范围内。

## 4. 仍需在实施时确认的非阻断项

1. D0 必须把 MySQL 镜像从浮动 `8.0` 固定到可解析的精确 tag 或 digest，不使用 `latest`；
2. 实施评审需逐项检查 workflow 不会回显凭据；
3. `files_genomefile` 的最终实际表名必须由历史 migration 和空库 schema 双重确认；若名称不同，应修正断言而不是放宽为模糊匹配；
4. GitHub artifact 的保留期应采用项目可接受的短周期，并在运行记录中注明；
5. C2/C3 的真实 MySQL 负向注入不属于本次批准范围，继续由现有 guard 单元测试和空库前滚证明；如需增加，必须另行评审。
6. `ci.yml` 修改必须证明普通 workflow_dispatch、push 和 pull request 的现有 Django/前端 job 行为未改变，且 G5 与 standard 使用不同 concurrency key。

上述事项都有明确 D0 或实施评审停止条件，不阻碍方案进入审批。

## 5. 验收判断

方案满足以下关键边界：

- 新的一次性 MySQL 8.0 环境；
- 固定 commit，禁止分支漂移；
- 只使用合成测试数据；
- 不修改历史 migration；
- 不连接开发或生产数据库；
- 空库成功路径和 C4 守卫失败路径均有证据；
- 失败后销毁实例重来，不在半成品 schema 上继续操作；
- 证据、代码交付和数据库/生产操作继续分 Gate。

## 6. 当前状态

**评审结论：通过。建议下一步申请正式批准 Gate D0 和 G5 工作流实现；批准不应自动包含触发工作流。工作流代码完成并独立评审后，再单独批准首次 G5 运行。**
