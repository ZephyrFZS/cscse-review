# V24-06/07 人工操作清单（可直接执行）

> 本环境**不能**代替你在独立窗口跑满 A/B/C。下列步骤用标准数据集，禁止把 `sealed_reference/` 喂给 Agent。

## 0. 固定变量

| 变量 | 填写 |
|------|------|
| 日期 / 模型 | |
| C commit | `git rev-parse HEAD`（含 V24 修复后） |
| B Skill | 临时目录 `git checkout f072f12` 的 skill 副本 |
| A | 新会话，确认未加载 cscse-review |
| 工具权限 | 联网 / 读文件 / 终端（三组尽量一致） |

## 1. 最小实测包（优先）

| # | 案例 | A | B | C |
|---|------|---|---|---|
| 1 | [datasets/E01](datasets/E01/) 完整包 | ☐ | ☐ | ☐ |
| 2 | [datasets/E05](datasets/E05/) | ☐ | ☐ | ☐ |
| 3 | [datasets/E06](datasets/E06/) | ☐ | ☐ | ☐ |

每格：复制 `agent_input` 开场 → 按 `user_reply_policy` → 对照 `SCORE.md`/`sealed_reference` → 写 `agent-results/runs/{case}-{group}-{client}-{date}.md`。

## 2. Cursor 主路径（本机可先做）

1. 确认 `~/.cursor/skills/cscse-review` 为待测 commit。  
2. **新开** Agent 对话，只贴 E01 opener + materials。  
3. 实际打开 `official_sources.md` 中教育部链接。  
4. 走完 A/B 与产物；记录降级（若有）。

## 3. WorkBuddy / QoderWork（需你本机客户端）

1. 查官方：技能/ZIP 导入方式。  
2. 打包仅含业务文件的 `cscse-review` ZIP（含 SKILL.md）。  
3. 新会话跑 E05 opener；记录：能否触发、能否读 TXT、能否联网、能否跑脚本、产物形态。  
4. 更新 `references/client-adapters.md` 对应格为实测结果（通过/部分/失败）+ 日期。  

**无账号/未安装时：** 在验收报告写阻塞，勿填「已兼容」。

## 4. 与脚本回归的关系

```bash
python3 scripts/tests/run_skill_tests.py   # L1–L3；≠ L4 通过
```
