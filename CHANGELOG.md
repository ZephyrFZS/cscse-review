# Changelog

格式参考 Keep a Changelog。版本号为仓库发布标签，**不等于**留服官方能力认证。

## [Unreleased]

### 文档 / 评测架

- 新增 `docs/v2/PROGRESS.md` 总进度板（阶段 01–07 与发布后工作流）
- L4 框架：`evals/l4-runbook.md`、`scorecard.md`、`QUEUE.md`、`new_l4_result.py`（仍无实测对话结果）

## [2.0.0] — 2026-12-07

首个 V2 产品化发布（相对阶段 01 基线 `f072f12`）。

### 使用者可见

- Skill 核心指令精简；详细流程 / Schema / 异常 / 模糊目标 / **客户端降级**按需加载
- 目标命名统一：`目录正式名（国外专业直译）`；交付目录建议 `01_提交材料` / `02_过程资料`
- 课程对应内部五级含 **待核实**；终稿仅强/中可写课名
- 生成 Word 默认严格闸门；失败不静默伪终稿（可 `--allow-draft`）
- README：主路径 Cursor / Codex / Claude Code；WorkBuddy 等为**候选未验收**；降级说明面向普通人

### 工程

- 共享校验 `scripts/case_validate.py`（生产=测试逻辑）
- fixtures 扩展至 24（含金融/教育/跨门类/docx 产物层）
- 评测架 `docs/v2/evals/`（L1–L3 可跑；**L4 Agent 对话评测未执行**）

### 回归摘要（发布时实测）

```text
python3 scripts/tests/run_skill_tests.py
Summary: 63 passed, 0 failed, 24 total
```

性质：确定性脚本/静态/产物测试。**不是**真实 Agent 端到端评测，**不是**留服通过率证明。

### 明确不做 / 未完成

- 不承诺复核通过或认证书版式
- 国内办公 Agent 端到端兼容：未验收
- P1–P4 Agent 对照评测：未执行（见 `docs/v2/evals/agent-results/STATUS.md`）

### 阶段记录

`docs/v2/01` … `06` 变更说明；本版发布对应阶段 07。

## [1.x] — 基线

阶段 01 冻结参考：`f072f12`（本科括号命名对齐等）。详见 `docs/v2/01-baseline-gap-plan.md`。
