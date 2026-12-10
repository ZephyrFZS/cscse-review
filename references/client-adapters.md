# 客户端能力与降级

当前 GitHub 正式版为 [v2.6.0](https://github.com/ZephyrFZS/cscse-review/releases/tag/v2.6.0)。本版 146 项自动回归通过，各客户端在不同版本和阶段的实测范围见 [README](../README.md)。安装、读取材料或生成 Word，不等于新版完整用户流程已通过验收。

| 客户端 | 安装或触发 | 验收范围 |
|---|---|---|
| Codex | 项目 .agents/skills/cscse-review，打开新会话；可选中技能或直接描述需求 | 历史 CLI 实测覆盖取证、校验及 Word 草稿；v2.6.0 完整交付未验收 |
| 腾讯 WorkBuddy | 专家·技能·连接器 → 技能 → 添加技能 → 上传技能 | 已实测安装、启动和生成文档；v2.6.0 完整用户流程未验收 |
| 阿里 QoderWork | 扩展 → 技能 → 安装技能，按界面上传 SKILL.md 及辅助文件 | 新版端到端待验证 |
| Claude Code / Cursor | 项目 .claude/skills 或 .cursor/skills，每个环境只放一种版本 | Cursor 历史探索性样本，候选版待测 |
| 豆包、扣子、TRAE 等 | 按实际客户端支持的本地文件和技能入口 | 待验证 |

无网时先用已提供的官方副本，记录年份及页码；无脚本时只能说明完成了哪些人工或模型核查；无 Word 能力时交付结构化草稿和清单；无持久化时在会话内给出可保存的进度摘要。关键证据不足继续阻断相关终稿。普通用户可以直接描述目标，详见[起步说明](quickstart.md)。

[腾讯官方说明](https://www.codebuddy.cn/docs/workbuddy/From-Beginner-to-Expert-Guide/Function-Description/Skills-Market) · [QoderWork 官方说明](https://docs.qoder.com/zh/qoderwork/skills)

标准 Word 生成能力不足时，按同一交付结构输出明确标注的 Markdown 草稿。按个案包括个人陈述、必要的培养和课程或环节对照、来源定位、关键证据和附件状态；没有 Word 或分页核查时如实说明。

历史记录：早期 Codex CLI 已实测 Q08、V07、V04、Q01、Q02、E01 和 E01-negative，部分案例生成了 Word 草稿；草稿生成和 CLI 限网测试不能替代客户端端到端验收。当前未确认任何客户端已用 v2.6.0 完成从原始材料、两次用户确认到整包读回的全链路。未实测的能力不作兼容承诺。
