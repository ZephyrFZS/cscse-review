# 阶段 06：客户端适配 — 变更记录

- 日期：2026-12-07
- 依据：D057–D064、D149–D151、D060

## 「降级」一句话

客户端缺网 / 缺脚本 / 缺 Word 等时，**降低交付形态**（草稿、部分完成），**不降低**真实性 MUST；禁止假装「程序校验已通过」。

## 做了什么

| 变更 | 说明 |
|------|------|
| `references/client-adapters.md` | 能力矩阵（✅/◐/☐）、探测项、降级表、对用户话术 |
| `SKILL.md` | 运行环境区分主路径 vs 候选；索引加载 client-adapters |
| `README.md` | 「客户端与降级」用户向说明；不夸大 WorkBuddy 等兼容 |

## 测试

```text
python3 scripts/tests/run_skill_tests.py
# 含 static_v2_client_adapters / v2_no_false_compat
```

## 明确未完成

1. WorkBuddy / QoderWork / 豆包：**未**做本仓库端到端安装+触发+脚本实测。  
2. L4 Agent 评测仍见 `docs/v2/evals/agent-results/STATUS.md`。  

转入阶段 07：README 收束、Tag/Release 说明（仍不把候选写成已兼容）。
