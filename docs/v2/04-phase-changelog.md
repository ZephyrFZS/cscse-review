# 阶段 04：校验与文档生成 — 变更记录

- 日期：2026-12-07
- 依据：D131–D134、D090、D133

## 做了什么

| 变更 | 说明 |
|------|------|
| `scripts/case_validate.py` | 生产/测试**统一**校验逻辑（层次、目录来源、学分、弱/待核实映射、窗口、禁用词、完成态证据、课号、生成后文本） |
| `check_consistency.py` | 复用共享模块；新增 `--strict` / `--test-catalogue` / `--require-allowed` |
| `build_review_docx.py` | 默认 `--strict` 生成前闸门；失败不写终稿；`--allow-draft` 写出「草稿_」标注件；生成后抽检 |
| `fetch_unsw_handbook.py` | 结构化失败（HTTP / 无 NEXT_DATA）；批量失败 exit 1 + 向用户要大纲提示 |
| `references/workflow.md` | 三阶段校验表写入第 7–8 步 |
| 测试 | fixture **20** `build_block`；静态门 shared_validate / build_strict / three_stage |

## 测试结果（实测）

```text
python3 scripts/tests/run_skill_tests.py
# 期望：全部 PASS（含 20 fixtures）
```

**非**真实 Agent 评测；**非**留服结果预测。

## 未解决问题（转入阶段 05）

1. 最终产物层（docx 内容断言样例集）与真实 Agent 对照评测未做。  
2. PDF 自动生成仍为环境可选，无强制脚本。  
3. 官方链接外网抽检、国内办公 Agent 适配 → 阶段 06/07。
