# E01 数据集｜授课型硕士 + 转学分（虚构申请人）

- **性质**：虚构申请人与合成成绩单；官方目录/handbook **链接为真实公开来源**，评测时须实际打开核对。
- **不要**把 `sealed_reference/` 提供给被测 Agent。
- **终止条件**：完成确认点 A/B，产出适用材料包（或正确阻断）；审核对照密封参考。

## 快速开跑（给操作者）

1. 新开**独立**会话（A 无 Skill / B 装 `f072f12` / C 装当前 v2.3+ 修复版）。
2. 只把 `agent_input/` 下文件与开场白交给 Agent。
3. 按 `agent_input/user_reply_policy.md` 回复。
4. 结束后用 `SCORE.md` + `sealed_reference/` 打分，写入 `../../agent-results/runs/`。
