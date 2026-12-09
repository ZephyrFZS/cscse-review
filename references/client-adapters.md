# 客户端能力与降级

2026-12-09，当前本地候选 2.6.0-rc.3（未发布）；GitHub 预发布仍为 rc.2。正式兼容结论须覆盖安装、触发、知识读取、文件读取、官方检索、脚本、Word 和恢复。逐次记录见开发仓库的 V2.6 验收报告。当前候选的整流程兼容待验证。

| 客户端 | 安装或触发 | 验收范围 |
|---|---|---|
| Codex | 项目 .agents/skills/cscse-review，打开新会话；可选中技能或直接描述需求 | 独立 CLI 实测见本轮记录 |
| 腾讯 WorkBuddy | 专家·技能·连接器 → 技能 → 添加技能 → 上传技能 | 现场版本与实际测试见本轮记录 |
| 阿里 QoderWork | 扩展 → 技能 → 安装技能，按界面上传 SKILL.md 及辅助文件 | 新版端到端待验证 |
| Claude Code / Cursor | 项目 .claude/skills 或 .cursor/skills，每个环境只放一种版本 | Cursor 历史探索性样本，候选版待测 |
| 豆包、扣子、TRAE 等 | 按实际客户端支持的本地文件和技能入口 | 待验证 |

无网时先用已提供的官方副本，记录年份及页码；无脚本时只能说明完成了哪些人工或模型核查；无 Word 能力时交付结构化草稿和清单；无持久化时在会话内给出可保存的进度摘要。关键证据不足继续阻断相关终稿。普通用户可以直接描述目标，详见[起步说明](quickstart.md)。

[腾讯官方说明](https://www.codebuddy.cn/docs/workbuddy/From-Beginner-to-Expert-Guide/Function-Description/Skills-Market) · [QoderWork 官方说明](https://docs.qoder.com/zh/qoderwork/skills)

标准 Word 生成能力不足时，按同一交付结构输出明确标注的 Markdown 草稿。按个案包括个人陈述、必要的培养和课程或环节对照、来源定位、关键证据和附件状态；没有 Word 或分页核查时如实说明。

本轮独立 Codex CLI 已运行 Q08、V07、V04、Q01、Q02、E01 及 E01-negative；生产 Word 路径只完成部分草稿补测，字段与分页仍有缺陷，不能记为完整交付兼容通过。千问办公、WorkBuddy、QoderWork 等未对 rc.2 完成端到端复测。

集中整改实测范围：Codex CLI 0.174.0-alpha.17 已在隔离工作区触发技能、读取输入、检索官方资料、执行校验并生成硕士 Word 草稿；两轮 E01 和 Q02 均有原始草稿。未获得完整正式材料包通过证据，不能宣称正式交付兼容。本轮千问办公和 WorkBuddy 仅核查了界面入口，未完成候选包更新及完整运行；未定位并启动独立 QoderWork。上述客户端、Cursor、Claude Code 均不纳入本候选的完整兼容承诺。无网实测使用 CLI 权限限制，不代替真实客户端全链路降级验收。
