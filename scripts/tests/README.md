# cscse-review 自动化测试

虚构案例，不含真实申请人隐私。

```bash
cd ~/.cursor/skills/cscse-review/scripts/tests
python3 run_skill_tests.py      # 摘要
python3 run_skill_tests.py -v  # 逐案
```

| 类型 | 案例 |
|------|------|
| 正向 | 01–03；**19** 完成态；**21** 金融专硕；**22** 教育学 |
| 边界 | 04–18；**20** 生成阻断；**23** 跨门类未确认 |
| 产物 L3 | **24** 真实 docx 文本断言（`gate=artifact`） |
| 静态 | V2 Schema / 共享校验 / evals 文档门等 |

业务规则与生产共用 `scripts/case_validate.py`。  
Agent 评测（L4）见 [`docs/v2/evals/`](../../docs/v2/evals/)——**脚本全绿 ≠ Agent 已评测**。

**重要（J3）：** 学科代码白名单**仅用于测试**，不是教育部完整目录。真实个案须对照教育部/学信网**最新**公示全文。
