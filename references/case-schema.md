# 案例数据 Schema（Agent 维护，用户无需手写）

> D073–D074、D111–D112、D127–D128、D091。具体字段可按个案增减；**不要**让用户理解 YAML。  
> 建议路径：工作区 `复核材料/02_过程资料/case.yaml`（或会话约定文件）。

## 交付目录约定（D031）

```text
复核材料/
├── 01_提交材料/     # 复核理由、个人陈述 DOCX/PDF、提交说明、拟上传清单
└── 02_过程资料/     # case.yaml、证据摘录、原始培养方案副本、检索笔记
```

## 事实分层（D074）

| 类型 | 含义 | 写入位置建议 |
|------|------|----------------|
| `fact` | 有原始材料支撑的已核实事实 | `facts[]` 或字段 + `evidence_ids` |
| `user_claim` | 用户口述、尚未核材料 | `claims[]`，`verified: false` |
| `inference` | AI 分析结论（对应强弱、专业建议） | `inferences[]`，不得冒充 fact |
| `missing` | 已知缺口 | `missing[]` |

## 推荐顶层字段

```yaml
schema_version: "2"
degree_level: 硕士          # 本科/学士 | 硕士 | 博士
delivery_status: 草稿       # 草稿 | 待确认 | 已完成 | 部分完成
execution:
  phase: "6_mapping"        # 当前进度简写
  blocked_by: []            # L3/L4 原因
confirmations:
  target:                   # 确认点 A
    confirmed: false
    at: ""
    summary: ""
    fingerprint: ""         # 用户确认时写入 compute_target_fingerprint()
  package_risk:             # 确认点 B
    confirmed: false
    at: ""
    summary: ""
    fingerprint: ""         # 用户确认时写入 compute_package_fingerprint()
risk_flags: []              # 可选；变更会改变 package 指纹
short_program:              # 可选；正式生成时 official_short/early_completion 须有 note
  kind: ""                  # official_short | early_completion | unknown
  note: ""
delivery_manifest: []       # 见下；生成前只查 phase=pre，生成后查 phase=post
output_dirs:
  submit: "复核材料/01_提交材料"
  work: "复核材料/02_过程资料"
# … applicant / request / foreign / domestic / mappings / courses …
evidence: []                # 见下
facts: []
missing: []
```

> 校验 CLI / 测试夹具里的 `purpose` ∈ {data,draft,prepare,final} 是**闸门用途**，与业务「申请用途」文案（如考公）不同；业务用途写在陈述/`request` 叙述中，勿与闸门字段混用。

### evidence[]（轻量，按需填）

| 字段 | 说明 |
|------|------|
| `id` | 如 `E01` |
| `type` | transcript / certificate / handbook / domestic_plan / user_upload / other |
| `source` | URL 或本地相对路径 |
| `year_or_version` | 适用学年/发布年 |
| `excerpt` | 短摘录（勿存整份成绩单隐私） |
| `locator` | 页码/段落/课号行 |
| `status` | `verified` \| `unverified` \| `conflict` |

### mappings[].strength（五级）

`强` \| `中` \| `弱` \| `无` \| **`待核实`**

- 终稿对比表：仅 **强/中** 可填国内课名；`弱`/`无`/`待核实` → **「—」**  
- N/M 统计：M **只含强+中**（待核实不计 M）

正式生成前按以下字段留证，旧案例在恢复时补核，禁止补造既往确认。

* eligibility 记录 certificate_id、policy_id、checked_on（ISO 日期）、previous_review（true / false / null）和 history_source（用户答复或记录位置）。认证书证据记 issued_on、locator，与 applicant.cert_date 相同。review_policy 证据记实际打开的留服 HTTPS 原文、摘录和条款。资格由 eligibility_status 结合运行当天计算；旧 cert_within_12_months=true 单独无效。
* 课程课描 evidence 记 role=course_content、course_code、excerpt、locator。转入行给 record_kind=block_credit 或 transfer；用原校书证或正式抵免逐课明细（type=transcript 或 transfer_detail，role=prior_study_record），与原校课描用同一个 source_course（原校、学年、原课号或原名）绑定。获得学分的个人证明和 RPL 政策分别记录。原修明细是内容依据，勿将其学分再次加到 courses。
* schema 3：有已核课程或培养环节的国内学校，记录 domestic[].statement_programme（用该校官方方案中的具体专业或专业方向）。personal_statement 第三段点名每校及其具体专业/方向，用已核对照概括相似度，不强制逐课列举或各自成句。生成器不自动填事实。
* 新案 schema_version: "3"：正式国内方案证据填写 student_scope=domestic_students 或 mixed，附 student_scope_locator。mixed 中每门可计课另在 domestic_course_titles 中填写 domestic_eligible: true 和 scope_locator；停开填 offered: false。外国学生专版、适用对象未核实的方案不得用于覆盖。旧案允许缺这些字段，但明确不适用的旧案不计覆盖。
* 国内方案记录 access=original 或 verified_copy，后者须有 original_source。记录 source、year_or_version、applicability、excerpt 和 locator。只能看到索引则 access=index、status=unverified。逐校课程条目仍须 AI 读原文核对。
* 有效单元格保留 domestic_evidence_ids，另写 column_reviews，如 `{"0":{"kind":"course","strength":"中","overlap":"双方均覆盖事务隔离级别，国内课另含分布式提交"}}`。overlap 应写双方证据的实际比较。逐校仅课程级进入课程表。仅环节或方向相关的单元格写「—」，环节能力另记 modules / goal_comparison。强/中行须至少有一校满足条件。更新方案后重算 N/M 及 B。

### delivery_status 与终稿

| 状态 | 含义 |
|------|------|
| 草稿 | 有缺失、未确认或未过校验 |
| 待确认 | 核心材料齐，待确认点 B |
| 已完成 | 确认点 A/B 完成，MUST 校验通过，关键 evidence 为 verified |
| 部分完成 | 客户端/资料受限，已说明降级 |

将 `delivery_status` 标为 **已完成** 时：至少应有认证书与成绩单相关 evidence（`type` 含 certificate/transcript 或等价），且**各自** `status=verified`，确认点 A/B 为 `confirmed: true`（脚本可检查）。

`build_review_docx.py` 默认按 **正式闸门**（`purpose=final`）检查确认与证据，**不**因「未标已完成」而跳过检查；`delivery_status` 为草稿时只允许标注草稿输出；待确认/部分完成在真实 A/B 和正式闸门通过后可生成正式 Word，但不代表整包完成。强/中对应须同时具备**国外课描类**与**各有效国内列的培养方案类** verified 证据（成绩单只证明修读，不替代课描/方案）。

### 确认指纹（V22-05）

程序用当前案例**重算** SHA256 前 16 位，与绑定指纹比对；**不信任**仅同时改写的自报字符串。

| 函数 | 绑定位置 | 变更即失效 |
|------|----------|------------|
| `compute_target_fingerprint` | `confirmations.target.fingerprint` | 层次/目录码/学科名/目标全称/学位类型/跨门类/**申请用途** |
| `compute_package_fingerprint` | `confirmations.package_risk.fingerprint` | **当前目标指纹**、对照校及方案版本、映射、转学分/短学制、N·M/学分预填、`risk_flags` |

```yaml
confirmations:
  target:
    confirmed: true
    fingerprint: "8f5736066e547af1"   # = compute_target_fingerprint(case)
  package_risk:
    confirmed: true
    fingerprint: "75d4d9f8626b7eaa"
```

旧版明文 `target_fingerprint: "硕士|…"` **已废弃**，不得凭空补写为已确认。

### delivery_manifest

| 字段 | 说明 |
|------|------|
| `name` / `path` | 逻辑名或相对路径 |
| `required` | 是否必需 |
| `present` | 自报是否存在（生成后以真实文件为准交叉检查） |
| `phase` | `pre`=生成前置（缺则阻断正式生成）；`post`=生成后整包验收（不得把本次待生成 Word 当成 pre） |

**Word 合格 ≠ 整包完成：**

- 生成阶段常用 `待确认`；**不要**为出 Word 提前假报 `已完成` / `present=true`。
- `delivery_status=已完成` 表示整包验收通过：清单须覆盖角色 `review_reason` / `statement` / `submit_guide`（可用 `role` 或名称推断）；真实文件由 `validate_delivery_files` 检查（非空、非目录、可读；路径避免「复核材料」重复拼接）。
- Word 正文通过但整包缺件：保留 Word，报 `PACKAGE_INCOMPLETE`（退出码 2），状态用「部分完成」，不得宣称可交全包。
- 目录结论须 `catalogue_evidence_id` 指向 **catalogue/目录类** verified 证据；仅 `catalogue_checked=true` 不足。

### mappings 证据（V22-02/03）

- `evidence_ids`：至少含 handbook（或等价课描）+ 覆盖有效国内列的 `domestic_plan`
- 可选 `domestic_evidence_ids: {"0":[E10],"1":[E11]}` 精确到列
- 仅强/中且国内列非「—」计入 M；空国内列的强/中在 final 失败且不计 M

### 表格综述和附件状态

可选 goal_summary 用于简述培养方案共同点及重要差异。attachments 支持 name、path（相对材料包根）、url、supports（该附件支持的论据或定位）。附件与提交说明分开管理，不写进对外 Word。生成器读取文件可用性，证明内容由 Agent 核查。

国内逐课证据需标 role=course_content，domestic_courses 列出该摘录实际覆盖的国内课名称（与课程表格原值一致）。须定位具体教学主题。仅列名的方案仍可支持项目或课程设置事实，不能作为逐课内容证据。

### 授予日期、教学内容与用户答复

原校课描用现有年份、出处和定位字段记录实际修读学年及版本适用依据；国内对照记录最新适用的官方版本，不要求与原校修读年相同。只能定位到不明适用性的替代年份时，不填成已核实的正式课程对应。论文作为修读原始记录可保留并核算学分，作为培养环节说明，不计入课程对应 M。对外陈述的主要结论回查对应行与原文，不从单条证据扩推。

可省略未知授予年份。确需写入时，applicant.award_evidence_id 指向本人书证中的授予日期证据，填 type=degree_certificate、award_record 或确有该字段的 certificate/transcript；用 awarded_on、摘录和定位记录。认证出具日、项目或课程年份、编号不能代替。正反核对所有对外文件中新出现的个人事实。

教学内容比较的 column_reviews 记录 domestic_quote，从课级原文核对具体教学主题。课名型比较须标 basis=official_title；在已核同校培养方案 evidence 的 domestic_course_titles 中按确切课名保存 {locator, excerpt, code?}，摘录含课名及已写课号。只据课名时不能写成课描证明。逐校人工语义判断不可省。 仅用于筛选学校、排名、双一流名单或排除记录的证据标 audience=internal，继续保留在过程案例中。对外 Word 只渲染实际调用的事实、目录、培养方案、课程与环节证据；把明确的论据引用写在 evidence_ids 等既有字段，避免只贴链接。

同一份官方培养方案若同时支持项目适用性和该课教学内容，可用同一个 evidence ID 作两种依据，不要求第二份文件。覆盖多门课时，在该证据的 domestic_course_excerpts 中按确切课名分别记录 locator 与 excerpt，两者必须定位至对应课程的教学内容。逐格 domestic_quote 必须来自该课程的摘录，不能借用同文件的其他课程；只有课名但语义明确并与原校主要议题实质重合时，单列课名型相似；泛名或仅词面相似不计。方案当前适用性未核实时，在现有 applicability 字段写「待核：版本适用性」，不要标 verified；同校的课级证据也不得被提升为正式证据。仅记录发布年份或有招生计划，不证明旧版课程仍适用。旧案新增或更换这类证据后，重新取得确认点 B。

A/B 各自保存真实 user_reply 原话、at 和可在该会话定位的 request_ref、reply_ref（事件 ID 或轮次锚点）。脚本检查记录完整性，不能认证消息身份。只能在观察到本轮实际用户答复后保存。工具显示已回答但无法观察用户原话及来源时，退回普通对话明确停问，并结束当前回复；不得自填。


### CLI 阶段与生成字段（集中整改）

- `--stage data`：材料整理；`--stage prepare`：B 前就绪，核查正式证据、正文、A，只不要求 B；`--stage final`：B 后正式生成；`--stage package`：final 加真实整包文件。prepare 通过不授权生成终稿。
- Agent 从用户原始材料维护 YAML。草稿结构见 `scripts/case.example.yaml`，完整字段演示见 `scripts/case.complete.example.yaml`；后者全部合成，不可照抄事实、来源或确认记录。
- `courses[]` 保留原始课程顺序、名称、真实课号（如有）、学分；`mappings[]` 用同一真实课号关联。无课号时留空，以同一原文名称（`title_en` 或 `title` 或 `title_zh`）关联；证据用 `course_name` 写该原名，禁止制造代码。N/M 和 Word 使用同一原始身份。
- 课程说明写 `mappings[].desc`（可与 `courses[].desc` 同源）：**只写已核或成绩单可见的教学主题（中文为主）**。国内无对应时格内写「—」，**不要**在 `desc` 写「不作对应 / 不勉强 / 缺课描故…」；缺口记 `missing[]` 或 `02_过程资料` 笔记。有对应必须写真实重合主题，不用翻译课名冒充内容。
- 环节表 `modules[]` 使用 `name`、`source`、`desc`、`domestic_0` / `domestic_1`；`desc` 同为环节内容说明，禁止评测元数据（如「合成摘要题」）与操作备注。`source` 为简短出处与定位。**本/硕 `modules` 不单独成 Word 章**（并入目标表「实践与研究环节」）；仅博士渲染「培养环节对照」。
- `goal_comparison` 是逐行列表，每行为 `[对比项, 国外内容, 国内A, 国内B]`，不是字典。正式稿 **MUST** 含 6 项标签：开设单位、培养目标、专业方向、学分与学制、核心课程领域、实践与研究环节（禁止「项目/层次/学科归属/核心训练」替代）。`goal_summary` 基于表内证据归纳培养目标、专业方向及核心课程领域的相似点，简述重要差异，末句明确得出相似程度及其范围（中文）；禁止「课名层面线索」「保留为—」等评审句。
- `personal_statement` 为对外申请书（三点式），禁止过程语与合成评测口吻；**本硕同骨架同密度**（含授予年月、归属培养要点、N/学分与方向、点名有据主题）；博士侧重研究与环节；**无转学分则不写转学分句**，禁止「无转学分」类否定表述。
- `attachments[]` 用 `{name, path, url, supports, required}`；path 相对材料包根；必要附件标 required=true，缺失时整包不通过。不能把网页链接标成已取得文件。
- 输出文件相对路径统一从 case 所在材料包根解析（case 在 02_过程资料 时取上级）。不随运行目录改变。

生成字段须保留附件已有个人信息：姓名写 `applicant.name_zh` / `name_en`，认证编号写 `applicant.cert_no`，认证出具日期写 `cert_date`，原认证专业写 `original_major`。读到认证书后立即写入（见 workflow §1.4），不要只记在笔记或陈述里却漏进 YAML。不要把已有字段丢弃，也不要因示例而照抄姓名、日期或编号。可保留原有脱敏值；未知时留在草稿。正式 `prepare`/`final` 检查姓名及编号是否存在；草稿封面缺项显示「【缺项】」，不以默认值代填。

课程对比展示学分从原始 courses 项取，不采用映射行的覆盖值。可在 foreign.credit_unit 标明官方单位（例如 SCQF、UOC）；只在本表全部学分明确且相同时合并为表前一句。

国内正式课表要保留课名、已有课号及官方学分。在同一条 domestic_course_titles 项中，credits 必须和 credit_header 所标明的学分列一致；credit_header 和 excerpt 分别是同表表头及该课程原行的逐格转录，用竖线分隔，二者都按同样文本收入所引用证据的 excerpt。无法定位学分时留空，不从学时或本校惯例推断。此字段也适用于课描型对应。

本科、硕士的课程对比表只列授课课，论文保留在原始学分记录，单列培养目标中「实践与研究环节」。表前说明原校单位、两校官方培养方案全名及版本；表下用一段「说明」合写授课小计、论文另计和原校总计；不手动逐条换行，不重复列课程来源，不混入国内学分。只有实际有转学分才写计入额度、来源（已核实可在原始行写 transfer_source_school），明确已包含在合计，避免重复；无则不提。

对外 Word 的正文和目录均不设「提交附件清单」。实际附件、独立提交说明、必需附件和材料包核验保持不变。

授课型正式选校先过最低证据关，再按核心课覆盖与证据质量排序。以原始实修清单按课程去重，论文、通识及无逐课记录的打包学分不充数；每所学校按自身可核的实质主题或内容对应独立计数。一共 2–4 门可计授课时每校至少 2 门，5 门及以上时每校至少 3 门；不足两门不强出双校正式表。两所必须是不同学校，不能合并凑数，也不要求在相同课程行。80% 仍是优先参考，50% 仍是试跑参考；同等条件下第二校优先补核心主题或加强证据，不为凑数重复列弱方案。每校定向核查一轮，不足即换校；找不到两个合格方案则留草稿，不进确认 B、不出终稿。计数是内部规则，不写进对外材料，也不是留服标准。研究型继续使用培养环节证据判断。

测试或演练场景必须在 case 标记 synthetic_fixture: true，仅出草稿；封面必须明确「合成测试、不可提交」。个人陈述正文按正常申请材料的文体写真实可核的学习内容和复核请求，不写测试样本、测试编号、模拟认证等过程字样；无真实身份或证书时不要编造，也不要把代号塞进正文。校验发现此类正文泄露，草稿和终稿都停止生成，回到陈述生成步骤修正，不能只删封面标识或手改 Word。

原校课描须按实际修读学年逐课建清单；先查同年官网课页，入口读不到再定向查同年官方 PDF 对应页、官方课程档案或可归属且有明确适用学年的可靠官方副本；搜索摘要、课程标题或当前版不能冒充已读当年原文。对每条分别登记已核实、入口无法访问、版本不适用、已核实但摘要缺失。缺原校资料时草稿明确标注原校原因，国内列留空，不把它判断成国内没有课或贸然换校。已经核到课程内容，即使没有合适的国内对应也照常显示原校摘要。一次汇总所有缺口、按学年批量补查，不在运行一半时把草稿当作检查通过。诊断只留在校验输出和过程资料，不把命令行报错、计数或测试说明放入对外材料。
