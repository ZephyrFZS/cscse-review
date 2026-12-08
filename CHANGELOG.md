# Changelog

## 2.6.0-rc.2 — 2026-12-08

- 学位授予年份增加本人书证依据校验，覆盖生成前、生成后和材料包文件。
- 国内逐课匹配绑定实际教学内容摘录，课程清单不能替代教学内容证据。
- 两次确认保存用户原话及会话定位，拒绝复用答复；提问后停止等待。
- 统一 Word 附件及整包检查的材料包根目录。
- 111 项确定性测试通过；独立样本仍存在标准 Word 字段与排版缺陷，正式整包、跨客户端兼容及产品价值尚未通过验收。
- 发布白名单轻量安装包，不含密封评分参考、评测原始产物及个人材料。详见 [第一阶段验收](docs/v2/acceptance-v2.6-rc-phase1.md)。

## 2.6.0-rc.1（本地候选）

逐校课程证据、打包抵免、认证资格与方案核查进入正式生成闸门，加入轻量白名单安装包。完整产品结论见 V2.6 验收报告。

## [Unreleased] V2.5 product validation (local worktree)

### Fixed
- V25-02: `purpose=final` 完整 Word 不再因 `task_type=partial|single` 跳过目录证据与授课型 `courses[]` 闸门；`delivery=已完成` 整包 manifest 检查与 task 标签解耦。

### Added
- Fixtures 57–60；E01 正向数据集重建；E01-negative；operator-handoff 人工实测清单。
- Deterministic suite: **101 passed / 60 fixtures**（本机）。

### Not done (honest)
- L4 Agent A/B/C、WorkBuddy/QoderWork 实测；未 push / 未 Release。


格式参考 Keep a Changelog。版本号为仓库发布标签，**不等于**留服官方能力认证。

## [Unreleased]

（无）

## [2.4.0] — 2026-12-07

V2.4 最终可靠性收尾与验收准备（对照 `cscse-review-v2.4-final-acceptance-plan.md`）。

### 修复 / 加固

- V24-01～04：整包角色与路径、目录证据类型/归属、关键证据进确认指纹、授课 courses 约束
- fixtures → 56（+50–56）；确定性回归 `97 passed`

### 评测与兼容（诚实边界）

- V24-05：E01/E05/E06 **可执行数据集**（agent_input 与 sealed_reference 分离）
- V24-06/07：操作清单已备；**完整 L4 A/B/C 与国内端实测未完成**
- 验收记录：`docs/v2/acceptance-v2.4.md`

### 回归（本机实测）

```text
Summary: 97 passed, 0 failed, 56 total
```

## [2.3.0] — 2026-12-07



V2.3 可靠性收尾与验收准备（对照 `cscse-review-v2.3-acceptance-plan.md`）。

### 修复 / 加固

- V23-01～04：证据归属与 verified 约束、整包 vs 单份 Word、确认指纹含用途并绑定目标、学分/N·M 边界
- fixtures → 49（+41–49）；确定性回归 `90 passed`

### 评测与兼容（诚实边界）

- V23-05/06：E01–E06 案例包与三组对照操作清单；仅有 E05 C 组 smoke，**完整 A/B/C L4 未完成**
- V23-07：兼容矩阵更新；WorkBuddy/Qoder 等国内端 **仍未实测**
- 验收记录：`docs/v2/acceptance-v2.3.md`

### 回归（本机实测）

```text
Summary: 90 passed, 0 failed, 49 total
```

## [2.2.0] — 2026-12-07



V2.2 可靠性修复（对照 `cscse-review-v2.2-remediation-plan.md`）。含代码与确定性回归；**未**执行 V22-10/V22-11 真实 Agent / 客户端实测。

### 修复

- V22-01～04（P0）：关闭 partial/自报豁免绕过；双侧证据；有效 M；缺陈述/占位/后置失败隔离
- V22-05～08（P1）：SHA256 确认指纹；学分/N·M 确定性；delivery 前后清单；SKILL/Schema/示例同步
- V22-09：负向 `expect_error` 强制命中；fixtures→40；UNSW `{ok}` 包装兼容

### 回归（本机实测）

```text
Summary: 81 passed, 0 failed, 40 total
```

### 未完成（诚实）

- V22-10 L4 Agent 三组对照：**未执行**
- V22-11 国内外客户端实测：**未执行**
- 验收记录：`docs/v2/remediation-v2.2.md`

## [2.1.0] — 2026-12-07


V2.1 差距修复（对照 `cscse-review-v2.1-remediation-plan.md`）。**未**完成 R09/R10 真实评测，故不宣称产品效果已完整验收。

### 修复

- R01–R03：正式生成闸门、证据关联、隐私忽略规则
- R04–R06：学分/N·M 重算、MUST/SHOULD 消歧、确认指纹失效
- R07 部分：`delivery_manifest`；R11：UNSW `--level` / `--timeout`
- R08：负向 `expect_error` + fixtures 25–32
- 验收记录：`docs/v2/remediation-v2.1.md`

### 回归

```text
Summary: 73 passed, 0 failed, 32 total
```

### 文档 / 评测架（含 2.0.0 后）

- `docs/v2/PROGRESS.md`；L4 跑法框架仍在，对话评测**未执行**

## [2.0.0] — 2026-12-07

首个 V2 产品化发布（相对阶段 01 基线 `f072f12`）。

### 使用者可见

- Skill 核心指令精简；详细流程 / Schema / 异常 / 模糊目标 / **客户端降级**按需加载
- 目标命名统一：`目录正式名（国外专业直译）`；交付目录建议 `01_提交材料` / `02_过程资料`
- 课程对应内部五级含 **待核实**；终稿仅强/中可写课名
- 生成 Word 默认严格闸门；失败不静默伪终稿（可 `--allow-draft`）
- README：主路径 Cursor / Codex / Claude Code；WorkBuddy 等为**候选未验收**；降级说明面向普通人

### 工程

- 共享校验 `scripts/case_validate.py`（生产=测试逻辑）
- fixtures 扩展至 24（含金融/教育/跨门类/docx 产物层）
- 评测架 `docs/v2/evals/`（L1–L3 可跑；**L4 Agent 对话评测未执行**）

### 回归摘要（发布时实测）

```text
python3 scripts/tests/run_skill_tests.py
Summary: 63 passed, 0 failed, 24 total
```

性质：确定性脚本/静态/产物测试。**不是**真实 Agent 端到端评测，**不是**留服通过率证明。

### 明确不做 / 未完成

- 不承诺复核通过或认证书版式
- 国内办公 Agent 端到端兼容：未验收
- P1–P4 Agent 对照评测：未执行（见 `docs/v2/evals/agent-results/STATUS.md`）

### 阶段记录

`docs/v2/01` … `06` 变更说明；本版发布对应阶段 07。

## [1.x] — 基线

阶段 01 冻结参考：`f072f12`（本科括号命名对齐等）。详见 `docs/v2/01-baseline-gap-plan.md`。

### 通用交付改进（本地）

增加可选章节、Word 标题层级、有效对照的主题说明、证据定位与附件状态。降级稿沿用同一交付结构。
