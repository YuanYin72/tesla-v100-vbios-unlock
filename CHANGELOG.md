# 变更记录 / Changelog

遵循语义化版本 / Semantic Versioning.

## [0.1.0] — 2026-12-XX 首次整理开源 / First public organization

首个公开版本：把一整轮 V100-SXM2 的 vBIOS 解锁实测（功耗墙 / 频率 / 两个 xbar /
轨压 / 显存）整理成可复现的仓库。
First public release: the full V100-SXM2 vBIOS unlock campaign (power wall / clock /
two xbar domains / rail / memory), organized into a reproducible repository.

### 与早期口径的更正 / Corrections vs. earlier notes
- 功耗墙：**300 → 450 W**（早期记录停在 350 W，是本仓库**更正前**的口径；450 W 才是
  定稿读数，见 `docs/02-power-wall.md`）。
- 核心频率：定稿 `clocks.sm = 2197 MHz`、声明 `max.sm = 2497 MHz`（早期停在 1785 / 1777；
  2197 靠 VFE 阶梯顶 + `-lgc 0,2197` 真跑，见 `docs/03-clock-wall.md`）。
- 轨压：最终实跑 ≈**1.24 V**（VFE 阶梯顶 r127 = 1,243,750 µV，负载 1.23–1.24 V，随温度
  漂移）。早期「软件做不到 1.2 V」的结论**只对运行期直写成立**，后来靠改静态 VFE 镜像
  打通（见 `docs/05-voltage-rail.md`）。
- 显存：HBM strap `N=82 → 1107 MHz`，实测带宽 ~1006–1018 GB/s（`_bwonly` current 1016.3）。
  早期「显存改不了」是只改了时钟表、没动 strap 寄存器（见 `docs/06-memory-clock.md`）。
- 两个 xbar 域：`xbar0`(0x136404) 与 `xbarE`(0x136E04) 都是**运行期寄存器**，与 payload
  里的 `XBAR 0x31597 / SYS 0x315E9` **静态字段**是两回事（见 `docs/04-xbar-domains.md`）。

### 新增 / Added
- `docs/00–09`、`SOURCES.md`、`docs/driver-side/README.md`。
- `tools/`：清洗后的运行期工具（mempll / xbset / pllset / rail 读取 / ffma / memsoak 等）
  + 覆盖装载与回滚脚本骨架。
- `examples/`：Windows 定稿复现链路、Linux 复现链路、回滚骨架。
- `LICENSE`（GPL-3.0 官方正文）、`NOTICE`、`DISCLAIMER.md`、`THIRD_PARTY_NOTICES.md`。

### 明确不做 / Explicitly out of scope
- 不含任何固件/驱动/DLL/镜像；改板、写 OTP/熔丝、物理飞线均被否决（见 `docs/07`、`docs/08`）。
- 不含任何 NVIDIA 版权文件；第三方只链接（见 `THIRD_PARTY_NOTICES.md`）。
