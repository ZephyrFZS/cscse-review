# 阶段 03：案例数据与证据管理 — 变更记录

- 日期：2026-12-07
- 依据：D026、D031、D073–D074、D091、D111–D112、D127–D128

## 做了什么

| 变更 | 说明 |
|------|------|
| `references/case-schema.md` | Schema、事实分层、evidence 字段、交付状态、目录约定 |
| `scripts/case.example.yaml` | 扩展为 schema_version 2 示例（含 evidence / confirmations / 待核实） |
| `references/workflow.md` | 对应改为**五级**（含待核实）；输出目录 `01_提交材料` / `02_过程资料` |
| `reference.md` | 分级表增加待核实 |
| `build_review_docx.py` | 待核实与弱/无一样强制终稿「—」 |
| `check_consistency.py` | 待核实不得带正式 domestic_0 |
| 测试 | fixtures 17/18/19；validate_case 完成态证据门；静态 v2_case_schema / v2_output_dirs |
| `SKILL.md` | 产出路径与 case-schema 索引 |

## 测试结果（实测）

```text
python3 scripts/tests/run_skill_tests.py
# 期望：全部 PASS（含 19 fixtures）
```

**非**真实 Agent 评测。

## 未解决问题（转入阶段 04）

1. 生产校验仍未覆盖层次/学分/完成态等全部 MUST（阶段 04 统一模块）。  
2. `build_review_docx` 尚未在生成前强制跑完成态/证据门。  
3. Agent 运行时是否自动写 case.yaml → 待阶段 05 观察。
