# 仓库运营数据

仅统计 GitHub 提供的仓库级聚合数据，不在 Skill 中埋点，不收集申请人资料或用户身份，不影响离线使用。

## 指标口径

- Downloads：GitHub 当前公开 Release 附件的下载次数之和（README 使用 Shields 动态徽章）；源码 ZIP 不单独计入。删除附件可能使该数下降。
- Clones (recorded)、Views (recorded)：自动采集以来（含首次可取得的历史窗口）实际返回的已结束 UTC 日期克隆与页面访问次数累计。每天覆盖更新最近 14 天记录，避免重复相加；未返回的日期不补造记录。不是全生命周期完整数据，也不是人数。
- 每日独立数不能跨日相加作为独立用户数。自动化、重复访问或克隆亦可能计入。下载、克隆、访问不相加为使用量。
- 数据保存在独立 [stats 分支的 stats/ 目录](https://github.com/ZephyrFZS/cscse-review/tree/stats/stats)。traffic-daily.json 保存逐日流量；repository-daily.json 保存每日 Release 附件、Stars、Forks 及最近 14 天聚合快照（包括当日未结束的数据）。首次采集之前的更早历史无法恢复；中断超过 14 天可能产生缺口。删除旧附件前的下载快照保留。

## 维护者启用方式

1. 在 [Fine-grained tokens](https://github.com/settings/personal-access-tokens/new) 创建专用令牌，仅选本仓库，授予 Administration: Read-only（Metadata 为默认只读权限）。不要授予写权限。
2. 在本仓库 Settings → Secrets and variables → Actions 中创建 repository secret，名称为 TRAFFIC_TOKEN，值为该令牌。不要把令牌写进代码、README、Issue 或聊天。
3. 在 Actions → Repository traffic statistics → Run workflow 手动执行一次。成功后会保存数据并更新徽章。日常定时为 UTC 02:23（北京时间 10:23），实际可能延迟。
4. 工作流仅在 main 运行，使用 Actions 自带 GITHUB_TOKEN 读取并提交独立 stats 分支，主分支不会收到每日统计提交。若仓库规则禁止推送 stats 分支，需要维护者处理该分支规则，勿扩大流量令牌权限。

首次成功前徽章显示 pending。API 失败时任务报错，不覆盖现有统计。请在 Actions 查看失败记录，并在令牌到期前更新 Secret。公开仓库长期无活动时 GitHub 可能停用定时工作流；可手动重新启用。

官方文档：[Traffic API](https://docs.github.com/en/rest/metrics/traffic)。
