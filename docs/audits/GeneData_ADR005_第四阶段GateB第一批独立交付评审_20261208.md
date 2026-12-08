---
title: GeneData ADR-005 第四阶段 Gate B 第一批独立交付评审
status: reference
owner: 徐杨珂
last_reviewed: 2026-12-08
supersedes: null
---

# GeneData ADR-005 第四阶段 Gate B 第一批独立交付评审

## 1. 评审范围

本次只评审 Gate B 第一批 Session、Registry 和 Project API：

- `/gd/api/catalog/` 下 Session 3 项、Registry 4 项、Project 8 项，共 15 个端点；
- Session/CSRF、登录限流、统一错误响应和安全字段投影；
- 新增唯一的 `project_query_service`，并复用既有 `project_service` 与 Registry service；
- Gate A 机器契约、契约测试和活动状态同步。

不评审也不授权 Asset、Context/Identifier、文件/JBrowse/Review API、Gate C 前端、model、migration、数据库操作、生产部署、提交、推送或远程 CI。

## 2. 独立检查结论

结论：**通过本地独立交付评审，可以作为 Gate B 第一批独立提交候选；Gate B 整体尚未完成。**

确认事项：

1. 15 个端点均位于唯一前缀 `/gd/api/catalog/`，其余 16 个契约端点仍未注册；
2. Session 登录成功轮换会话，登录和所有不安全方法校验 CSRF；登录限流按请求来源生效，不因已登录状态绕过；
3. 受保护端点使用 Session authentication、`IsAuthenticated` 和活动用户复核；非成员 Project 与不存在 Project 使用相同 404；
4. Registry 只投影当前、未弃用的声明式安全字段，不返回路径、标准化外部编号、schema digest、密码、token 或 secret；
5. Project 读取只经 `project_query_service` 按成员资格过滤；写入继续调用既有 `project_service`，保留事务、最后 owner、owner/manager 原因和审计规则；
6. 成员并发变化映射为安全的 409，不返回 ORM 异常文本；
7. 不提供用户目录或模糊搜索，新增成员只按精确 username 解析，并统一隐藏不存在与停用用户；
8. 未恢复 Dataset、FileRelation、旧专业实体、GenomeFile、旧 URL 或 fallback；未新增 model、migration 或第二套事实来源。

评审中已修复两项问题：登录端点由仅匿名限流改为所有登录请求统一按来源限流；成员并发删除导致的潜在未处理异常改为 `state_conflict`，并补充回归测试。

## 3. 验证结果

已执行并通过：

- `python manage.py check`：0 个问题；
- `python manage.py makemigrations --check --dry-run files`：无 migration 漂移；
- `python manage.py test files --noinput`：283 项通过，1 项既有跳过；
- `python manage.py check --deploy --fail-level ERROR --settings=filemanager.settings_production`：使用仅用于检查的临时占位环境变量后通过 ERROR 门槛。

生产设置检查首次因本机没有 `DJANGO_SECRET_KEY` 而安全失败；补充非生产占位值后重跑成功。重跑保留 3 条警告：HSTS 未启用、SSL redirect 未启用、检查用占位密钥强度不足。没有读取真实生产密钥，没有连接或修改生产数据库。

## 4. 当前状态与下一步

- Gate B 第一批：本地实现、独立评审和完整后端回归完成；尚未提交、推送或运行远程 CI；
- Gate B 其余批次：未实施；
- Gate C：未批准、未实施；
- model、migration、开发/生产数据库、真实文件和生产：均未修改或执行。

下一步应先由用户决定是否仅暂存本批代码、测试和治理文档，独立提交、推送并运行普通 CI；在该交付闭环完成前，不把第一批描述为远程 CI 完成，也不自动进入下一批。
