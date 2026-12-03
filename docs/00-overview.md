# 00 · 总览：最终配置总账与边界 / Overview

> 先读这篇。它给出**最终配置的一张总账表**、**三层机制图**、以及**诚实边界**
> （哪些数字只在这一块卡上验证过）。细节再看对应的 `01`–`09`。
> Read this first: the final ledger, the three-layer mechanism, and the honest scope.

## 1. 最终配置总账 / The final ledger

权威来源：定稿脚本 `_restore14251_apply.log`（2026-11-25，驱动 582.78）。
字段顺序：`driver, vbios(上报), clocks.sm, clocks.max.sm, clocks.max.memory, power.max_limit, clocks.mem`。

| 项目 / Item | 原厂 / Stock | 最终 / Final | 证据（源日志原话）/ Evidence |
|---|---|---|---|
| 驱动 Driver | 582.78 | 582.78 | `state: 582.78, 88.00.4f.00.09, …` |
| 上报 vBIOS | 88.00.13.00.02（物理 EEPROM 真身） | **88.00.4f.00.09**（注册表覆盖镜像值） | `state: 582.78, 88.00.4f.00.09, …` |
| 功耗上限 power.max_limit | 300 W | **450.00 W** | `final: … 450.00 W …` |
| SM 频率 clocks.sm（真跑） | 1530 MHz | **2197 MHz**（`-lgc 0,2197` + VFE 阶梯顶） | `final: 2197 MHz, 2497 MHz, 1107 MHz, 450.00 W, 38` |
| SM 声明上限 clocks.max.sm | — | **2497 MHz**（声明，非真跑天花） | `state: … 2497 MHz …` |
| 显存声明 clocks.max.memory | 877 MHz | 877 MHz（时钟表只有这一个点，**不变**） | `state: … 877 MHz …` |
| 显存实跑 clocks.mem | 877 MHz | **1107 MHz**（HBM strap N=82 直写） | `final: … 1107 MHz …` |
| 空闲态 idle | 135 MHz | 135 MHz（掉档策略不变，空闲仍回 135） | `state: … 135 MHz … 1107 MHz` |
| 轨压 rail（负载） | ~1.07–1.10 V | **≈1.23–1.24 V**（VFE 阶梯顶 r127=1,243,750 µV） | `_hotlad.log`：`0ADE8 … 1243750.00` |
| Time Spy（图形分） | — | **16,386**（扣除 PCIe 带宽损耗的折算值）；实测原始 **14,251** | `stage _img_ladp20.bin（… TimeSpy 14,251 通过版）`；系数 `16386/14251 = 1.1498` |
| Flash 写入 | — | **0 字节**（覆盖是内存/注册表态，重启即回原厂） | 见 §3 |

> 读法提醒：`clocks.max.sm = 2497` 与 `clocks.sm = 2197` 不是矛盾——前者是**声明标签**，
> 后者是**真跑**。`clocks.max.memory = 877` 与 `clocks.mem = 1107` 同理：时钟表没变，
> 变的是 HBM PLL strap 寄存器。

## 2. 三层机制 / Three layers

```
┌───────────────────────────────────────────────────────────────────────────┐
│ 层①  payload / vBIOS 覆盖  (declared, 重载后生效)                            │
│   Windows: HKLM\...\Class\{4d36e968-…}\NNNN\vbios = <blob>  (REG_BINARY)    │
│            HKLM\SYSTEM\CurrentControlSet\Services\nvlddmkm\Parameters\vbios=1│
│   Linux  : PCI remove → modprobe → write vbios= to /proc/driver/nvidia/registry → rescan │
│   改的是: 功耗行 300→450W、max.sm 声明 2497、VFE 电压阶梯镜像、xbar 静态表    │
│   生效   : 设备重启（不是系统重启）；重启/删键即回原厂                          │
├───────────────────────────────────────────────────────────────────────────┤
│ 层②  运行期 BAR0 寄存器写入  (real, 立即生效, 掉电即失)                       │
│   通过 RTCore64.sys（第三方签名驱动，只调用不打包）读写:                       │
│     HBM strap  BAR0 0x98BC98  ← N=82  → clocks.mem 1107 MHz                  │
│     xbar0      BAR0 0x136404  ← M=22  → ~1776 MHz                            │
│     xbarE      BAR0 0x136E04  ← M=22  → ~1739 MHz                            │
│   掉电/重启即回原值；不改 flash                                              │
├───────────────────────────────────────────────────────────────────────────┤
│ 层③  nvidia-smi 锁频  (pin the request, 会话级)                              │
│     nvidia-smi -lgc 0,2197   ← 把 SM 请求顶在上限 2197（真正的 2197 靠它与   │
│                                 VFE 阶梯顶共同达成）                           │
│     nvidia-smi -rgc          ← 撤销                                          │
└───────────────────────────────────────────────────────────────────────────┘
```

## 3. 一句话原理 / One-paragraph principle

原厂把三样东西一起压死：**功耗上限**（300 W）、**频率声明天花板**（1530/被 VFE slot14
钳在 1912）、**HBM 训练点**（只有 877 MHz）。我们分别从三个入口撬开：① 用**注册表
vBIOS 覆盖**把功耗行改到 450 W、把 `max.sm` 声明写到 2497、把 VFE 电压阶梯镜像改到
能选到 r127（≈1.24 V）；② 用**运行期 BAR0 直写**把 HBM strap 改成 N=82（1107 MHz）、
把两个 xbar 域固定到 M=22；③ 用 **`-lgc 0,2197`** 把 SM 请求钉在阶梯顶。三者叠加才是
最终的 450 W / 2197 / 1107 / ≈1.24 V。**全程 0 字节写 flash。**

## 4. 诚实边界 / Honest scope

- 所有数字**只在一块** Tesla V100-SXM2-16GB + 驱动 **582.78** + 上报固件 **88.00.4f.00.09**
  上验证过。换固件/换卡**必须重新推导偏移**（payload 偏移、VFE 表位置、xbar 寄存器、strap 寄存器）。
- **上报 4f ≠ 物理 13**：本卡物理 EEPROM 是 `88.00.13.00.02`（2017-06-28，镜像 323,584 B），
  4f 只是覆盖镜像的版本；两套固件的块边界与字段坐标都不同，**不能互相套用**
  （见 [`11-base-image-4f-vs-13.md`](11-base-image-4f-vs-13.md)）。
- 轨压「≈1.24 V」是 **VFE 阶梯顶**；实际满载随温度在 **1.11–1.24 V** 漂移（低温更低）。不要把
  「阶梯上限」当成「任何工况恒 1.24 V」。
- 显存带宽 **1016.3 GB/s** 是 `_bwonly` 的 `current` 读数；`_memsoak` 场景记 **1008 GB/s**。都是
  1107 MHz 下实测，不同工况略差。
- 「2497」是**声明**，不是真跑；真跑看 `clocks.sm`。
- 有失败与事故：**物理刷写擦空过一颗芯片**、跨 SKU 固件导致 `CM_PROB_FAILED_POST_START`。
  先读 `docs/08-flashing-lessons.md` 与 `docs/09-verification.md`。

## 5. 导航 / Map

| 想看 | 去 |
|---|---|
| 两层注入怎么做、Linux 怎么覆盖装载 | [`01-injection.md`](01-injection.md) |
| 300 → 450 W 具体改哪两个 u32 | [`02-power-wall.md`](02-power-wall.md) |
| 1530 → 1785 → 2197（含 2497 声明） | [`03-clock-wall.md`](03-clock-wall.md) |
| 两个 xbar 域：静态表 vs 运行期寄存器 | [`04-xbar-domains.md`](04-xbar-domains.md) |
| VFE 阶梯与 ≈1.24 V 轨压怎么证明 | [`05-voltage-rail.md`](05-voltage-rail.md) |
| HBM strap N=82 → 1107 MHz / 1016.3 GB/s | [`06-memory-clock.md`](06-memory-clock.md) |
| 惰性字段与被否决路线 | [`07-negative-results.md`](07-negative-results.md) |
| 擦空事故、跨 SKU 事故、四条教训 | [`08-flashing-lessons.md`](08-flashing-lessons.md) |
| 验收门：读回/稳定/正确性/完整性 | [`09-verification.md`](09-verification.md) |
| 定稿镜像的 18 条补丁 + 校验和规则（无固件本体） | [`10-firmware-patch.md`](10-firmware-patch.md) |
| 4f 与 13 是两套固件、为什么 13 打不了 4f 的补丁 | [`11-base-image-4f-vs-13.md`](11-base-image-4f-vs-13.md) |
| 每个数字 → 源文件 → 原话 | [`SOURCES.md`](SOURCES.md) |
| 驱动侧 / DLSS（非硬件） | [`driver-side/README.md`](driver-side/README.md) |
