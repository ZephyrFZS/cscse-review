# 评测体系（D137–D147）

四层测试；**下层通过 ≠ 上层已验证**。总进度见 [../PROGRESS.md](../PROGRESS.md)。

| 层 | 内容 | 入口 | 本仓库状态 |
|----|------|------|------------|
| L1 Skill 规范 | 静态关键词/结构门 | `run_skill_tests.py` static_* | ✅ 随 v2.0.0 回归 |
| L2 脚本与业务规则 | fixtures + validate | 同上 | ✅ |
| L3 最终产物 | docx 文本断言 | fixture `24` | ✅ |
| L4 真实 Agent | A/B/C 对照对话 | [l4-runbook.md](l4-runbook.md) | 🟡 **框架已搭；对话未执行** |

## 快速命令

```bash
# L1–L3
cd scripts/tests && python3 run_skill_tests.py

# 新建一份 L4 记录草稿（不代表已评测）
python3 new_l4_result.py P1 C cursor
```

## 文档

| 文件 | 用途 |
|------|------|
| [l4-runbook.md](l4-runbook.md) | L4 怎么跑、最小包、步骤 |
| [scorecard.md](scorecard.md) | 单次记分卡（P0/MUST/成本） |
| [coverage-matrix.md](coverage-matrix.md) | 场景覆盖勾选 |
| [baseline-comparison.md](baseline-comparison.md) | V1 脚本基线 vs 当前；Agent 对照待填 |
| [playbooks/](playbooks/) | P1–P4 交互剧本 |
| [agent-results/STATUS.md](agent-results/STATUS.md) | 执行状态总表 |
| [agent-results/QUEUE.md](agent-results/QUEUE.md) | 待跑队列 |
| [agent-results/runs/](agent-results/runs/) | 每次 run 落盘 |

## 指标（D142）

P0：关键事实错误率、证据可追溯率、强制规则遵循率。  
P1：材料可用率、用户交互次数、任务完成成本。  
**不**把留服复核成功率当现阶段核心指标（D145）。
