# 可执行评测数据集（V2.5）

与 `cases/` 剧本不同：本目录提供**标准输入**与**密封参考答案**。

| 路径 | 给谁 | 说明 |
|------|------|------|
| `*/agent_input/` | 被测 Agent（A/B/C） | 开场白、虚构材料、公开来源链接 |
| `*/sealed_reference/` | **仅人工审核者** | 参考事实与评分；**禁止**粘贴进被测会话 |
| `*/SCORE.md` | 审核者 | 六项指标与 MUST 勾选 |

| 案例 | 状态 |
|------|------|
| **E01** | 正向：UNSW 8543 + 48 UOC RPL（真实课号/来源已核查） |
| **E01-negative** | 原缺陷数据（72/96 + 虚构课号）→ 预期阻断 |
| E05 | 目标模糊（**Data Analytics / 商科**信号；含摘录） |
| E06 | 缺材料→恢复（阶段 2 复用 E01 materials） |
| E02–E04 | 仍多为剧本，完整数据集待补 |

人工跑法：[../operator-handoff/V25-OPERATOR-RUNBOOK.md](../operator-handoff/V25-OPERATOR-RUNBOOK.md)。
