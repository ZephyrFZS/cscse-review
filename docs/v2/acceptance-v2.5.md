# cscse-review V2.5 产品实测验收记录

> 审查基线发布版：V2.4.0 / `2df6ac8`（`2df6ac8462a8dd6e894a6f1034b7661c69e17ddf`）。  
> 本轮工作树含未推送的 V25 修复与数据集；**未经授权未 push / 未打 Release**。  
> 日期：2026-12-07（北京时间）。

## 0. 基线与差异

| 项 | 结果 |
|----|------|
| 发布锚点 HEAD | `2df6ac8` Release v2.4.0 |
| 本轮相对锚点 | 工作树修改：`case_validate.py`（V25-02）、fixtures 57–60、E01/E01-negative/E05/E06 数据集与交接文档 |
| 确定性回归（本机） | 见下节 |

```
## main...origin/main (worktree dirty; not pushed)
Summary: 101 passed, 0 failed, 60 total
```

## 1. V25-01～V25-06 状态

| ID | 状态 | 证据 / 说明 |
|----|------|-------------|
| **V25-01** | ✅ 已完成（数据集） | 原 E01 → `E01-negative`；新建正向 E01（UNSW 8543 + 48 UOC block RPL + 真实 COMP*/GSOE* 课号）；`DATA_VERIFICATION.md` + 密封参考隔离 |
| **V25-02** | ✅ 已复现并修复 | 见 §2；fixtures 57–60 |
| **V25-03** | ✅ E01-C 已冻结 | 独立会话产出交件包；快照 `docs/v2/evals/agent-results/runs/artifacts/E01-C-cursor-20261207/`；记录 `runs/E01-C-cursor-20261207.md` |
| **V25-04** | ✅ Cursor E01 A/B/C 已冻结 | 见 `evals/agent-results/runs/E01-{A,B,C}-cursor-20261207.md`；**禁止编造提升比例**；Codex/Claude/国内端未跑 |
| **V25-05** | ⏸ 需人工 | WorkBuddy / QoderWork 本环境不可用；未宣称兼容通过 |
| **V25-06** | ◐ 部分 | Cursor L4 主路径已回填；国内端与跨客户端仍待收口；禁止编造提升比例 |

## 2. V25-02 复现与修复

### 复现（修复前，基于 V2.4.0 逻辑）

以 `19_v2_status_ok` 为齐备基线：

| 条件 | 结果 |
|------|------|
| `purpose=final` + `task_type=partial` + 非「已完成」+ 无 `catalogue_evidence_id` | **0 error（绕过）** |
| `purpose=final` + `task_type=single` + 无 `courses[]`（含 `delivery_status=已完成`） | **0 error（绕过）** |
| 同上但 `task_type=full` | 正确失败 |

### 修复（最小）

`scripts/case_validate.py`：

- 正式目录证据闸门：`purpose=final` 或 `delivery=已完成` 即要求 `catalogue_evidence_id`，**不再依赖** `task_type==full`。
- 授课型 `courses[]` 闸门：与 `task_type` 解耦；保留 `research_track` / `mappings_only`+note 例外。
- `delivery=已完成` 的整包 manifest 非空检查不再要求 `task_type==full`。

合法单项分析：继续用 `purpose=data/draft`，不增加无关确认。

### 回归

| Fixture | 预期 |
|---------|------|
| 57_v25_partial_no_catalogue | fail / catalogue_evidence_id |
| 58_v25_single_no_courses | fail / courses[] |
| 59_v25_partial_complete_ok | pass（仅改标签不降标准） |
| 60_v25_data_single_no_courses_ok | pass（data 单项仍可无 courses） |

## 3. 分层验收结论（诚实）

| 层面 | 结论 |
|------|------|
| 代码实现 | V25-02 已修；D001–D159 产品决策未改；无 RAG/多 Agent/后端扩张 |
| 确定性测试 | 本机全绿（含 57–60）；**≠** L4 通过 |
| 真实 Agent 评测 | ◐ **E01 A/B/C + E05-C + E06-C（Cursor）已冻结**；国内端未完成 |
| 客户端兼容 | Cursor 工具链作者侧可用；WorkBuddy/Qoder **未测** |
| 产品价值验证 | ◐ Cursor E01 三臂 + E05/E06 已记；**不得宣称提升比例**；待国内端 |

## 4. 停止条件

除可复现关键缺陷或真实用户问题外，**停止静态审查式重构**，转向按交接清单做真实产品验证。
