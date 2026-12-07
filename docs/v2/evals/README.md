# 评测体系（D137–D147）

四层测试；**下层通过 ≠ 上层已验证**。

| 层 | 内容 | 入口 | 本仓库状态 |
|----|------|------|------------|
| L1 Skill 规范 | 静态关键词/结构门 | `run_skill_tests.py` static_* | 已跑（确定性） |
| L2 脚本与业务规则 | fixtures 01–23 + validate | 同上 | 已跑（确定性） |
| L3 最终产物 | docx 文本断言 | fixture `24` gate=artifact | 已跑（确定性） |
| L4 真实 Agent | 无 Skill / V1 / V2 对照对话 | [playbooks/](playbooks/) + [agent-results/](agent-results/) | **剧本已就绪；对话评测待执行** |

## 快速命令

```bash
cd scripts/tests && python3 run_skill_tests.py
```

## 文档

| 文件 | 用途 |
|------|------|
| [coverage-matrix.md](coverage-matrix.md) | 场景覆盖勾选 |
| [baseline-comparison.md](baseline-comparison.md) | V1 脚本基线 vs 当前；量化目标待 L4 后定 |
| [playbooks/](playbooks/) | Agent 交互剧本（含交互成本观察点） |
| [agent-results/](agent-results/) | 实测记录（未跑则保持「未执行」） |

## 指标（D142）

P0：关键事实错误率、证据可追溯率、强制规则遵循率。  
P1：材料可用率、用户交互次数、任务完成成本。  
**不**把留服复核成功率当现阶段核心指标（D145）。
