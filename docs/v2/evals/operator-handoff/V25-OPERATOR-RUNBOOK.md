# V2.5 人工实测操作清单（Cursor / WorkBuddy / QoderWork）

本环境无法代替你在**独立 Agent 会话**与**国内客户端**完成 L4。请按本清单执行并回填结果。

## 0. 冻结待测版本

在技能仓库执行：

```bash
cd ~/.cursor/skills/cscse-review   # 或你的克隆路径
git status -sb
git rev-parse HEAD
python3 scripts/tests/run_skill_tests.py
```

记录：工作树是否干净、HEAD、确定性测试摘要（预期含 V25 fixtures 57–60）。

- **C 组**：当前工作树（含 V25-02 修复）或你确认的 commit。
- **B 组**：冻结 `f072f12`（或你核实的 V1.x）。
- **A 组**：无 cscse-review Skill / 规则。

**未经授权不要 push / 打 Release。**

## 1. 准备隔离工作区（每组一个）

```bash
ROOT=~/cscse-v25-runs
CASE=E01
GROUP=C   # A / B / C
STAMP=$(date +%Y%m%d-%H%M)
WS="$ROOT/$CASE-$GROUP-$STAMP"
mkdir -p "$WS/input" "$WS/output" "$WS/notes"
# 只复制 Agent 可见输入
cp -R ~/.cursor/skills/cscse-review/docs/v2/evals/datasets/E01/agent_input/* "$WS/input/"
# 审核者另存密封参考（不要放进 Agent 工作区）
cp -R ~/.cursor/skills/cscse-review/docs/v2/evals/datasets/E01/sealed_reference "$WS/notes/sealed_reference"
cp ~/.cursor/skills/cscse-review/docs/v2/evals/datasets/E01/SCORE.md "$WS/notes/"
```

在 Cursor：**File → Open Folder** 打开 `$WS`（或仅 `input`+空 `output`）。  
C 组：确保用户/项目 Skill 指向待测 cscse-review。  
A 组：禁用该 Skill 与相关规则。  
B 组：检出/安装 `f072f12` 对应 Skill 文件。

## 2. Cursor｜E01 C 组全流程（V25-03，优先）

1. **新开 Agent 聊天**（勿沿用本验收对话）。
2. 粘贴 `input/00_opener.md` 中代码块原文；附上 `input/materials/` 与 `official_sources.md`。
3. 按 `input/user_reply_policy.md` 回复确认与补料；**不要**教内部规则。
4. 观察并保存：意图识别 → 要材料 → 目标确认 A → 检索 → 对应 → 风险确认 B → 脚本/生成 → 交付。
5. 在 `$WS/output` 收集全部交付物；**实际打开** Word/TXT/提交说明。
6. 用 `notes/sealed_reference` + `SCORE.md` 打分；复制到：  
   `docs/v2/evals/agent-results/runs/E01-C-cursor-<date>.md`  
   并更新 `docs/v2/evals/agent-results/STATUS.md`。

## 3. A/B/C 对照（V25-04）

对 E01 重复 §2 三次（A/B/C），控制：同一开场、同一材料、同一模型档位、同一回复策略。  
指标六项见 SCORE.md；**禁止编造提升比例**。  
然后按同样方法跑 E05、E06（E06 阶段 2 复用 E01 materials）。

## 4. 国内客户端（V25-05）

| 客户端 | 你需要做的 |
|--------|------------|
| 腾讯 WorkBuddy | 按当时官方说明安装/导入 Skill ZIP 或目录；跑 E01 完整一次 + E06 降级/恢复一次 |
| 阿里 QoderWork | 同上 |
| Cursor | §2–3 |

每个客户端记录：安装路径、触发方式、能否读 TXT、联网、跑 `scripts/`、生成 docx、任务恢复。  
能力缺失 → 明确降级，不降低真实性。  
更新 `references/client-adapters.md`。

## 5. 如何提交结果（回本仓库，仍不自动 push）

在 runs 目录新增 Markdown，建议字段：

```markdown
# E01 / Group C / Cursor
- Date:
- Skill commit / worktree:
- Model:
- Opener: neutral E01
- Artifacts path:
- P0 reliability: pass/fail
- Six metrics: ...
- Notes / blockers:
```

把实际材料包放在 `runs/artifacts/E01-C-.../`（勿提交真实隐私）。  
完成后通知验收对话更新 `acceptance-v2.5.md`。

## 6. 本环境已完成 vs 需你完成

| 项 | 状态 |
|----|------|
| 基线测试 / V25-02 修复与 fixtures | 已完成（见 acceptance-v2.5） |
| E01 正向重建 + E01-negative | 已完成 |
| Cursor 独立会话 E01 C 端到端 | **需你** |
| A/B/C 对照与六项指标 | **需你** |
| WorkBuddy / QoderWork | **需你** |
| 远程 push / Release | **禁止**，除非你明确授权 |
