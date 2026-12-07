# Agent 评测执行状态（D147）

发布锚点：**v2.4.0**（`2df6ac8`）。V2.5 工作树含 E01 重建与 V25-02 修复（**未推送**）。  
跑法：[../operator-handoff/V25-OPERATOR-RUNBOOK.md](../operator-handoff/V25-OPERATOR-RUNBOOK.md)；数据集：[../datasets/](../datasets/)。

| 剧本/案例 | Cursor | Codex | Claude Code | WorkBuddy/Qoder |
|------|--------|-------|-------------|-----------------|
| E01 正向完整包 | ✅ **C 已冻结** [runs/E01-C-cursor-20261207.md](runs/E01-C-cursor-20261207.md) / [artifacts](runs/artifacts/E01-C-cursor-20261207/)；A 工作区已建未跑；B 未执行 | **未执行** | **未执行** | **未执行** |
| E01-negative 阻断 | **未执行** | **未执行** | **未执行** | **未执行** |
| E05 | ◐ 旧 smoke≠本轮验收 | **未执行** | **未执行** | **未执行** |
| E06 | **未执行** | **未执行** | **未执行** | **未执行** |
| E02–E04 | **未执行** | **未执行** | **未执行** | — |
| A/B/C 完整对照 | **未执行** | **未执行** | **未执行** | **未执行** |

**结论（诚实）：** 确定性层 `101 passed / 60 fixtures`（含 V25-02）；**E01 C 已有真实产物；A/B 对照与国内端仍未完成**，不得宣称产品效果/兼容验收通过。禁止伪造 runs。
