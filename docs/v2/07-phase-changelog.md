# 阶段 07：README 与发布准备 — 变更记录

- 日期：2026-12-07
- 依据：D148、D152–D157、D154、D159

## 做了什么

| 变更 | 说明 |
|------|------|
| `VERSION` | `2.0.0` |
| `CHANGELOG.md` | Release notes；含 L1–L3 回归摘要与未完成项 |
| `README.md` | 版本徽章、已验证/未验证边界、更新方式 |
| Git Tag / GitHub Release | `v2.0.0`（单一 GitHub 核心） |

## 验收对照

| 项 | 状态 |
|----|------|
| 普通用户路径清晰 | 是（安装 → 用法 → 降级 → 边界） |
| 已验证 vs 未验证客户端分开写 | 是 |
| 不夸大兼容 / 不冒充 L4 | 是 |
| 回归摘要进 Release | 是（CHANGELOG + gh release body） |

## 发布后仍开放

- L4 Agent 评测、国内端实测、短学制 fixture 等 → 后续小版本迭代。
