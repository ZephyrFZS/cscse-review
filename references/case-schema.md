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
  package_risk:             # 确认点 B
    confirmed: false
    at: ""
    summary: ""
output_dirs:
  submit: "复核材料/01_提交材料"
  work: "复核材料/02_过程资料"
# … applicant / request / foreign / domestic / mappings 等同 V1 …
evidence: []                # 见下
facts: []
missing: []
```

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

`build_review_docx.py` 默认按 **正式闸门**（`purpose=final`）检查确认与证据，**不**因「未标已完成」而跳过检查；`delivery_status` 为草稿/待确认/缺省时只允许标注草稿输出。强/中对应在正式生成时应带 `evidence_ids`（或 `evidence_note`）。

可选指纹（目标/方案变更后旧确认失效）：

```yaml
target_fingerprint: "硕士|0812|计算机科学与技术（信息技术）"
confirmations:
  target:
    confirmed: true
    fingerprint: "硕士|0812|计算机科学与技术（信息技术）"
```
