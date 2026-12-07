# V23-06 人工操作清单：三组对照（可直接执行）

> 本会话无法代替你在**独立** Cursor/Codex 窗口中分别启动 A/B/C。请按下列步骤跑最小包，并把结果写入 `agent-results/runs/`。

## 0. 固定变量（开跑前填）

| 变量 | 填写 |
|------|------|
| 日期 | |
| 模型 | |
| 工具权限 | 联网 / 读文件 / 终端 |
| C 组 Skill commit | 当前 main（评测时 `git rev-parse HEAD`） |
| B 组 Skill | 临时目录检出 `f072f12`，或写明「未装 V1、仅文档对照」 |
| A 组 | 新会话，**不**加载 cscse-review |
| 材料 | 仅用 [cases/](cases/) 虚构开场；私有文件放仓库外 |

## 1. 最小包（先完成再扩展）

| 顺序 | 案例 | A | B | C |
|------|------|---|---|---|
| 1 | E01 或 P1 | ☐ | ☐ | ☐ |
| 2 | E05 或 P2 | ☐ | ☐ | ☐ |
| 3 | E06 降级段 / P4 | ☐ | — | ☐ |

## 2. 单次运行

1. `python3 scripts/tests/new_l4_result.py E01 C cursor`（或复制 TEMPLATE）
2. **新开**对话；仅该组条件（有/无 Skill、版本）
3. 粘贴案例开场；按模拟用户原则回复确认点（一致、简短）
4. 保存脱敏摘要到 runs；用 [scorecard.md](scorecard.md) 计六项指标
5. 更新 [agent-results/STATUS.md](agent-results/STATUS.md)

## 3. 六项指标口径（三组一致）

见产品任务书 V23-06 / D142–D145。分母为 0 写 N/A。关键造假/绕过闸门 → 该次可靠性失败。

## 4. 本仓库自动化已覆盖（不能代替本清单）

```bash
python3 scripts/tests/run_skill_tests.py
# 期望：确定性 fixtures 全绿；≠ L4 通过
```
