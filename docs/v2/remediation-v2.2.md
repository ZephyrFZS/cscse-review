# V2.2 可靠性修复验收记录

- 任务书：仓库外 `cscse-review-v2.2-remediation-plan.md`
- 产品依据：`cscse-review-v2-product-plan.md`（D001–D159）
- 审查基准：V2.1.0 / commit `1a4da6874a94297ea97131e46e4646f0cdaefe76`
- 本轮发布：仓库版本 **v2.2.0**（推送与 tag 以 GitHub 实际为准）
- 确定性回归（本机实测）：

```text
python3 scripts/tests/run_skill_tests.py
Summary: 81 passed, 0 failed, 40 total
```

## 分层结论（必须区分）

| 层级 | 状态 |
|------|------|
| 代码实现（V22-01～09） | ✅ 已落地于本工作区 |
| 确定性脚本 / CLI / 产物测试 | ✅ 81/40 全绿 |
| 真实 L4 Agent 评测（V22-10） | ❌ **未执行**（阻塞见下） |
| 客户端兼容实测（V22-11） | ❌ **未执行**（阻塞见下） |

---

## 阶段 0：基线与复现

| 项 | 结果 |
|----|------|
| HEAD 相对 `1a4da68` | 本轮在未提交改动上修复；基准行为仍可对照 V2.1 |
| 复现 V22-01 | ✅ partial / no_course_codes / require_critical / blocked_by / 非法 delivery 可绕过或未拦 |
| 复现 V22-02 | ✅ 强对应仅成绩单 / 缺国内方案可通过 |
| 复现 V22-03 | ✅ 强但国内全「—」仍可计口径松散 |
| 复现 V22-04 | ✅ 缺陈述/Builder 提示可进正式路径风险；delivery 草稿可写未标终稿 |
| 复现 V22-05～09 | ✅ 旧指纹/学分静默/清单自报/expect_error 可省略等成立 |
| V22-10/11 | 环境不具备真实多端 Agent 与国内客户端实测 → 记阻塞，不伪造 |

---

## 任务逐项

### V22-01｜正式生成条件绕过（P0）

| 字段 | 内容 |
|------|------|
| 问题是否成立 | ✅ 成立（已复现） |
| 实现 | `case_validate`：完整 Word 正式闸门不因 `task_type=partial` / 自报 `no_course_codes` / `require_critical_evidence:false` 豁免；校验 `blocked_by`、非法 `delivery_status`；`build_review_docx` 始终 final 闸门，非「已完成」强制草稿标注并打印原因 |
| 产品决策 | D012–D015、D036–D042、D060、D091、D118、D131–D133、D143 |
| 测试 | fixtures **33/34/25/20/37**；全量 81 通过 |
| 未决 | 无（代码层） |

### V22-02｜双方证据关联（P0）

| 字段 | 内容 |
|------|------|
| 问题是否成立 | ✅ |
| 实现 | 强/中须 handbook（课描）+ 各有效国内列 `domestic_plan`；禁止仅成绩单/仅 note；修正 fixture **24** |
| 产品决策 | D024–D028、D074–D075、D094–D115、D122、D132–D133 |
| 测试 | **35** transcript-only；**26/27**；artifact **24** |
| 未决 | Agent 真实打开来源仍靠 L4 |

### V22-03｜匹配等级与有效 M（P0）

| 字段 | 内容 |
|------|------|
| 问题是否成立 | ✅ |
| 实现 | `mapping_effective_domestics` + `compute_nm`；空国内强/中 final 失败且不计 M；生成器仅输出有效强/中课名 |
| 产品决策 | D016–D028、D109–D115、D121、D132 |
| 测试 | **36**；**31** |
| 未决 | 无 |

### V22-04｜正式文书完整性与失败隔离（P0）

| 字段 | 内容 |
|------|------|
| 问题是否成立 | ✅ |
| 实现 | final 缺 `personal_statement` 阻断；`PLACEHOLDER_RE` 覆盖 Builder「请在 case.yaml」；后置失败隔离 `不合格_`/`草稿_` 并重写草稿正文；不覆盖已有终稿 |
| 产品决策 | D086–D092、D118、D132–D134、D143 |
| 测试 | **37** build_block；artifact **24** postcheck |
| 未决 | PDF/分页渲染深检仍人工 |

### V22-05｜确认指纹（P1）

| 字段 | 内容 |
|------|------|
| 问题是否成立 | ✅ |
| 实现 | `compute_target_fingerprint` / `compute_package_fingerprint`（SHA256 前 16）；比对绑定指纹；可选 `risk_flags`；废弃明文自报依赖 |
| 产品决策 | D012–D015、D036–D042、D123、D127–D128 |
| 测试 | **30** 目标指纹；**38** 方案指纹 |
| 未决 | 「用户是否真确认过」靠对话评测 |

### V22-06｜学分与 N/M（P1）

| 字段 | 内容 |
|------|------|
| 问题是否成立 | ✅ |
| 实现 | `compute_credit_stats` float + 重修归组；非法学分报错；N 优先 `courses[]`；M 有效强/中去重 |
| 产品决策 | D024–D028、D043–D048、D115、D121、D132–D133 |
| 测试 | **29/31/39** |
| 未决 | 无 |

### V22-07｜材料包文件验收（P1）

| 字段 | 内容 |
|------|------|
| 问题是否成立 | ✅ |
| 实现 | `delivery_manifest`：`phase=pre` 生成前；`phase=post` 生成后 `validate_delivery_files`；present 与存在性交叉 |
| 产品决策 | D029–D035、D057–D064、D086–D093、D128、D132 |
| 测试 | **40** gate=`delivery_files` |
| 未决 | 无 PDF 能力时的降级仍靠客户端文档 |

### V22-08｜指令 / Schema / 示例同步（P1）

| 字段 | 内容 |
|------|------|
| 问题是否成立 | ✅（确认 A 顺序、缺则停与 L 分级、指纹文档等） |
| 实现 | `SKILL.md` 明确目标路径先轻量匹配再确认 A；`workflow`/`exceptions`/`case-schema`/`case.example` 同步指纹、清单、双侧证据 |
| 产品决策 | D005–D007 等 |
| 测试 | 静态路径由 `run_skill_tests` 文档存在性检查；行为靠既有 fixtures |
| 未决 | 官方 12 个月等事实未擅自改写 |

### V22-09｜负向与回归（P1）

| 字段 | 内容 |
|------|------|
| 问题是否成立 | ✅ |
| 实现 | 全部 fail fixture 强制 `expect_error` 命中；build_block 校验 stderr 类别；UNSW `{ok,failed}` 包装兼容 |
| 产品决策 | D137–D140、D143、D146–D147、D159 |
| 测试 | **81 passed / 40 fixtures**（本机） |
| 未决 | 短学制语义行为仍待 L4 |

### V22-10｜L4 Agent 评测（P0 验收）

| 字段 | 内容 |
|------|------|
| 问题是否成立 | ✅ 框架有、结果无 |
| 实现 | **未执行** |
| 阻塞原因 | 本轮会话未获授权启动多客户端真实对话评测；无可用的对照运行环境与脱敏材料批处理窗口；禁止伪造 `agent-results/runs/` |
| 测试 | 无；见 `docs/v2/evals/agent-results/STATUS.md` 仍为未执行 |

### V22-11｜客户端兼容（P1）

| 字段 | 内容 |
|------|------|
| 问题是否成立 | ✅ 文档有、端到端无 |
| 实现 | **未执行** |
| 阻塞原因 | 无 WorkBuddy/Qoder 等国内端实测机时；主路径三端 L4 亦未跑 |
| 测试 | 无；兼容矩阵保持「候选未验收」 |

---

## 主要改动文件

- `scripts/case_validate.py`、`scripts/build_review_docx.py`、`scripts/tests/run_skill_tests.py`
- fixtures `25–40`（含 V22 新增 33–40）及既有负向 `expect_error` 回填
- `SKILL.md`、`references/{workflow,exceptions,case-schema}.md`、`scripts/case.example.yaml`
- 本文件、`CHANGELOG.md`、`VERSION`、`README.md`、`coverage-matrix.md`、`PROGRESS.md`

## 明确不做

- 未推送 remote、未创建 Release/tag（待用户授权）
- 未放宽真实性标准或删除失败用例以换全绿
- 未引入数据库 / 多 Agent / 独立评测平台
