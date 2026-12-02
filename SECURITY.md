# 安全策略 / Security Policy

本仓库是**文档 + 脚本**，不承载任何服务或网络功能。安全相关的关注点主要是
**误用导致硬件损坏**，以及**脚本处理你不信任的镜像时的风险**。
This repository is **documentation + scripts** with no service or network surface.
The relevant "security" concerns are **hardware damage from misuse** and **handling
untrusted images**.

## 报告安全问题 / Reporting

- 脚本类问题（如误写寄存器、把绝对路径写死、命令注入、越权写）：请**私下**联系维护者，
  或在 issue 里**只描述现象、不贴可能被利用的完整利用代码**。
  For script issues (bad register writes, hardcoded paths, injection), contact the
  maintainer privately, or file an issue describing symptoms without full PoCs.
- **不要在真实生产/关键机器上测试可疑脚本。** 用一台可以随时重装/可牺牲的测试机。
  Never test suspicious scripts on production machines. Use a sacrificial test box.

## 已知的固有限险 / Inherent risks (by design)

- 脚本需要 **BAR0 访问**（通过第三方 `RTCore64.sys`）和 **注册表写入**——这些本身就是
  高权限、可致系统不稳的操作。仅在你自己拥有、且能承受变砖的机器上使用。
- 脚本会**读/写你 dump 的镜像**；请只对你**自己备份出来的**镜像操作，不要用来源不明的镜像。
- Scripts need **BAR0 access** (via third-party `RTCore64.sys`) and **registry
  writes** — inherently high-privilege, potentially destabilizing. Use only on a
  machine you own and can afford to brick. Only operate on images **you dumped**.

## 支持范围 / Scope

- 本项目只在这块卡 + 驱动 582.78 + 上报固件 88.00.4f.00.09 上验证过（见
  `docs/00-overview.md` 的诚实边界）。其它组合请自行推导偏移、后果自负。
  Verified only on this card + driver 582.78 + reported firmware 88.00.4f.00.09.
  Derive offsets yourself for other combinations; at your own risk.
