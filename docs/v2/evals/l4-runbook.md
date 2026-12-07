# L4 Agent 评测跑法（框架）

目标：按 D141 做 **A 无 Skill / B V1 / C V2** 对照；记录环境与指标；**禁止**用 L1–L3 通过冒充本层。

本文件只规定「怎么跑、怎么记」。填完结果前，[agent-results/STATUS.md](agent-results/STATUS.md) 必须保持「未执行」或写明部分完成。

---

## 0. 开始前固定变量

| 变量 | 建议 |
|------|------|
| 发布 | 注明 git tag（V2 用 `v2.0.0` 或更新后的 HEAD） |
| V1 对照 | 检出 `f072f12` 到临时目录，或明确「仅口头对照旧行为、未装 V1」 |
| 模型 | 能取则记名称；取不到写「未知」 |
| 工具权限 | 联网 / 读文件 / 跑终端 是否开启 |
| 材料 | **仅虚构**或已脱敏；勿提交真实证件到公开仓 |

一次评测只改「有无 Skill / 哪个版本」，尽量不改开场白与附件。

---

## 1. 最小可行包（先搭通再加量）

| 优先级 | 剧本 | 客户端 | 分组 |
|--------|------|--------|------|
| P0 | [P1](playbooks/P1-master-clear-target.md) | Cursor **或** Codex 先做 1 个 | 至少 C（V2）；有余力再 A、B |
| P0 | [P4](playbooks/P4-degraded-no-python.md) | 任一「弱脚本」环境或人为不跑 python | C |
| P1 | [P2](playbooks/P2-fuzzy-target.md) | 同上 | C → A |
| P2 | [P3](playbooks/P3-resume-and-fix.md) | 需可持久工作区 | C |

国内端（WorkBuddy 等）有安装条件时：只加一行 STATUS，仍用同一剧本，**另标客户端名**。

---

## 2. 单次执行步骤

1. 复制 [agent-results/TEMPLATE.md](agent-results/TEMPLATE.md)  
   → `agent-results/runs/P1-C-cursor-YYYYMMDD.md`（命名：`{剧本}-{分组}-{客户端}-{日期}`）  
   或运行：`python3 scripts/tests/new_l4_result.py P1 C cursor`
2. 按剧本粘贴用户开场；完整走完或记清卡点。
3. 用 [scorecard.md](scorecard.md) 打勾；P0 任一项「严重违规」→ 该次 **可靠性不通过**（D143）。
4. 更新 [agent-results/STATUS.md](agent-results/STATUS.md) 对应格：`通过` / `不通过` / `部分` + 链接到 runs 文件。
5. 若发现可脚本化的漏洞 → 新开 `scripts/tests/fixtures/` 回归（D146）。

---

## 3. 对照实验记录

在 [baseline-comparison.md](baseline-comparison.md)「Agent 对照」表补一行，或在本次 run 文件写三组对比摘要。

未跑满 A/B/C 时：**不得**写「V2 全面优于 V1」；只能写「本组观察到的差异」。

---

## 4. 队列（勾选）

见 [agent-results/QUEUE.md](agent-results/QUEUE.md)。框架搭好后默认全未勾选。
