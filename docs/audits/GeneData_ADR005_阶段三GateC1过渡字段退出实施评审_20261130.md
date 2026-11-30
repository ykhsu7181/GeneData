---
title: GeneData ADR-005 第三阶段 Gate C1 过渡字段退出实施评审
status: reference
owner: 徐杨珂
last_reviewed: 2026-11-30
supersedes: null
---

# GeneData ADR-005 第三阶段 Gate C1 过渡字段退出实施评审

## 1. 结论

C1 已按获批删除卡片完成本地实现。最终独立交付评审未发现阻断项：范围、migration 顺序、停止条件、运行调用面、测试覆盖和恢复边界均符合删除卡片，可以独立提交并推送。当前结论不表示开发或生产数据库已执行 migration，也不表示生产部署完成。

## 2. 实施范围

| 对象 | 结果 |
| --- | --- |
| `AnnotationFeatureIndex.annotation` | 删除；`annotation_asset` 改为必填，Feature Index 和 Feature 保留 |
| `DataFile.dataset` | 删除；文件归属继续由 `AssetFileMembership` 表达 |
| DataFile 旧授权/发布字段 | `access_level`、`publication_status`、`published_at`、`published_by` 及对应常量删除；`availability_status` 保留 |
| `Project.owner` | 删除；Project 所有者继续由 `ProjectMembership(role=owner)` 表达 |
| 活动索引 service | 删除写入 `annotation=None` 的过渡参数，只使用 `annotation_asset` |
| migration | 新增 `0033_phase3_c1_remove_transitional_fields`，未修改历史 migration |

## 3. migration 安全边界

`0033` 首先统计 `annotation_asset_id IS NULL` 的索引记录。只要存在一条旧目标记录，就在删除 constraint 和字段之前失败并报告数量；migration 不猜测目标、不回填、不删除该记录。新仓空库完整 migration 链可正常通过。

DataFile 和 Project 的旧字段属于已批准退出的旧事实，不执行旧生产数据迁移。已应用后的字段值不能由反向 migration 自动恢复，恢复必须依靠经验证备份或新的前向恢复 migration。

## 4. 测试证据

| 检查 | 结果 |
| --- | --- |
| `python manage.py check` | 通过，0 issue |
| `python manage.py makemigrations --check --dry-run files` | 通过，无漂移 |
| C1 定向测试 | 42 项通过，1 项既有条件跳过 |
| `python manage.py test files --noinput` | 240 项通过，1 项既有条件跳过 |
| `python manage.py sqlmigrate files 0033` | 成功生成预期的 constraint、外键和字段删除 SQL；未执行 SQL |
| production deploy check | 使用本地占位环境变量运行并通过 ERROR 门槛；保留 2 条既有 HSTS/SSL warning |
| `git diff --check` | 通过 |

第一次全量测试发现资产索引 service 仍传入 `annotation=None`，导致 3 项错误；该过渡参数和不再需要的通用参数已删除。第二次全量测试仅剩一个旧 `annotation_id` 断言，删除后最终全量测试通过。没有通过弱化核心行为或跳过测试来隐藏错误。

## 5. 保留与未完成

- `DataFile`、物理文件事实、`availability_status`、AssetFileMembership、DataAsset 发布状态、ProjectMembership 和 Annotation Feature 能力均保留；
- Dataset、FileRelation、固定专业关系、旧专业实体和 DataAccessToken 仍存在，分别等待 C2-C4 审批；
- 历史 migration 未修改；
- 没有访问或修改生产数据库和生产文件系统；
- 当前没有执行开发数据库 migration；
- 尚未独立提交、推送或运行远程 CI；
- 工作区中的用户文档、实验材料、生产清单和临时目录不属于 C1，必须继续排除。

## 6. 最终交付评审

| 评审项 | 结论 |
| --- | --- |
| 范围 | 仅 C1 字段、唯一活动索引 service、对应测试和治理文档；无 API、前端、依赖或配置夹带 |
| migration 顺序 | 先执行旧索引目标停止检查，再移除二选一约束和旧外键，收紧 `annotation_asset`，最后删除其余过渡字段 |
| 数据安全 | 发现旧 Annotation-only 索引时在破坏性操作前失败；没有隐式回填、猜测或生产数据访问 |
| 唯一事实来源 | 文件归属、授权、项目所有者和注释索引分别只保留新仓结构，不新增 fallback 或双写 |
| 历史保留 | `0001` 至 `0032` 未改写；历史文档和 migration 中的旧名称不视为活动调用 |
| 测试 | 模型字段退出、migration 停止条件、资产索引、授权、ProjectMembership 和完整 `files` 流程均有证据 |
| 提交边界 | 只允许显式暂存本文列出的 C1 文件；用户文档和所有临时/数据目录继续排除 |

最终判断：**通过，可以独立提交、推送并运行远程 CI。**
