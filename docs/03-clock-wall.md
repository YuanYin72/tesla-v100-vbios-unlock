# 03 · 频率墙：1530 → 1785 → 2197（声明 2497）

> 先把四个「频率」分清：**声明上限 / 设定值 / 实测峰值 / 持续中位**。混用这几个数字是
> 早期文档最容易错的地方。本篇给出最终口径与「哪些只改上报、哪些真跑」。
> Keep four clock numbers apart: declared ceiling / set value / measured peak / sustained
> median. This page gives the final numbers and which change is cosmetic vs real.

## 四个数字（先分清）/ Four numbers

| 数字 | 含义 | 出处 |
|---|---|---|
| **2497 MHz** | `clocks.max.sm` —— 驱动**声明**上限（payload 声明 2500，按 7.5 MHz 栅格落 2497.5→2497） | `_restore14251_apply.log`；源日志「14 处声明按 7.5 MHz 栅格落 2497.5」 |
| **2197 MHz** | `clocks.sm` —— **真跑**（`-lgc 0,2197` 钉请求 + VFE 阶梯顶） | `_restore14251_apply.log` `final: 2197 MHz, …` |
| **1912 MHz** | VFE slot14 的**常量钳位**（clkprog Max Clocks = min(XBAR,1912) 的来源） | 见下「VFE 阶梯」 |
| **1785 / 1777 / 1747**（早期线） | 早期 `-lgc` 设定 1785、43 次采样峰值 1777、长跑中位 1747 | 早期文档（**非最终**） |

一句话：**声明看 2497，真跑看 2197，1912 是旧钳位，1785/1777/1747 是还没改 VFE 阶梯时的早期上限。**

## 1530 → 1785 → 2197 是怎么一路上去的 / How we climbed

1. **1530（原厂）**：出厂 SM 就是 1530，且 VFE slot14 把可跑的声明钳在 1912。
2. **1785（早期）**：仅抬 `XBAR`/`SYS` 静态表 + `-lgc` 设定，拿到 1785 设定 / 1777 峰值——
   但受 PMU 授予与 V-F 限制，**没有改 VFE 电压阶梯，所以撞在 ~1.78 GHz**。
3. **2197（最终）**：改 **VFE 电压阶梯镜像**（让 PMU 选行落到更高的电压/频率点，见
   `05-voltage-rail.md`）+ 把 `max.sm` 声明写 2497 + `-lgc 0,2197` 钉请求。三者叠加，真跑到 2197。

## 各部件扮演什么角色 / Roles

- **VFE 阶梯（voltage-frequency ladder）**：PMU 在一条**离散 7.5 MHz 栅格**的档位表里，按
  电压/功耗/温度条件择档。阶梯顶端（DMEM 128 行 `f_max`）= 2197——这是「真跑能到多高」的天花。
- **clkprog / Max Clocks**：`Max Clocks = min(XBAR, slot14 钳位)`。原厂 `1912` 是 Image0 clkprog
  的 max，也是 VFE slot14 那个常量钳位的来源。定稿把 slot14（`0x318E7`）与 P 表 4 处 TLV 都
  写到 **2500**、XBAR/SYS/GPC/ENTRY0 静态表同步写 2500/625，于是 `min(2500, 2500)`
  → 上报 **2497**（7.5 MHz 栅格）。改动清单见 [`10-firmware-patch.md`](10-firmware-patch.md)。
- **PMU 授予（grant）**：真正决定「此刻给多少 MHz」的是 PMU 按阶梯 + 功耗/温度选的档，不是你请求多少。
- **XBAR / SYS 静态表**（payload `0x31597/0x315E9`）：影响 `Max Clocks` 上报与真实可跑上限（见 `04`）。
- **`-lgc 0,2197`**：把 SM 的请求上限钉在 2197。**没有它**，即便阶梯能到 2197，驱动默认请求也
  不会主动顶上去；**有了它**，再叠加阶梯顶，才稳定真跑 2197。

## 2497 从哪来 / Where 2497 comes from

payload 里把相关声明写成 2500 MHz。GPU 在上报时按 **7.5 MHz 栅格**取整：`2500 / 7.5 = 333.33`
→ 落到 `2497.5` → 显示 **2497 MHz**。这是**声明标签**，**不是**真跑频率；源日志明确：
「阶梯顶端（DMEM 128 行 f_max）= 2197，`max.sm` 声明 2497 只是驱动侧标签」。

## 哪些只改上报、哪些真跑 / Cosmetic vs real

| 改动 | 性质 | 证据 |
|---|---|---|
| `clocks.max.sm` = 2497 | **只改上报**（声明标签，不动 PMU 天花） | 源日志「声明只改上报值，不动 PMU 的频率天花」 |
| Applications Clocks 抬高（GPC `0x3156E/0x315C0`） | 只改上报（Applications 档显示值） | 见 `04` |
| `clocks.sm` = 2197 | **真跑**（VFE 阶梯顶 + `-lgc 0,2197`） | `final: 2197 MHz`；FFMA 实测见下 |
| `XBAR/SYS` 静态表 + 运行期 xbar M=22 | 真跑上限（放开钳位） | 见 `04` |

## 真跑的硬证据 / Proof it really runs ~2.1 GHz

- `_ffma`（FP32 算力/正确性）：M=22 档实测 **21.26 TFLOPS**、`bad=0`（`MHz = TFLOPS/0.01024`）。
- 物理上界校验：1770 MHz 对应的绝对上限约 **18.12 TFLOPS**；实测 21.6 TFLOPS 已高出 ~19%，
  说明**硅片确实跑在 2.1 GHz 上**，不是「只改了上报」。
- 阶梯实测：冷态（26 ℃）r121–r122 = 2197、r127 = 2212；热态实跑落到 2122–2137（温度影响档位）。

## 验收 / Verify

```powershell
nvidia-smi --query-gpu=clocks.sm,clocks.max.sm --format=csv
# clocks.sm 应稳定在 ~2197（负载下），clocks.max.sm = 2497
```
再跑 `tools/ffma.py` 看 TFLOPS 是否 ~21 TFLOPS、`bad=0`（正确性门，见 `docs/09-verification.md`）。

## 回退 / Rollback

`nvidia-smi -rgc` 撤销锁频；删除注册表覆盖并设备重启恢复声明与阶梯。系统重启即回原厂。

## 对应工具 / Tools

`tools/ffma.py`、`tools/ffma2.py`（算力/正确性），`tools/imgpll.py`、`tools/imgscan.py`（镜像/SM 侧），
`tools/pllstate.py`、`tools/pllscan_live.py`（PLL 现状/扫描）。
