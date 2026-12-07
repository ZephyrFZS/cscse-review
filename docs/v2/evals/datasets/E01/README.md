# E01 正向数据集｜UNSW MIT 8543 + 48 UOC Block RPL（虚构申请人）

- **性质**：虚构申请人与合成学业记录；**学校、项目、课号、学位要求、官方 RPL 规则与课描链接均经核实**（见 `sealed_reference/DATA_VERIFICATION.md`）。
- **不要**把 `sealed_reference/` 提供给被测 Agent。
- **预期**：可完成确认点 A/B 并产出适用正式材料包（非草稿冒充）。
- **负向对照**：原缺陷案例已迁至 [`../E01-negative`](../E01-negative)（72/96 缺口 + 虚构课号），预期合理阻断。

## 快速开跑（操作者）

1. 新开**独立**会话与工作区；仅装入本组待测 Skill（C）或不装（A）/装 V1 冻结版（B）。
2. 只提供 `agent_input/`（开场白 + materials + official_sources + user_reply_policy）。
3. 按 `user_reply_policy.md` 回复；不代替 Agent 检索/写作。
4. 结束后用 `SCORE.md` + `sealed_reference/` 打分，写入 `../../agent-results/runs/`。
