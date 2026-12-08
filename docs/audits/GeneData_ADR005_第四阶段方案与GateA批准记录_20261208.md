---
title: GeneData ADR-005 第四阶段方案与 Gate A 批准记录
status: reference
owner: 徐杨珂
last_reviewed: 2026-12-08
supersedes: null
---

# GeneData ADR-005 第四阶段方案与 Gate A 批准记录

## 1. 决策

2026-12-08，用户正式批准以下第四阶段文档：

- [第四阶段正式 API 与前端实施方案](../architecture/GeneData_ADR005_第四阶段正式API与前端实施方案.md)；
- [第四阶段正式 API 与前端页面清单](../architecture/GeneData_ADR005_第四阶段正式API与前端页面清单.md)。

本次决定**只批准进入 Gate A“契约、授权与页面边界固定”**。方案获得批准不等于第四阶段已经实现，也不等于 Gate B、Gate C、数据库或生产操作获得批准。

## 2. Gate A 获准范围

1. 为清单中的端点补充字段级请求、响应和错误示例；
2. 固定 Session、CSRF、匿名读取、错误码、字段投影、分页和审计边界；
3. 形成端点到唯一 service、权限规则和公开字段的处置矩阵；
4. 固定 DataAsset 与 Context 草稿的 `content_digest` 并发契约；
5. 编写 Session/CSRF、匿名投影、敏感字段、旧 URL 不恢复和 service 不绕过的契约测试；
6. 形成前端 route、component 和集中 API client 的复用矩阵；
7. 固定文件摄取、网页上传和机器 Token 不属于本阶段 Gate A 的排除断言；
8. 对 Gate A 交付物进行独立评审并记录测试事实。

## 3. 未获批准范围

- Gate B 正式后端 API，包括正式 view、serializer 和业务路由；
- Gate C 正式前端页面、导航、路由和 G7；
- 新增或修改 model、migration、数据库约束和稳定数据结构；
- 在开发或生产数据库执行 migration、回填或真实数据导入；
- 生产部署、生产配置、真实文件或真实用户操作；
- 网页上传、文件摄取工作流或新的机器 Token 方案；
- 恢复旧 URL、Dataset、FileRelation、旧专业实体或旧 Token 作为活动事实来源。

若 Gate A 发现必须改变稳定数据结构、授权事实或文件摄取边界，应停止实施并重新申请决策，不得扩大范围。

## 4. Gate A 完成标准

Gate A 只有同时满足以下条件才可申请 Gate B：

1. API 与页面清单的首发项均有明确字段契约、权限、投影和唯一 service 去向；
2. 匿名、停用用户、viewer、contributor、manager 和 owner 的边界没有未决语义；
3. 契约测试证明不泄露路径或私有对象，不恢复旧入口，不绕过 service；
4. `content_digest` 并发语义具有确定性测试；
5. 文件摄取和 Token 明确排除；
6. Gate A 独立评审通过；
7. 用户另行明确批准 Gate B。

## 5. 当前状态

- 第四阶段方案：已批准并列入活动文档；
- Gate A：已批准，可以开始；
- Gate B、Gate C：未批准；
- API 与前端页面：尚未实现；
- model、migration、开发/生产数据库、部署：本次均未修改或执行；
- Git 提交与推送：本次批准本身未授权，需另行申请。
