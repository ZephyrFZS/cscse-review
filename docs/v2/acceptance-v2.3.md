# V2.3 可靠性收尾与产品验收记录

- 任务书：`cscse-review-v2.3-acceptance-plan.md`
- 产品依据：D001–D159（未改决策）
- 审查基准：V2.2.0 / `cfab397101b4dcd2119d172cb75cc3e82d5f51a7`
- 本轮发布：仓库版本 **v2.3.0**（推送与 tag 以 GitHub 实际为准）
- 确定性回归（本机）：

```text
python3 scripts/tests/run_skill_tests.py
Summary: 90 passed, 0 failed, 49 total
```

## 五层结论（不得混谈）

| 层面 | 状态 |
|------|------|
| 代码实现（V23-01～04） | ✅ 已落地并有负向回归 |
| 确定性测试 L1–L3 | ✅ 90/49 全绿 |
| 真实 Agent 评测 L4（V23-05/06） | ◐ **案例包与操作清单已就绪**；完整 A/B/C 对照 **未完成**；仅安排/执行有限 C 组 smoke（见 runs） |
| 客户端兼容（V23-07） | ❌/◐ Cursor 文档+脚本 ✅；WorkBuddy/Qoder 等 **未实测** |
| 产品目标「相对普通 AI/旧版有可验证优势」 | ❌ **尚无完整对照数据**，不得宣称效果验收通过 |

---

## 阶段 0 基线

| 项 | 结果 |
|----|------|
| HEAD | `cfab397` 干净；本轮随后本地修改未推送 |
| 基线测试 | 81 passed / 40 fixtures |
| V23-01 复现 | ✅ 未核实课描+已核实成绩单可过；多校可被单校方案覆盖；缺 source/归属未拦 |
| V23-02 复现 | ✅ 空清单可标已完成；目录可当交付物 |
| V23-03 复现 | ✅ 用途未进 A 指纹；B 未绑定 A 目标指纹 |
| V23-04 复现 | ✅ NaN/负值/组内冲突/M∉N 处理不足 |

---

## V23-01｜证据状态与归属

| 字段 | 内容 |
|------|------|
| 是否成立 | ✅ |
| 实现 | 强/中须 **verified 国外课描**；多校须 `domestic_evidence_ids` + school 归属；verified 须 source；课描/方案须 locator/excerpt/版本；已完成须目录可追溯 |
| 决策 | D024–028、D074–075、D108–115、D118 |
| 测试 | fixtures **41–44**；全量 90/49 |
| 未决 | 语义是否「内容支持结论」仍靠 Agent/L4 |

## V23-02｜整包交付

| 字段 | 内容 |
|------|------|
| 是否成立 | ✅ |
| 实现 | 已完成须非空 `delivery_manifest`+post 项；拒绝目录/空文件；Word 通过但整包缺件 → `PACKAGE_INCOMPLETE` exit 2 |
| 决策 | D029–035、D086–093、D132–134 |
| 测试 | **45–46**；artifact 测试创建 stub 文件 |
| 未决 | PDF/分页深检仍人工 |

## V23-03｜确认指纹

| 字段 | 内容 |
|------|------|
| 是否成立 | ✅ |
| 实现 | A 含申请用途；B 绑定 `target_fp`+方案版本+N/M/学分预填 |
| 决策 | D012–015、D036–042、D123、D128 |
| 测试 | **47**；既有 30/38 |
| 未决 | 「用户是否真确认」靠对话 |

## V23-04｜学分与 N/M

| 字段 | 内容 |
|------|------|
| 是否成立 | ✅ |
| 实现 | 拒绝 NaN/Inf/负值；组内冲突报错；M⊆N（有 courses 时）；授课型 final 缺 courses 须声明；正文 N/M 交叉检查 |
| 决策 | D024–028、D045、D075、D115、D121 |
| 测试 | **48–49**；既有 29/31/39 |
| 未决 | 无 |

## V23-05｜六类案例

| 字段 | 内容 |
|------|------|
| 状态 | ✅ 案例包已写：`docs/v2/evals/cases/E01–E06`（虚构） |
| 未决 | 无授权真实材料；作者 UNSW 真案未启用 |

## V23-06｜三组对照

| 字段 | 内容 |
|------|------|
| 状态 | ◐ 操作清单：`docs/v2/evals/operator-checklist-v23.md` |
| 已执行 | C 组 E05 smoke：[`runs/E05-C-cursor-20261207.md`](evals/agent-results/runs/E05-C-cursor-20261207.md)（fuzzy→单次确认点 A；未出终稿） |
| 未执行 | 完整 A/B/C × E01–E06；六项指标无对照基线 |
| 阻塞 | 需独立真人会话跑操作清单；禁止把 smoke 写成全套 L4 通过 |

## V23-07｜客户端

| 字段 | 内容 |
|------|------|
| Cursor | 安装/脚本 ✅；完整 L4 ☐ |
| WorkBuddy/Qoder/豆包 | **未测**（无客户端环境） |
| 矩阵 | 已更新 `references/client-adapters.md` |

## V23-08｜收尾

| 字段 | 内容 |
|------|------|
| 文档 | 本文件；PROGRESS/README/CHANGELOG/coverage/STATUS 已同步意向 |
| 发布 | **未推送**；待用户授权 |

---

## 主要改动文件

- `scripts/case_validate.py`、`scripts/build_review_docx.py`、`scripts/tests/run_skill_tests.py`
- fixtures 19/24/25/30/38 等回填 + **41–49**
- `references/{case-schema,exceptions,client-adapters}.md`、`scripts/case.example.yaml`
- `docs/v2/evals/cases/*`、`operator-checklist-v23.md`

## 明确不做 / 不做假

- 未宣称 L4 或国内客户端验收通过
- 未放宽真实性标准换全绿
- 未引入 RAG/多 Agent/后端
