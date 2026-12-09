# 2026-12-09 · 2.6.0-rc.7 候选源码

合成 Q06 已生成核心材料，复跑整包校验通过；陈述密度和证据语义待核查。119 项确定性回归通过。未发布 rc.7 安装包。

# 2026-12-09 · V2.6 接续（rc.5 材料质量契约）

本地候选 **2.6.0-rc.5**：终稿禁过程语、选校证据产能、空心对照阻断正式包。旧 R-sim 结构通过 ≠ 材料质量通过，须按新规则重跑。

# 2026-12-09 · V2.6 接续（H01 + R-sim Q01/Q02/Q07）

R-sim 结构整包有限证据：Q01、Q02（硕士）、Q07（博士）final/package 通过；非真人真证、非密封独立。本科完整正向仍缺。

# 2026-12-09 · V2.6 接续（H01 事实链路）

本地候选 **2.6.0-rc.4**，未推送、未建 Tag/Release。复现并最小修复 E01 姓名/编号漏传指引与封面【缺项】；确定性 **116 passed / 0 failed**。独立被测正式整包、跨学历正向与客户端全流程仍未通过。E01 合成与真实可提交须分轨，见最终报告第 7–8 节。旧 rc.3 包保留。详见 [最终报告](final-release-v2.6.md)。

# 2026-12-09 · V2.6 最终集中整改

本地候选 2.6.0-rc.3（已冻结包），未推送、未建 Tag/Release。115 项检查通过，L4 两轮 A/B/C 原始结果已保存；当时仍无完整正式材料包正向验收。历史记录如下。

# 2026-12-08 · 2.6.0-rc.2 预发布

第一阶段 R01–R04 针对性修复与 111 项确定性回归完成；独立样本及正式整包仍有未通过项。发布轻量安装包供试用，不代表完整业务验收通过。未进入第二阶段，详见 [阶段验收](acceptance-v2.6-rc-phase1.md)。

# V2 实施总进度

当前本地候选 **2.6.0-rc.1**。确定性回归 108 项通过，真实评测与客户端验收以 [V2.6 验收记录](acceptance-v2.6.md) 为准。下文 v2.4/v2.5 为历史状态。

- 产品方案：仓库外 `cscse-review-v2-product-plan.md`（D001–D159）
- 代码核心：https://github.com/ZephyrFZS/cscse-review
- 当前发布：**v2.4.0**（见根目录 `VERSION` / [CHANGELOG.md](../../CHANGELOG.md)）；历史 Release 见 GitHub Releases
- 本文件：阶段完成度与「已写进文档 vs 尚未实测」对照；**有阶段 changelog ≠ 上层评测已做完**

## 阶段 01–07（产品实施顺序）

| 阶段 | 主题 | 状态 | 文档 | 代码/发布要点 |
|------|------|------|------|----------------|
| 01 | 基线与差距 | ✅ | [01-baseline-gap-plan.md](01-baseline-gap-plan.md) | 基线 `f072f12`；39p/16 fixtures |
| 02 | 核心指令与知识 | ✅ | [02-phase-changelog.md](02-phase-changelog.md) | 精简 SKILL；references 拆分 |
| 03 | 案例与证据 | ✅ | [03-phase-changelog.md](03-phase-changelog.md) | case-schema；待核实；01/02 目录 |
| 04 | 校验与生成 | ✅ | [04-phase-changelog.md](04-phase-changelog.md) | `case_validate`；build `--strict` |
| 05 | 测试与评测架 | ✅（L1–L3） | [05-phase-changelog.md](05-phase-changelog.md) | fixtures→24；evals 目录；**L4 未跑** |
| 06 | 客户端与降级 | ✅（文档） | [06-phase-changelog.md](06-phase-changelog.md) | client-adapters；候选未验收 |
| 07 | README 与发布 | ✅ | [07-phase-changelog.md](07-phase-changelog.md) | VERSION / CHANGELOG；Release v2.0.0 |

发布时确定性回归：`63 passed, 0 failed, 24 total`（见根目录 [CHANGELOG.md](../../CHANGELOG.md)）。

## 发布后 / V2.1–V2.2 修复

| 工作流 | 状态 | 入口 |
|--------|------|------|
| V2.1 差距修复 R01–R11 | 🟡 P0/P1 代码项已修；R09/R10 **未实测** | [remediation-v2.1.md](remediation-v2.1.md) |
| V2.2 可靠性修复 V22-01～11 | 🟡 **01–09 代码+确定性测试已过**；10/11 **未实测** | [remediation-v2.2.md](remediation-v2.2.md) |
| V2.3 可靠性收尾 V23-01～08 | 🟡 **v2.3.0 已发布代码+90/49**；05 案例包就绪；06/07 **未完整实测** | [acceptance-v2.3.md](acceptance-v2.3.md) |
| V2.4 最终收尾 V24-01～08 | 🟡 **v2.4.0 代码+97/56**；05 数据集就绪；06/07 **未完整实测** | [acceptance-v2.4.md](acceptance-v2.4.md) |
| **L4 Agent 评测框架** | 🟡 框架+E01–E06+操作清单；完整 A/B/C **未完成** | [evals/l4-runbook.md](evals/l4-runbook.md)、[evals/operator-checklist-v23.md](evals/operator-checklist-v23.md) |
| L4 实测填表 | ⬜/◐ 至多有限 smoke | [evals/agent-results/STATUS.md](evals/agent-results/STATUS.md) |
| 国内端（WorkBuddy 等）实测 | ⬜ 未开始 | [../references/client-adapters.md](../references/client-adapters.md) |
| 短学制覆盖 | ☑ fixture 32（规则层） | [evals/coverage-matrix.md](evals/coverage-matrix.md) |
| V2.2 确定性回归 | ✅ `81 passed / 40 fixtures`（发布时） | `scripts/tests/run_skill_tests.py` |
| V2.3 确定性回归 | ✅ `90 passed / 49 fixtures`（发布时） | 同上 |
| V2.4 确定性回归 | ✅ `97 passed / 56 fixtures`（本机） | 同上 |

## 文档是否已随更新

| 更新类型 | 是否已落文档 |
|----------|----------------|
| 各阶段做了什么 | ✅ `docs/v2/0x-phase-changelog.md` |
| 版本与 Release 说明 | ✅ `VERSION`、`CHANGELOG.md`、GitHub Release |
| README 用户路径/降级/未验收客户端 | ✅ 根 `README.md` |
| 单页总进度（本文件） | ✅ 本轮补齐（此前分散在各 changelog） |
| L4 跑法与记分板 | ✅ 本轮搭框架（见 evals） |

**诚实边界：** 阶段文档写的是「仓库改了什么」；Agent 是否在真实对话里遵守规则，只能看 L4 结果表，不能看脚本全绿代替。

## V2.5 产品实测（进行中）

| 项 | 状态 | 说明 |
|----|------|------|
| V25-01 E01 重建 | ✅ | 正向 UNSW 8543；负向 E01-negative |
| V25-02 partial 绕过 | ✅ | case_validate + fixtures 57–60 |
| 确定性回归 | ✅ | 101 passed / 60 fixtures（本机） |
| V25-03～05 L4/对照/国内端 | ⏸ | 见 operator-handoff；未伪造 |
| 远程发布 | 禁止 | 未经授权不 push / 不打 tag |

验收记录：[acceptance-v2.5.md](acceptance-v2.5.md)。

