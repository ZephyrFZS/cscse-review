# 阶段 02：核心指令与知识组织 — 变更记录

- 日期：2026-12-07
- 依据：D125–D126、D013、D005–D015、D117、D098；计划见 `01-baseline-gap-plan.md` §5 阶段 02

## 做了什么

| 变更 | 说明 |
|------|------|
| 精简 `SKILL.md` | 约 507 行 → **约 99 行**：定位、MUST、两个强制确认点 A/B、调度、按需加载索引 |
| 新增 `references/workflow.md` | 原 1–9 步细则（材料、目标、学分、检索、选校、对应、核对、生成、上传） |
| 新增 `references/exceptions.md` | L1–L4 异常与恢复、合并询问 |
| 新增 `references/fuzzy-target.md` | 目标模糊时有证据的目录内候选（仅参考） |
| 标注 `reference.md` | 【官方】/【产品经验】分区标签 |
| 测试 | `run_skill_tests.py` 对 skill+references+reference 合并语料做静态检查；新增 5 项 V2 静态门 |

## 测试结果（实测）

```text
python3 scripts/tests/run_skill_tests.py
Summary: 44 passed, 0 failed, 16 total
```

含原 23 项静态 + 5 项 V2 静态 + 16 fixtures。**非**真实 Agent 端到端评测。

## 验收对照

| 验收项 | 状态 |
|--------|------|
| SKILL 行数明显下降 | 是（~99 行） |
| 引用路径有效 | 是（`references/*.md`、根目录知识文件） |
| 按需加载可执行 | 是（SKILL 索引表） |
| reference 区分官方/经验 | 是 |
| 模糊目标辅路径 | 是（`fuzzy-target.md`） |
| 两确认点写入核心指令 | 是（确认点 A/B） |

## 未解决问题（转入阶段 03/04）

1. 案例 Schema / 证据链 / `待核实` 仍未落地（阶段 03）。  
2. 生产 `check_consistency` 仍窄于测试 harness；生成未强制闸门（阶段 04）。  
3. README 文件结构尚未大改（阶段 07）；本阶段仅业务指令重构。  
4. 官方链接未在本阶段做外网抽检。  
5. 真实 Agent 是否按「两确认点」执行 → 待阶段 05 评测。
