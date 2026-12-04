---
title: GeneData ADR-005 第三阶段 Gate E / G6 E1 独立交付评审
status: reference
owner: 徐杨珂
last_reviewed: 2026-12-04
supersedes: null
---

# GeneData ADR-005 第三阶段 Gate E / G6 E1 独立交付评审

## 1. 评审范围

本次只评审用户单独批准的 E1“端到端测试与 CI 工作流实现”，范围包括：

- `.github/workflows/ci.yml` 中默认关闭、与 G5 互斥的 G6 手动 job；
- `files.tests` 下的 G6 测试专用证据 recorder 和 SQL 表名提取器；
- G6 固定合成流程回归测试；
- E0 契约、Gate E/G6 方案和活动文档中的 E1 状态更新。

本次未修改业务 model、service、API、前端、Registry/Profile 或 migration；未执行开发或生产 migration，未运行首次 G6，未提交、推送或部署。

## 2. 独立评审结论

**通过，无阻断项。**

E1 实现遵守 E0 契约边界：测试只编排现有写入、生命周期、授权、查询、JBrowse 和文件交付入口；DataFile 摘要由既有批量导入入口登记，可用状态由完整性 service 转换；证据 recorder 位于测试目录且不写业务对象。G6 CI 默认关闭，G5/G6 同时为真时公共预检失败，两个专用 job 的条件均禁止启动。

当前只允许精确暂存本次 E1 文件、独立提交并推送，然后运行普通 CI。普通 CI 成功后仍需再次取得人工批准，才能使用固定 commit 首次运行 G6。

## 3. 契约核对

| 核对项 | 结果 | 说明 |
| --- | --- | --- |
| 固定 Registry SHA-256 和版本 | 通过 | 4 个 Registry 文件摘要和 17 个 current 条目在专项测试中固定校验 |
| 固定合成对象和文件 | 通过 | 8 用户、2 Project、3 Context、5 最终 DataAsset、4 DataFile；文件字节数和摘要固定 |
| 导入 dry-run、apply、重复 apply | 通过 | 两个基础批次均验证零副作用、首次创建和重复复用 |
| 晚期冲突整批回滚 | 通过 | 外部编号冲突后 Project、Context、审计和其他业务计数保持不变 |
| 文件完整性 | 通过 | 3 个主文件转为 available；篡改文件转为 quarantined；测试未直接写摘要或状态 |
| 生命周期与权限 | 通过 | 覆盖 activate、submit、return、approve、withdraw、release、archive 及成员增改删 |
| 跨 Project 引用 | 通过 | 仅在参考资产 released + public 后建立 uses_reference |
| 内部查询、JBrowse、文件交付 | 通过 | 使用现有 service；不安装或执行 samtools、bgzip、tabix |
| 旧表运行期零访问 | 通过 | 5 个调用面以精确表标识捕获；14 个退役表交集为空 |
| 证据格式 | 通过 | 固定表头、原子替换、字段/重复键检查、路径归一化、敏感值和编号白名单扫描 |
| 数据库隔离 | 通过 | G6 基础库和 Django 测试库名称固定；拒绝开发、普通 CI 和 G5 库名 |
| G5/G6 互斥 | 通过 | 公共预检和两个专用 job 条件共同约束；concurrency 显式映射 standard/g5/g6/invalid |

## 4. 本地验证证据

2026-12-04 执行：

- `python manage.py check`：通过，无问题；
- `python manage.py makemigrations --check --dry-run files`：通过，无变更；
- `python manage.py test files.tests.regression.test_phase3_gate_e_g6_flow --noinput`：6 个测试通过；
- 使用 `gene_manage_g6_flow` / `test_gene_manage_g6_flow` 白名单和临时证据目录运行专项测试：通过，生成固定结构化证据；
- `python manage.py test files --noinput`：256 个测试通过，1 个既有测试跳过；
- `ci.yml` 使用仓库现有 `js-yaml` 解析：通过，共 5 个 job；
- `git diff --check`：通过，仅报告工作区既有文档的 CRLF 提示，无空白错误。

测试期间 Django/MySQL 报告既有警告：`DataFile.file_path` 是长度大于 255 的唯一 CharField。该警告不是 E1 引入，不影响本次结论，但不能描述为已解决。

## 5. 未执行与后续 Gate

尚未执行：

- E1 精确提交和推送；
- 推送后的普通远程 CI；
- 首次 G6 手动工作流；
- G6 artifact 下载和独立证据复核；
- 开发或生产 migration；
- 生产部署、真实文件或真实数据验收。

建议下一步：仅暂存 E1 相关代码、测试和治理文档，独立提交并推送；普通 CI 成功并单独记录状态后，再申请首次 G6 运行批准。
