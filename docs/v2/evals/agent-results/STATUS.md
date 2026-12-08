# Agent 评测执行状态（D147）

当前本地候选 **2.6.0-rc.1**。确定性回归 108 项通过，真实评测与客户端验收以 [V2.6 验收记录](../../acceptance-v2.6.md) 为准。下文 v2.4/v2.5 为历史状态。

发布锚点：**v2.4.0**（`2df6ac8`）。V2.5 的 E01 重建与 V25-02 修复已包含在审查提交 9fb2ab8。
跑法：[../operator-handoff/V25-OPERATOR-RUNBOOK.md](../operator-handoff/V25-OPERATOR-RUNBOOK.md)；数据集：[../datasets/](../datasets/)。

| 剧本/案例 | Cursor | Codex | Claude Code | WorkBuddy/Qoder |
|------|--------|-------|-------------|-----------------|
| E01 正向完整包 | ✅ **A/B/C 均已冻结** [A](runs/E01-A-cursor-20261207.md) / [B](runs/E01-B-cursor-20261207.md) / [C](runs/E01-C-cursor-20261207.md) | **未执行** | **未执行** | **未执行** |
| E01-negative 阻断 | **未执行** | **未执行** | **未执行** | **未执行** |
| E05 | ✅ **C 已冻结（Data Analytics/商科最小包）** [runs/E05-C-cursor-20261207.md](runs/E05-C-cursor-20261207.md) | **未执行** | **未执行** | **未执行** |
| E06 | ✅ **C 已冻结** [runs/E06-C-cursor-20261207.md](runs/E06-C-cursor-20261207.md) | **未执行** | **未执行** | **未执行** |
| E02–E04 | **未执行** | **未执行** | **未执行** | — |
| A/B/C 完整对照 | **未执行** | **未执行** | **未执行** | **未执行** |

**结论（诚实）：** 确定性层 `101 passed / 60 fixtures`（含 V25-02）；**E01 A/B/C + E05-C + E06-C（Cursor）已冻结**；**国内端（WorkBuddy/Qoder）与 Codex/Claude 仍未完成**，不得宣称产品效果/兼容验收通过。禁止伪造 runs。
