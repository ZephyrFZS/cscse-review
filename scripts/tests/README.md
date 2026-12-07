# cscse-review 自动化测试

虚构案例，不含真实申请人隐私。

```bash
cd ~/.cursor/skills/cscse-review/scripts/tests
python3 run_skill_tests.py      # 摘要
python3 run_skill_tests.py -v  # 逐案
```

| 类型 | 案例 |
|------|------|
| 正向 | 01 硕士 / 02 本科 / 03 博士研究型 / **19** V2 状态+证据齐全 |
| 边界 | 04–16 同前；**17** 待核实硬凑对应 · **18** 已完成却缺 evidence/确认 |
| 静态 | 范围、目录、QS、双一流、G/H、V2 两确认点/Schema/输出目录等 |

**重要（J3）：** `run_skill_tests.py` 内的学科代码白名单**仅用于测试**，不是教育部完整目录。真实个案第 2 步必须打开教育部/学信网**最新**公示全文核对。
