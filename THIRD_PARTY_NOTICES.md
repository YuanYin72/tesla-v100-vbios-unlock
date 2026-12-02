# 第三方 / Third-Party Notices

本仓库**不是 fork**，也**不包含**下列任何项目的源代码或 license 正文。以下仅为
链接 + 一句用途 + 许可证，用于致谢与事实引用。若某项目不在本仓库中被实际使用，
也会注明。
This repository is **not a fork** and does **not vendor** any of the projects
below, nor any of their license text. What follows is a link + one-line purpose +
license, for credit and factual citation only.

---

## 事实与坐标体系的起点 / Origin of the fact & offset lineage

- **xmm2333 / Tesla-v100-vbios-research** — <https://github.com/xmm2333/Tesla-v100-vbios-research> — GPL-3.0
  用途：本项目的字段坐标体系最早参考它；本卡镜像坐标相对它整体偏 `+0x0A00`（NVGIO
  前缀）。它关于「`A0` 驱动 XBAR / `Max Clocks = 1912 + A0`」的结论在本卡固件上被实测
  **证伪**（见 `docs/04-xbar-domains.md`、`docs/07-negative-results.md`）。
  Purpose: earliest reference for the field/offset system; this card's image is
  shifted by `+0x0A00` relative to it. Its `A0` / `1912 + A0` conclusion is
  falsified on our firmware. **We do not copy its files** — only cite it.

## 运行期 BAR0 访问 / Runtime BAR0 access

- **MSI Afterburner 的 `RTCore64.sys`** — 第三方签名驱动，本项目**只链接/调用**它提供
  的已存在服务来做 BAR0 读写，**不打包、不分发、不修改**该驱动。你需要自行安装
  来源可信的 Afterburner。见 `docs/01-injection.md`。
  Third-party signed driver; we only call the already-installed service for BAR0
  access. We do **not** bundle, distribute or modify it. See `docs/01-injection.md`.

## VBIOS 编辑 / 装载 / 刷新（仅链接，不打包）/ VBIOS edit / load / flash (links only)

- **Panchovix 的 vix-editor / vix-loader** — 社区 vBIOS 镜像编辑与覆盖装载工具。
  本项目**不使用、不打包**其代码，仅在思路上参考「Windows 侧覆盖装载」这一做法；
  我们的覆盖装载走注册表 `vbios` 二进制 + 设备重启（见 `docs/01-injection.md`）。
  Community vBIOS image edit / override-load tooling. We do not use or bundle it;
  our override path is the registry `vbios` blob + device restart.
- **nvflashk** — 社区 nvflash 修改版，用于在需要时刷写/备份 vBIOS。本项目不打包。
  Community nvflash variant for backup/flash when needed. Not bundled.
- **mVolt+** — 社区电压/功耗相关工具，仅作背景引用。本项目不使用。
  Community voltage/power tooling, background reference only. Not used.

## 其它 / Others

- **nouveau**（MIT）— 开源 NVIDIA 驱动，仅作寄存器语义的背景参考；本仓库不包含其代码。
  Open-source NVIDIA driver, background reference for register semantics only.
- **CMP 170HX 解锁项目** — 社区在同类 GV100 硅片上的功耗/显存解锁记录，背景引用。
  Community GV100 unlock records, background reference.

---

> 说明：本仓库不含任何 NVIDIA 版权文件、不含固件、不含驱动安装包。所有对第三方
> 的引用都只是**链接 + 一句话用途**。若你认为某处引用不当，请提 issue，我们会修正。
> Note: this repository contains no NVIDIA copyrighted files, no firmware and no
> driver packages. All third-party references are links + one-line purpose only.
