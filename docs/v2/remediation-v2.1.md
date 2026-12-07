# V2.1 修复验收记录

- 产品基准：`cscse-review-v2-product-plan.md`
- 修复清单：`cscse-review-v2.1-remediation-plan.md`
- 审查基准 HEAD：`27ee727`；本记录随修复提交更新
- 原则：先复现再修；不把 L4/未测客户端写成已完成

## 批次 0 基线

| 项 | 结果 |
|----|------|
| HEAD（开始时） | `27ee727d4a8d369ee72a9bc3e36084529f4b4b48`（v2.0.0-1） |
| 测试 | `65 passed, 0 failed, 24 total`（本机复跑） |
| R01 复现 | **成立**：`delivery_status=草稿` 仍 `exit 0` 写出未标注 `正式.docx` |

## 任务状态

| 任务 | 状态 | 修改要点 | 验收 |
|------|------|----------|------|
| R01 | 已修复 | `build_review_docx` 正式闸门、草稿强制标注、先 tmp 后发布；`purpose=final` | fixture 25；复现用例改为 draft-only |
| R02 | 已修复 | 认证书/成绩单须分别 verified；evidence id；强/中需 evidence；domestic_* 全列 | 26–28 |
| R03 | 已修复 | `.gitignore` 扩忽略 case.yaml/courses.json/工作区；README 安全工作区 | 人工：忽略规则存在；未用真证件 |
| R04 | 已修复 | `compute_credit_stats` / `compute_nm` 与预填交叉校验 | 29、31 |
| R05 | 已修复 | MUST/SHOULD 拆分选校；匹配失败走 L1–L4；模糊路径一次确认 A | 文本+静态门 |
| R06 | 已修复 | 确认指纹失效；exceptions 恢复说明 | fixture 30 |
| R07 | 部分 | `delivery_manifest` required/present 闸门；排版深检未自动化 | 清单字段可用；渲染检查仍靠人工 |
| R08 | 进行中 | 负向 `expect_error`；新增 25–32；短学制 32 | 见测试汇总 |
| R09 | 未执行 | L4 框架已有；**无真实对话结果** | STATUS 仍未执行 |
| R10 | 未执行 | 能力矩阵文档在；**无端到端实测** | 需用户环境 |
| R11 | 已修复 | UNSW `--level` 本科/研究生、`--timeout`、部分失败保留 ok+failed | 单测脚本参数（无外网强依赖） |

## 确定性测试（修复后复跑）

```text
python3 scripts/tests/run_skill_tests.py
Summary: 73 passed, 0 failed, 32 total
```

环境：作者本机 Python 3.x；**非** L4 Agent 评测。

## 剩余限制

- L4 Agent 与国内客户端实测未做，不宣称产品效果完整验收。  
- Word 排版/空白页等渲染质量无完整自动检查。  
- 目录官方全文核查仍靠 Agent，测试白名单不作生产目录。
