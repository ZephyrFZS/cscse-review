---
name: cscse-review
description: >-
  仅用于留服（CSCSE）国外学历学位认证复核中的「补充一级学科/专业学位类别」与「专业或学科名称更正」：
  整理复核原因、个人陈述、境内外培养方案与课程对照；目标模糊时可给有证据的目录内候选（仅参考）。
  覆盖学士/本科、硕士、博士。不用于信息笔误、学习地点/合作办学标注、证件信息等非专业类复核。
  用户提到留服专业复核、一级学科补充、专业名称调整、CSCSE re-evaluation 专业相关，
  或输入 /cscse-review 时使用。兼容 Cursor Agent、OpenAI Codex、Claude Code。
metadata:
  short-description: 留服专业/一级学科复核材料（本/硕/博）
---

# 留服认证复核（CSCSE Review）

使用者说明见 [README.md](README.md)。本文件是 **Agent 核心指令**（精简）；细则按需加载 `references/` 与根目录知识文件。

## 定位与范围

**材料准备为主，专业归属建议为辅。** 用户决定最终目标；AI **不保证**复核通过，不承诺认证书版式。

| 做 | 不做 |
|----|------|
| 补充/调整**专业领域或专业名称**（目录内；本/硕/博） | 姓名、证件号等**信息笔误** |
| 理由、陈述、同层次培养方案与课程/环节对照 | **学习地点、合作办学、授课模式**标注 |
| 目标模糊时给有证据的目录内候选（仅参考） | 首次认证、查验真伪；预测成功率 |

非专业类诉求：说明本 skill **不覆盖**，请用户走留服系统对应入口，**不要**套用课表对照流程。

## 运行环境

| 客户端 | 技能目录 | 说明 |
|--------|----------|------|
| Cursor / Codex / Claude Code | `~/.cursor|codex|claude/skills/cscse-review` | 文档化主路径；脚本与测试在作者环境可跑 |
| WorkBuddy 等国内办公 Agent | 见 [references/client-adapters.md](references/client-adapters.md) | **候选**；端到端兼容**未宣称** |

- 提问用普通对话。脚本：`scripts/`；缺 `python3`/联网/Word 时读 client-adapters **降级**，不假装校验已过。  
- 产出：`复核材料/01_提交材料/` + `02_过程资料/`（case.yaml 见 [references/case-schema.md](references/case-schema.md)）。

## MUST（强制 — 违反则不得交付终稿）

1. **12 个月内、仅 1 次、免费**；提交前告知机会只有一次。  
2. **不写成绩**进对比材料；终稿对比表/陈述**不得出现**「强」「中」「弱」「待核实」分级字样（五级仅内部；统计时 M **只含强+中**；待核实/弱/无正式栏为「—」）。  
3. **不编造课号/课描/目录外学科名**；课号须能在成绩单或录取/转学分证明原文找到；打包学分不得写成「成绩单已列分课课号」。  
4. 对应牵强写「—」，不强凑；**禁用「高度一致」「完全等同」**等满格与结果预设措辞（全文见 `templates.md` 生成禁用词）。  
5. 目标名称：`目录正式名（国外专业直译）`（**国外专业直译**进括号）；禁止承诺「证书将显示代码」；认证书通常**不展示**国内**代码**。  
6. 名称须来自教育部**最新**目录；**禁止**臆造；跨**门类**默认不宜，用户坚持须书面风险并**确认**后才继续。  
7. 国内对照：原则上**双一流**池内；**不得**为凑数擅自降到池外普通校（硬约束）。选校数量与排序见 SHOULD。  
8. 完整流程两个强制确认点未完成 → **不生成终稿**（可注明草稿）。  
9. 隐私最小化；真实材料不写入公开仓库。  
10. 首次已交材料一般不重传；上传格式**以系统提示为准**。

规则分级：以上为 MUST。  
**SHOULD（默认可解释例外）：** 排序 985→211→其他双一流；**默认 2 所**（证据不足/争议大/用户要求可加第 3 所）；专业明显更匹配时可优先；检索优先核心课。  
**MAY：** 陈述三点式结构等。

## 两个强制确认点（D013）

常规完整流程 **仅**下列节点必须停问并得到用户明确回复；其余由 Agent 自主推进，缺口按 [references/exceptions.md](references/exceptions.md) 合并询问。

| 确认点 | 时机 | 用户确认内容 |
|--------|------|----------------|
| **A. 目标专业与诉求** | 目录核查（及必要时模糊推荐）之后、大规模培养方案/课程对照之前 | 学历层次、目标全称（D2）、用途、是否跨门类 |
| **B. 材料方案与风险** | 对应完成且一致性核对通过后、生成 Word 之前 | 对照校、N/M、转学分/短学制要点、目录来源、**风险摘要**；再次声明不保证通过 |

确认点 B 即原「生成前风险摘要（H3）」；未确认不进入生成。

## 主流程（调度）

先锁定 `degree_level` ∈ {本科/学士, 硕士, 博士}，国内方案必须同层，禁止混用。

1. 意图识别：完整流程 / 单项任务 / 恢复修改（单项只做必要前置）。  
2. 渐进收集：优先认证书 + 成绩单；转学分、短学制、博士研究材料按需触发；**已获取的信息不得重复询问**。  
3. 目标路径：  
   - **明确**：目录核查 + **轻量**原专业/核心课匹配风险提示（明显不匹配先告知）→ **确认点 A**（不提前全量检索）。  
   - **模糊**：读 [references/fuzzy-target.md](references/fuzzy-target.md)，用户一次选定并完成 A。  
4. 正式检索与对应：读 [references/workflow.md](references/workflow.md) 第 3–6 步；国外入口优先 [qs300-course-sources.md](qs300-course-sources.md) **预存**链接（**不是**认证论据）；匹配失败按 [exceptions.md](references/exceptions.md) **L1–L4**。  
5. 核对（`check_consistency.py --strict` / `case_validate purpose=final`）+ **确认点 B** → 生成（`build_review_docx.py`）→ 复查上传提醒。  

卡住时：关键事实不足 → L3/L4；客户端缺能力 → 降级（部分完成），**不要**用程序规则冒充语义真实性，也**不要**在无脚本时声称「校验已通过」。

## 按需加载索引（D126）

| 场景 | 打开 |
|------|------|
| 执行细则（材料、目标 D1/D2、学分、检索、选校、对应、核对、生成、上传） | [references/workflow.md](references/workflow.md) |
| 案例 Schema、证据字段、交付状态 | [references/case-schema.md](references/case-schema.md) |
| 异常 L1–L4、恢复 | [references/exceptions.md](references/exceptions.md) |
| 目标模糊推荐 | [references/fuzzy-target.md](references/fuzzy-target.md) |
| 官方入口 vs 产品经验、目录链接、审核清单、维护约定 | [reference.md](reference.md) |
| 文书模板与生成禁用词 | [templates.md](templates.md) |
| 课描检索方法 | [course-sources.md](course-sources.md) |
| QS 高校 handbook 预存链接 | [qs300-course-sources.md](qs300-course-sources.md) |
| 虚构样例 | [examples.md](examples.md) |
| 脚本与测试（含统一校验 `case_validate`）；`case.example.yaml` 给**通用**培养目标表骨架（开设单位→实践与研究环节）与有效填写句式，勿只写两三行、勿照抄示例当事实 | [scripts/](scripts/)、[scripts/tests/](scripts/tests/)、[scripts/case.example.yaml](scripts/case.example.yaml) |
| 评测（L1–L3；L4 跑法见 l4-runbook） | [docs/v2/evals/](docs/v2/evals/) |
| V2 实施总进度 | [docs/v2/PROGRESS.md](docs/v2/PROGRESS.md) |
| 客户端能力矩阵与**降级**（无网/无脚本/无 Word） | [references/client-adapters.md](references/client-adapters.md) |

官方依据入口与目录核查方法见 `reference.md`；分层次写法见 `templates.md`。

## 知识时效（摘要）

- 资格/时限、目录正式名、上传格式：按需打开官方来源核对，不假装已核实。  
- 课描优先实际修读年份 handbook；不能匹配须声明替代年。  
- 预置链接失效：换官方入口或向用户要；并记维护建议（见 `reference.md` 维护约定）。
