# 案例数据 Schema（Agent 维护，用户无需手写）

> D073–D074、D111–D112、D127–D128、D091。具体字段可按个案增减；**不要**让用户理解 YAML。  
> 建议路径：工作区 `复核材料/02_过程资料/case.yaml`（或会话约定文件）。

## 交付目录约定（D031）

```text
复核材料/
├── 01_提交材料/     # 复核理由、个人陈述 DOCX/PDF、提交说明、拟上传清单
└── 02_过程资料/     # case.yaml、证据摘录、原始培养方案副本、检索笔记
```

## 事实分层（D074）

| 类型 | 含义 | 写入位置建议 |
|------|------|----------------|
| `fact` | 有原始材料支撑的已核实事实 | `facts[]` 或字段 + `evidence_ids` |
| `user_claim` | 用户口述、尚未核材料 | `claims[]`，`verified: false` |
| `inference` | AI 分析结论（对应强弱、专业建议） | `inferences[]`，不得冒充 fact |
| `missing` | 已知缺口 | `missing[]` |

## 推荐顶层字段

```yaml
schema_version: "2"
degree_level: 硕士          # 本科/学士 | 硕士 | 博士
delivery_status: 草稿       # 草稿 | 待确认 | 已完成 | 部分完成
execution:
  phase: "6_mapping"        # 当前进度简写
  blocked_by: []            # L3/L4 原因
confirmations:
  target:                   # 确认点 A
    confirmed: false
    at: ""
    summary: ""
    fingerprint: ""         # 用户确认时写入 compute_target_fingerprint()
  package_risk:             # 确认点 B
    confirmed: false
    at: ""
    summary: ""
    fingerprint: ""         # 用户确认时写入 compute_package_fingerprint()
risk_flags: []              # 可选；变更会改变 package 指纹
short_program:              # 可选；正式生成时 official_short/early_completion 须有 note
  kind: ""                  # official_short | early_completion | unknown
  note: ""
delivery_manifest: []       # 见下；生成前只查 phase=pre，生成后查 phase=post
output_dirs:
  submit: "复核材料/01_提交材料"
  work: "复核材料/02_过程资料"
# … applicant / request / foreign / domestic / mappings / courses …
evidence: []                # 见下
facts: []
missing: []
```

> 校验 CLI / 测试夹具里的 `purpose` ∈ {data,draft,final} 是**闸门用途**，与业务「申请用途」文案（如考公）不同；业务用途写在陈述/`request` 叙述中，勿与闸门字段混用。

### evidence[]（轻量，按需填）

| 字段 | 说明 |
|------|------|
| `id` | 如 `E01` |
| `type` | transcript / certificate / handbook / domestic_plan / user_upload / other |
| `source` | URL 或本地相对路径 |
| `year_or_version` | 适用学年/发布年 |
| `excerpt` | 短摘录（勿存整份成绩单隐私） |
| `locator` | 页码/段落/课号行 |
| `status` | `verified` \| `unverified` \| `conflict` |

### mappings[].strength（五级）

`强` \| `中` \| `弱` \| `无` \| **`待核实`**

- 终稿对比表：仅 **强/中** 可填国内课名；`弱`/`无`/`待核实` → **「—」**  
- N/M 统计：M **只含强+中**（待核实不计 M）

### delivery_status 与终稿

| 状态 | 含义 |
|------|------|
| 草稿 | 有缺失、未确认或未过校验 |
| 待确认 | 核心材料齐，待确认点 B |
| 已完成 | 确认点 A/B 完成，MUST 校验通过，关键 evidence 为 verified |
| 部分完成 | 客户端/资料受限，已说明降级 |

将 `delivery_status` 标为 **已完成** 时：至少应有认证书与成绩单相关 evidence（`type` 含 certificate/transcript 或等价），且**各自** `status=verified`，确认点 A/B 为 `confirmed: true`（脚本可检查）。

`build_review_docx.py` 默认按 **正式闸门**（`purpose=final`）检查确认与证据，**不**因「未标已完成」而跳过检查；`delivery_status` 为草稿/待确认/缺省时只允许标注草稿输出。强/中对应须同时具备**国外课描类**与**各有效国内列的培养方案类** verified 证据（成绩单只证明修读，不替代课描/方案）。

### 确认指纹（V22-05）

程序用当前案例**重算** SHA256 前 16 位，与绑定指纹比对；**不信任**仅同时改写的自报字符串。

| 函数 | 绑定位置 | 变更即失效 |
|------|----------|------------|
| `compute_target_fingerprint` | `confirmations.target.fingerprint` | 层次/目录码/学科名/目标全称/学位类型/跨门类/**申请用途** |
| `compute_package_fingerprint` | `confirmations.package_risk.fingerprint` | **当前目标指纹**、对照校及方案版本、映射、转学分/短学制、N·M/学分预填、`risk_flags` |

```yaml
confirmations:
  target:
    confirmed: true
    fingerprint: "8f5736066e547af1"   # = compute_target_fingerprint(case)
  package_risk:
    confirmed: true
    fingerprint: "75d4d9f8626b7eaa"
```

旧版明文 `target_fingerprint: "硕士|…"` **已废弃**，不得凭空补写为已确认。

### delivery_manifest

| 字段 | 说明 |
|------|------|
| `name` / `path` | 逻辑名或相对路径 |
| `required` | 是否必需 |
| `present` | 自报是否存在（生成后以真实文件为准交叉检查） |
| `phase` | `pre`=生成前置（缺则阻断正式生成）；`post`=生成后整包验收（不得把本次待生成 Word 当成 pre） |

**Word 合格 ≠ 整包完成：**

- 生成阶段常用 `待确认`；**不要**为出 Word 提前假报 `已完成` / `present=true`。
- `delivery_status=已完成` 表示整包验收通过：清单须覆盖角色 `review_reason` / `statement` / `submit_guide`（可用 `role` 或名称推断）；真实文件由 `validate_delivery_files` 检查（非空、非目录、可读；路径避免「复核材料」重复拼接）。
- Word 正文通过但整包缺件：保留 Word，报 `PACKAGE_INCOMPLETE`（退出码 2），状态用「部分完成」，不得宣称可交全包。
- 目录结论须 `catalogue_evidence_id` 指向 **catalogue/目录类** verified 证据；仅 `catalogue_checked=true` 不足。

### mappings 证据（V22-02/03）

- `evidence_ids`：至少含 handbook（或等价课描）+ 覆盖有效国内列的 `domestic_plan`
- 可选 `domestic_evidence_ids: {"0":[E10],"1":[E11]}` 精确到列
- 仅强/中且国内列非「—」计入 M；空国内列的强/中在 final 失败且不计 M
