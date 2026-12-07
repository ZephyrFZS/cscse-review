# V2.4 最终可靠性收尾与产品验收记录

- 任务书：`cscse-review-v2.4-final-acceptance-plan.md`
- 产品依据：D001–D159（未改）
- 审查基准：V2.3.0 / `46d1417199ecf956664b39aadf22b8674658efb5`
- 本轮发布：仓库版本 **v2.4.0**（推送与 tag 以 GitHub 实际为准）
- 确定性回归：

```text
python3 scripts/tests/run_skill_tests.py
Summary: 97 passed, 0 failed, 56 total
```

## 五层结论（不得混谈）

| 层面 | 状态 |
|------|------|
| ① 代码（V24-01～04） | ✅ 已修复并有负向 fixtures 50–56 |
| ② 确定性测试 L1–L3 | ✅ 97/56 |
| ③ 真实 Agent L4 A/B/C | ❌ **未完整执行**；标准数据集与操作清单已就绪 |
| ④ 客户端兼容 | ◐ Cursor 文档+脚本；WorkBuddy/Qoder **未实测** |
| ⑤ 产品价值实证 | ❌ 无完整对照指标，**不得宣称**相对普通 AI/V1 已验证优势 |

---

## 阶段 0 复现

| ID | 成立？ | 证据 |
|----|--------|------|
| V24-01 | ✅ | 仅 Word 清单可通过；`复核材料/` 双重拼接；生成曾依赖假 `已完成`/`present` |
| V24-02 | ✅ | `catalogue_checked` 可替代；成绩单可当目录 ID；covers 可盖过学校冲突（已部分）；年份可当定位 |
| V24-03 | ✅ | 关键证据 status/摘录未进 package 指纹 |
| V24-04 | ✅ | 无 note 的 `mappings_only` / 空壳 `research_track` 可跳过 courses |

---

## V24-01～04 修复摘要

| ID | 实现要点 | 测试 |
|----|----------|------|
| 01 | 整包角色 review_reason/statement/submit_guide；路径去重拼接；生成不依赖假已完成；PACKAGE_INCOMPLETE→部分完成 | 50；路径单测；build 行为 |
| 02 | 目录须 catalogue 类证据+定位；学校冲突优先于 covers；定位不含「仅年份」 | 51–54 |
| 03 | package 指纹含关键课描/方案/目录 status+摘录 | 55 |
| 04 | mappings_only 须 note；research_track 须 modules/研究证据；授课完整流程须 courses | 56 |

---

## V24-05 数据集

| 案例 | 路径 | 状态 |
|------|------|------|
| E01 | `docs/v2/evals/datasets/E01/`（agent_input + sealed_reference + SCORE） | ✅ 可执行输入已备 |
| E05/E06 | `datasets/E05`、`E06` | ✅ 最小包 |
| E02–E04 | — | ⬜ 扩展未做（按任务书顺序可后补） |

密封参考与 Agent 输入已隔离。

## V24-06 L4

- 操作清单：`docs/v2/evals/operator-checklist-v24.md`
- 既有 E05 smoke（V2.2 commit）**保留且不升格**为 V2.4 验收
- 本轮未在独立会话跑满 E01×A/B/C（需用户按清单执行）

## V24-07 客户端

见 `references/client-adapters.md` V2.4 表。WorkBuddy/Qoder 阻塞：无本机客户端/账号。

## V24-08

文档已更新；**未推送**。后续迭代应基于真实跑失败与用户反馈，停止无边界静态扩张。

## 主要改动文件

- `scripts/case_validate.py`、`build_review_docx.py`、fixtures **50–56** 及既有夹具回填
- `docs/v2/evals/datasets/**`、`operator-checklist-v24.md`
- Schema / exceptions / client-adapters / case.example / 本文件
