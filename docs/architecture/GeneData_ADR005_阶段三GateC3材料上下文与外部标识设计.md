---
title: GeneData ADR-005 第三阶段 Gate C3 材料上下文与外部标识设计
status: active
owner: 徐杨珂
last_reviewed: 2026-12-01
supersedes: null
---

# GeneData ADR-005 第三阶段 Gate C3 材料上下文与外部标识设计

## 1. 目的与边界

本文补齐 Gate C3 删除旧 `Accession`、`AccessionExternalMapping`、`Sample`、`Assembly` 和 `Annotation` 前缺失的目标语义，重点回答：

1. 品系、种质、菌株、细胞系等可复用科研材料放在哪里；
2. 物种和分类信息如何表达；
3. SRA Study、Sample、Experiment、Run 等外部编号分别属于哪个对象；
4. 原 `Sample -> Accession`、`Assembly -> Accession` 关系如何表达。

本文已于 2026-12-01 获批实施 Registry/Profile 前置能力。批准范围包括通用 Namespace 资产 Profile 约束、Registry 配置及测试；不批准删除旧 model、创建删除 migration、修改 API/前端、操作数据库或部署生产。C3 旧模型删除仍须单独批准。

## 2. 核心决定

### 2.1 新增 `material/basic_material` Context Profile

科研材料使用现有 `ContextEntity`，不新增 `Material` 表。首个 Profile 为：

```text
context_type_key: material
profile_key: basic_material
profile_family: material
schema_version: 1.0.0
```

它表示可被多个样本、资产或实验重复引用的生物材料，例如 accession、cultivar、strain、isolate、line、stock、clone 和 cell line。它不表示文件、数据资产、实验运行或普通文字标签。

固定核心字段继续由 `ContextEntity` 提供：`context_code`、`name`、`project`、`status`、版本、描述、创建者和时间。材料特有事实进入受版本化 JSON Schema 严格约束的 metadata。

### 2.2 建议 metadata 契约

建议 `material/basic_material@1.0.0` 使用以下字段：

| 字段 | 必填 | 含义 |
| --- | --- | --- |
| `material_type` | 是 | `accession`、`cultivar`、`strain`、`isolate`、`line`、`stock`、`clone`、`cell_line` 或 `other` |
| `taxon` | 否 | 物种/分类快照，结构见下文 |
| `subpopulation` | 否 | 亚群体或群体分类 |
| `stock_label` | 否 | 人可读材料标签；不是外部唯一标识 |
| `origin` | 否 | 来源国家、地区和可选坐标 |

建议的完整 JSON Schema 为：

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "properties": {
    "material_type": {
      "type": "string",
      "enum": [
        "accession", "cultivar", "strain", "isolate", "line",
        "stock", "clone", "cell_line", "other"
      ]
    },
    "taxon": {
      "type": "object",
      "properties": {
        "scientific_name": {"type": "string", "minLength": 1},
        "authority": {"type": "string", "enum": ["ncbi_taxonomy"]},
        "identifier": {"type": "string", "pattern": "^[1-9][0-9]*$"}
      },
      "required": ["scientific_name"],
      "dependentRequired": {
        "authority": ["identifier"],
        "identifier": ["authority"]
      },
      "additionalProperties": false
    },
    "subpopulation": {"type": "string", "minLength": 1},
    "stock_label": {"type": "string", "minLength": 1},
    "origin": {
      "type": "object",
      "properties": {
        "country_code": {"type": "string", "pattern": "^[A-Z]{2}$"},
        "region": {"type": "string", "minLength": 1},
        "latitude": {"type": "number", "minimum": -90, "maximum": 90},
        "longitude": {"type": "number", "minimum": -180, "maximum": 180}
      },
      "dependentRequired": {
        "latitude": ["longitude"],
        "longitude": ["latitude"]
      },
      "additionalProperties": false
    }
  },
  "required": ["material_type"],
  "additionalProperties": false
}
```

其中 `taxon` 为严格对象：

```yaml
taxon:
  scientific_name: Oryza sativa
  authority: ncbi_taxonomy       # 可选；与 identifier 成对出现
  identifier: "4530"             # 可选；字符串保存，禁止小数和前导符号
```

`origin` 为严格对象：

```yaml
origin:
  country_code: CN               # ISO 3166-1 alpha-2
  region: Hainan
  latitude: 19.2                 # -90 到 90
  longitude: 109.7               # -180 到 180
```

规则：

- `additionalProperties` 必须为 `false`；
- `material_type` 必填，其他字段可选，以兼容分类暂不明确的材料；
- `taxon.authority` 和 `taxon.identifier` 必须同时出现或同时缺失；
- 经纬度必须成对出现并校验范围；
- `description` 使用 ContextEntity 固定字段，不在 metadata 重复；
- `public_metadata_fields` 首版只公开 `material_type` 和 `taxon`；精确坐标、地区、亚群体和内部标签默认不公开；
- 稳定的外部材料编号不能放入 `stock_label`，必须先登记明确 authority 的 Namespace，再建立 `ExternalIdentifier`。

不采用通用 `external_database + identifier` 字段，因为它无法保证格式、规范化、唯一性和解析地址，也会重新产生旧 `AccessionExternalMapping` 的混合语义。

## 3. 物种信息归属

### 3.1 第一阶段：Profile 中保存分类快照

第一阶段将材料的分类事实放在 `material/basic_material.metadata.taxon`：

- `scientific_name` 用于显示和检索；
- 可选的 `authority + identifier` 用于记录所采用的分类体系和编号；
- 它们随 Profile 版本和 digest 固化，属于该材料记录在创建时采用的分类快照。

NCBI Taxonomy ID **不作为 material 的 `ExternalIdentifier`**。当前 `ExternalIdentifier(namespace_key, normalized_value)` 全局唯一；同一 Taxonomy ID 会被许多材料共享，直接挂到每个 material 会发生唯一性冲突，而且该编号识别的是 taxon，不是材料本身。

### 3.2 暂不建立共享 Taxon 实体

当前 `ContextRelation` 强制两端属于同一 Project，`ContextEntity` 也没有公共发布语义，因此现在建立一个跨 Project 共享的 Taxon Context 会产生所有权和授权问题。

若以后出现统一分类目录、同义名治理、分类树查询或跨 Project 共享需求，应通过独立 ADR 设计只读 Reference Catalog。届时可把材料 Profile 升级为新版本并迁移到受控 taxon 引用；本阶段不新增 `Taxon` 表，也不使用字符串外键或 `GenericForeignKey`。

旧 `Species` 不再作为新仓材料或资产的新写入事实来源。它不在当前 C3 删除范围内，继续作为无活动调用的遗留结构保留；是否删除应使用独立删除卡片，不得夹带进本方案。

## 4. 材料与 Sample、Reference Genome 的关系

### 4.1 Sample 到 Material

保留 Relation Registry 中已有的 `collected_from` 关系语义，新增 `sample/basic_sample@2.0.0`，不修改已被引用的 `1.0.0`：

```yaml
outgoing_relations:
  collected_from:
    allowed_target_profiles:
      - subject/basic_subject
      - material/basic_material
    min: 0
    max: null
```

这样可以表达：

```text
Sample Context --collected_from--> Material Context
```

允许多个来源，以支持混样；不把旧 `Sample.accession_id` 的单一外键限制固化进新仓。旧 Sample Profile 版本继续用于解释历史契约，新建记录默认选用 2.0.0。

### 4.2 Reference Genome 到 Material

新增 Relation Registry key `about_material@1.0.0`：

```yaml
source_kind: data_asset
target_kind: context
directed: true
self_link: forbidden
acyclic: false
cross_project_policy: same_project
same_profile_family: false
outgoing_max: null
incoming_max: null
```

新增 `sequence/reference_genome@4.0.0`，保留旧版本，并加入：

```yaml
context_link_rules:
  about_material:
    allowed_target_profiles:
      - material/basic_material
    min: 0
    max: 1
```

它替代原 `Assembly -> Accession` 的业务含义：

```text
Reference Genome DataAsset --about_material--> Material Context
```

Annotation 不重复关联材料，而是通过 `uses_reference` 指向 Reference Genome，从而沿资产关系获得参考对象。原始测序资产通过 `source_sample` 指向 Sample，再通过 `collected_from` 找到 Material。

上述关系第一阶段均保持同 Project，不能利用材料关系绕过跨 Project 授权。

## 5. 外部编号分层

外部编号必须识别它实际命名的对象，不按“都来自 NCBI”混放到同一实体。

| 编号类型 | 示例前缀 | GeneData 目标 | Registry 处理 |
| --- | --- | --- | --- |
| BioProject | `PRJNA/PRJEB/PRJDB` | `Project` | 现有 `bioproject` 保留 |
| SRA Study | `SRP/ERP/DRP` | `Project` | 新增 `sra_study@1.0.0` |
| BioSample | `SAMN/SAME/SAMD` | `ContextEntity(sample)` | 现有 `biosample` 保留 |
| SRA Sample | `SRS/ERS/DRS` | `ContextEntity(sample)` | 新增 `sra_sample@1.0.0` |
| SRA Experiment | `SRX/ERX/DRX` | `ContextEntity(experiment)` | 新增 `sra_experiment@1.0.0` |
| SRA Run | `SRR/ERR/DRR` | 原始测序 `DataAsset` | 保留 v1；新增受 Profile 约束的 `sra_run@2.0.0` |
| Assembly accession | `GCA_/GCF_` | Reference Genome `DataAsset` | 保留 v1；新增受 Profile 约束的 `assembly_accession@2.0.0` |

建议新增 Namespace 声明：

```yaml
sra_study:
  pattern: '^(SRP|ERP|DRP)\d+$'
  normalization: strip_uppercase
  allowed_target_kinds: [project]

sra_sample:
  pattern: '^(SRS|ERS|DRS)\d+$'
  normalization: strip_uppercase
  allowed_target_kinds: [context]
  allowed_context_types: [sample]

sra_experiment:
  pattern: '^(SRX|ERX|DRX)\d+$'
  normalization: strip_uppercase
  allowed_target_kinds: [context]
  allowed_context_types: [experiment]

sra_run@2.0.0:
  allowed_target_kinds: [data_asset]
  allowed_asset_profiles: [sequence/raw_read_collection]

assembly_accession@2.0.0:
  allowed_target_kinds: [data_asset]
  allowed_asset_profiles: [sequence/reference_genome]
```

SRA Experiment 描述 sample、library、strategy、layout 和 instrument 的组合，因此归属 Experiment Context；SRA Run 对应实际测序数据，因此归属原始测序 DataAsset。一个 Experiment 可以关联一个或多个 Run DataAsset；DataAsset 继续通过 `produced_by_experiment` 指向 Experiment Context。

FASTQ URL 不是外部编号。导入后的物理文件、大小和校验值由 `DataFile` 保存，资产成员角色由 `AssetFileMembership` 保存；来源 URL 若需要长期追溯，应在后续导入/血缘设计中作为来源证据处理，不能塞入 ExternalIdentifier。

## 6. Registry 版本策略

实施时必须：

1. 保留已有 Context、Asset、Relation 和 Namespace 条目及历史版本；
2. 新增 `material/basic_material@1.0.0`；
3. 新增 `sample/basic_sample@2.0.0`，并把 current version 指向 2.0.0；
4. 新增 `about_material@1.0.0`；
5. 新增 `sequence/reference_genome@4.0.0`，并把 current version 指向 4.0.0；
6. 新增 `sra_study`、`sra_sample`、`sra_experiment` 三个 Namespace；
7. 给 Namespace Registry 增加可选、通用的 `allowed_asset_profiles` 声明；它只限制 `data_asset` 目标，引用必须是已登记的 `data_type/profile`；
8. 保留 `sra_run@1.0.0` 和 `assembly_accession@1.0.0` 及原 digest，新增受 Profile 约束的 2.0.0 并切换 current version；
9. 不原地修改任何已存在条目的 schema、version 或 digest；
10. 不新增动态代码、通用外部数据库字段、material 专用 service 或自由 metadata。

实施前核对发现，仅靠 `allowed_target_kinds: [data_asset]` 不能区分原始测序资产与参考基因组资产。用户已单独批准增加通用 `allowed_asset_profiles` 能力。该扩展属于 Namespace Registry 的通用合同，不含任何 material、SRA 或 assembly 专用分支；已有未声明该字段的历史 Namespace 合同继续按原序列化内容计算 digest。

## 7. 实施验收标准

后续实施至少验证：

- Registry 能同时解析历史版本和新 current version；
- material 合法 metadata 可创建，未知字段、非法枚举、单边 taxonomy authority/id、单边坐标和越界坐标均被拒绝；
- `sample -> collected_from -> material` 合法，错误目标 Profile、跨 Project 和超出基数被拒绝；
- Reference Genome 可使用 `about_material`，Annotation 仍通过 `uses_reference` 访问 Reference Genome；
- SRA Study/Sample/Experiment/Run 只能绑定到规定目标类型，格式和大小写规范化正确；
- 同一 Namespace/value 仍保持全局唯一；
- 权限、状态机、审计、内部查询和批量导入不被绕过；
- 完整 Django check、migration 漂移检查、相关定向测试和 `files` 全量测试通过。

Registry 前置能力通过独立交付评审、提交、推送和远程 CI 后，才能重新申请 C3 旧专业实体删除。

## 8. 参考依据

- [NCBI SRA Metadata and Submission Overview](https://www.ncbi.nlm.nih.gov/sra/docs/submitmeta/)：Study、Sample、Experiment、Run 的层级与语义；
- [NCBI Search in SRA Entrez](https://www.ncbi.nlm.nih.gov/sra/docs/srasearch/)：SRP/ERP/DRP、SRS/ERS/DRS、SRX/ERX/DRX、SRR/ERR/DRR 前缀；
- [NCBI Genome assembly versioning and status](https://www.ncbi.nlm.nih.gov/datasets/docs/v2/data-processing/policies-annotation/genome-processing/version-status/)：GCA/GCF assembly accession 及版本语义。

## 9. 当前状态

本文已完成设计和独立技术评审，但仍为 `draft`。它不授权修改 Registry 或实施 C3 删除。下一步需要用户明确批准“实施 C3 Registry 前置能力”，并在实现后再次独立评审。
