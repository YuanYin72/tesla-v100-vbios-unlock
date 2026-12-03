# 变更记录 / Changelog

遵循语义化版本 / Semantic Versioning.

## [0.2.1] — 2026-12-03 基座镜像落地 / Base-image mirror goes live

`docs/11` §3 的占位链接换成真实可访问的分享：个人 OneDrive 文件夹级链接，**仅查看、无密码、
不过期、可随时撤销**，内含 `NVIDIA.TeslaV100SXM2.16384.180326.rom` + `INFO.txt` + `SHA256SUMS.txt`。
匿名验证通过（无登录墙，三个文件可见、可下载）。TechPowerUp 渠道改为「未提交」并说明原因：
TPU 收录要求用 GPU-Z 从本机提取上传，而研究用那张卡物理固件是 `88.00.13.00.02`，
无法如实以「本机 dump」名义提交。
`docs/11` §3 now carries a live, anonymously verified view-only mirror link; the TechPowerUp route is
marked not-submitted, with the reason (their intake uploads the BIOS of the card in that machine,
and the study card is physically 13).

## [0.2.0] — 2026-12-03 补丁清单与基座澄清 / Patch manifest & base image

把「定稿镜像到底改了什么」从一句结论变成**可精确重建的补丁清单**，同时把 4f 与 13 的关系
写清楚（此前只在内部记录里，容易误读成「dump 自己的卡就能打」）。
The final image is now an exactly reproducible patch manifest, and 4f vs 13 is documented.

### 新增 / Added
- `firmware/4f-ladp20.patch.json`：18 条内容补丁（payload 坐标）+ 3 个前缀累加零和块尾。
  从 `88.00.4F.00.09` 基座（sha256 `7477117852ba0533…`）可重建出 sha256
  `9d671da504ce8376fc67d0b78b36622e06c43ccd1f97c74b24e36253c35a726c`（与 `_restore14251_stage.log:2`
  暂存的 blob 逐字节相同）。
- `tools/build_4f_payload.py`：按清单重建 + 逐条断言 old 字节 + 重算块尾 + 核对 `--expect`
  sha256；识别到 `88.00.13.00.02` 基座**直接拒绝**（退出码 1）。
- `docs/10-firmware-patch.md`（为什么放清单不放固件、用法、校验和规则、unknown 怎么处理）。
- `docs/11-base-image-4f-vs-13.md`（4f 与 13 对照表、「13 的卡 dump 不出 4f」、13 卡的两个
  可行选项、严禁跨版本物理刷写、上报版本 ≠ 物理版本这条机制）。

### 更正 / Corrections（都是逐字节核对后的定稿值）
- `XBAR 0x31597` / `SYS 0x315E9` 定稿值 `478` → **`625`**（`0x89C4` = 标志位 `0x8000` | 2500）。
- `GPC_HDR 0x3156E` / `GPC_R1 0x315C0` 的 `1312/328 → 1800/450` 更正为 **`1312/328 → 2500/625`**。
- `ENTRY0_Q 0x31523` 的 `382 → 478` 更正为 **`382 → 625`**（= 2500/4）。
- VFE `eq2` 定稿值 `1,243,750` → **`1,275,500`**。`1,243,750` 是 VID 网格 r127 的实测顶格电压；
  eq2 被抬到**网格之上**，因此在定稿里不再是约束。eq17 的定稿杠杆是 **c1**（`0.0100747 → 0.011375`），
  **c2 未动**（仍是 `−3.6531853e-09`）；早期「削平台改 c2」是另一轮的中间结论。
- VFE `slot14`（`0x318E7`）定稿 f32 = **2500.0**（早期草案记 2200.0）；新增 **Image0/P 表 4 处
  1912 → 2500** 声明（`0x748D/0x74F9/0x7514/0x752F`），此前完全没写。
- 「先 dump 你自己的原厂固件就能打补丁」更正为：**本卡物理 EEPROM 是 `88.00.13.00.02`，
  dump 出来的是 13，不是 4f**；4f 基座必须另行取得（见 `docs/11`）。

### 明确不做 / Still out of scope
- 仍不含任何固件/镜像/驱动二进制；`.gitignore` 继续禁 `*.rom` / `*.bin`。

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
