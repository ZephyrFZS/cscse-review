# 可执行评测数据集（V24-05）

与 `cases/` 剧本不同：本目录提供**标准输入**与**密封参考答案**。

| 路径 | 给谁 | 说明 |
|------|------|------|
| `*/agent_input/` | 被测 Agent（A/B/C） | 开场白、虚构材料、公开来源链接 |
| `*/sealed_reference/` | **仅人工审核者** | 参考事实与评分；**禁止**粘贴进被测会话 |
| `*/SCORE.md` | 审核者 | 六项指标与 MUST 勾选 |

实施顺序：E01 → E05/E06 → E02–E04。

运行步骤见 [../operator-checklist-v24.md](../operator-checklist-v24.md)。
