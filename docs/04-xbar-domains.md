# 04 · 两个 xbar 域：静态表 vs 运行期寄存器

> 这块卡上叫「XBAR」的东西有**两套、互不相同**：① vBIOS/payload 里的**静态表字段**
> （`XBAR 0x31597 / SYS 0x315E9`）；② 运行期真实的**两个 xbar 域寄存器**（`xbar0 0x136404`、
> `xbarE 0x136E04`）。混淆这两者是早期结论出错的主因。
> There are two different "XBAR"s: static payload-table fields vs the two runtime xbar
> domain registers. Confusing them is the root of the earlier wrong conclusions.

## 两套东西 / The two things

### A. payload 静态表字段（声明 / 上报）/ Static payload-table fields

在 payload 镜像（NPDS Image3）里，用 `<HH>` 编码（低 16 位 = `0x8000|freq`，高 16 位 = `freq//4`）：

| 偏移 | 语义 | 原值 | 定稿（`4f-ladp20`） |
|---|---|---|---|
| `0x3156E` | GPC_HDR 频率/比率 | 1312 / 328 | **2500 / 625**（只影响 Applications 上报） |
| `0x315C0` | GPC_R1 频率/比率 | 1312 / 328 | **2500 / 625**（同上） |
| `0x31597` | **XBAR** 频率/比率 | `0x85FA` / 382 | **`0x89C4` / 625**（`0x89C4` = 标志位 `0x8000` \| 2500；Max Clocks 上报 + 真实可跑上限） |
| `0x315E9` | **SYS** 频率/比率 | `0x85FA` / 382 | **`0x89C4` / 625**（与 XBAR 同改） |
| `0x31523` | ENTRY0_Q（跟随 XBAR/4） | 382 | **625**（随 XBAR 同步） |

- 规则：`Max Clocks = min(XBAR, slot14 钳位)`。原厂是 `min(1530, 1912)`；定稿 XBAR 与 slot14
  （`0x318E7`，见 `03`）都写到 2500，于是上限变成 2500，上报按 7.5 MHz 栅格落 **2497**。
- 改 XBAR/SYS/GPC 抬高的是**声明/上限**，不改真跑；真跑由 VFE 阶梯 + `-lgc` 决定（见 `03`、`05`）。
- 上游坐标 → 本卡镜像：**整体 `+0x0A00`**（如上游 `0x30B97 → 本卡 0x31597`）。上游文档里
  「早期目标 478 / 1800」是另一轮实验的中间值，**不是**定稿值。

### B. 运行期两个 xbar 域寄存器（真跑）/ Runtime xbar domain registers

系统起来后，用 BAR0 直接写（经 `RTCore64.sys`）：

| 域 | 寄存器 | PMU 域 id | 满载 N | M=22 时频率 | 工具 |
|---|---|---|---|---|---|
| **xbar0** | `0x136404` | 3 | 193 | **~1776.5 MHz** | `tools/xbset.py 22` |
| **xbarE** | `0x136E04` | 2（GPU-Z CrossbarClock） | 189 | **~1739.3 MHz** | `tools/pllset.py xbarE 22` |

频率公式：`f = 202.5 · N / (M · P)`。M 是**唯一持久的旋钮**——往 `0x136E50` 写 N 立刻被冲回
（写不进去），所以调频靠改 M，不靠改 N。

## 定稿为什么两个都设 M=22 / Why both are M=22

- 出厂值：VBIOS init 脚本把 `0x136404 / 0x136E04` 都写成 `0xB901001B`，即 **M=27**
  （源日志：「VBIOS 初始化脚本（0x7FC8 起）只写 `0x132A04 / 0x136404 / 0x136E04 / 0x136604 = 0xB901001B`」）。
- 定稿时 xbar0 已经是 M=22 → ~1776（不动）。
- xbarE 当时的实验态是 M=21 → ~1822（**出厂是 27**），比 xbar0 的 1776 还高，两域不一致。
  把它降到 **M=22 → ~1740**，保证**两域都不高于 1776**，系统稳定。
- 源日志：「xbar0 M=22 → 1776（不动）；xbarE M=21→1822 → M=22 → 1740…保证两域都不高于 1776」。

## 与上游的分歧（证伪）/ Falsifying upstream

- 上游 [xmm2333/Tesla-v100-vbios-research](https://github.com/xmm2333/Tesla-v100-vbios-research)（GPL-3.0，见 `THIRD_PARTY_NOTICES.md`）主张
  「`A0` 驱动 XBAR / `Max Clocks = 1912 + A0`」。**本卡固件 `88.00.4f.00.09` 上实测证伪**：
  `A0`（出厂偏移 `0x33C20` = 0）改成 +100/+200/+300 **全无反应**，是惰性字段（见 `07`）。
- 真正的杠杆是 **`XBAR 0x31597` / `SYS 0x315E9`（静态表）+ 运行期 `0x136404/0x136E04`（M 分频）**，
  不是 `A0`。对上游致谢其坐标体系，但在结论上明确**证伪**。

## 验收 / Verify

```powershell
# 读回两个 xbar 域当前分频/频率（只读）
python tools/readpll.py            # 或 tools/pllstate.py 看现状
```
- 两域都应显示 M=22 档、频率 ≤ ~1780。
- 改完若掉卡，说明某一域被推到过高，回到 M=22。

## 回退 / Rollback

运行期写入掉电/重启即回原值（两域出厂都是 **M=27**，即 `0xB901001B`）。想即时回退：
`tools/xbset.py 27` / `tools/pllset.py xbarE 27`，或直接重启。

## 对应工具 / Tools

`tools/xbset.py`（xbar0 M）、`tools/pllset.py`（xbarE / 通用 PLL）、`tools/readpll.py`、
`tools/pllstate.py`、`tools/pllscan_live.py`（只读诊断）。
