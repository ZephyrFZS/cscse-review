# cscse-review 自动化测试

虚构案例，不含真实申请人隐私。

```bash
cd ~/.cursor/skills/cscse-review/scripts/tests
python3 run_skill_tests.py      # 摘要
python3 run_skill_tests.py -v  # 逐案
```

| 类型 | 案例 |
|------|------|
| 正向 | 01–03；**19** 完成态；**21** 金融；**22** 教育；**32** 短学制标注 |
| 边界 | 04–18；**20/25/33/34/37**；**23**；**26–31**；**35–40** V2.2；**41–49** V2.3；**50–56** V2.4 |
| 产物 L3 | **24** docx 断言；fail 用例**必须** `expect_error` 命中 |
| 交付文件 | **40/46** `gate: delivery_files` |
| 静态 | V2 Schema / 共享校验 / evals / 进度板等 |

业务规则与生产共用 `scripts/case_validate.py`。  
Agent 评测（L4）见 [`docs/v2/evals/`](../../docs/v2/evals/)——**脚本全绿 ≠ Agent 已评测**。

**重要（J3）：** 学科代码白名单**仅用于测试**，不是教育部完整目录。真实个案须对照教育部/学信网**最新**公示全文。

`python3 scripts/tests/run_isolated_acceptance.py` 使用仓库内建虚构夹具验证待确认、检查点重读、确认后校验、换校指纹失效与材料包完整性。只在临时目录写带「合成测试、不可提交」标识的产物；该工具不进用户安装包，也不等同实际聊天客户端中断恢复验收。
