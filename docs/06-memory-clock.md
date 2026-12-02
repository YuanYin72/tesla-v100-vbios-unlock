# 06 · 显存时钟：HBM strap N=82 → 1107 MHz

> 时钟表里显存只有 877 MHz 一个点（改表不动硬件），但 **HBM PLL strap 寄存器**可以直接写。
> 写成 N=82 → **1107 MHz**，实测带宽 ~**1006–1018 GB/s**（`_bwonly` current 1016.3）。
> The clock table has only 877 MHz, but the HBM PLL strap register is directly writable.
> N=82 → 1107 MHz, measured bandwidth ~1006–1018 GB/s.

## 为什么「时钟表」改不动 / Why the clock table is inert

整张 328 行支持时钟里，`Memory` 只有一条 `877 MHz`；`clocks.max.memory` 也是 877。
两张时钟表都能改到 1000/更高，驱动也照抄——**但硬件频率不动**，`-lmc` 回 "not supported"，
`SetPstates20` 回 -104。源日志原话：「这不是被限制在 877，而是这张卡的时钟表里没有第二个显存点」。
所以 11-09 的「显存改不了」指的是**只改时钟表这条路**。

## 真正的杠杆：HBM PLL strap 直写 / The real lever

- 寄存器：**BAR0 `0x98BC98`**，一个 `u32` 分频字。
- 字格式：`word(N) = 0x00010000 | ((N & 0xFF) << 8) | 0x02`。
- 频率：`f = 27 · N / 2` MHz。原厂 `N=65` → `0x00014102`（M1 N65 P2）→ **877.5 MHz**；
  **N=82 → 1107 MHz**（`27·82/2 = 1107`）。
- 一次调用只做一次写入，改之前要显式 `--go`，改完可读回确认（防误写）。

```powershell
python tools/mempll.py write 82 --go --force    # → clocks.mem 1107
python tools/mempll.py read                      # 只读，确认当前 strap
```

## 为什么最后能改、11-09 说不能 / Why it works now

- 11-09：只改了**时钟表/SUPPORTED_CLOCKS**，硬件不动 → 「改不了」。
- 最终：**POST 之后直接写 HBM PLL strap 寄存器**（运行期 BAR0），改的是真实分频 → 真跑 1107。
  时钟表**没变**：`clocks.max.memory` 仍 **877**，而 `clocks.mem` = **1107**——两个字段并存就是证据。

## 带宽对应 / Bandwidth

| strap | clocks.mem | 实测带宽 | 说明 |
|---|---|---|---|
| N=65（原厂） | 877.5 MHz | ~804.7 GB/s | 基线 |
| **N=82（采用）** | **1107 MHz** | **1016.3 GB/s**（`_bwonly` current）/ 1008 GB/s（`_memsoak`） | +25% 左右 |
| N=85 | 1147.5 MHz | 1040 GB/s | **完整性 FAIL**（21×153 + 2×14 错误），淘汰 |
| N=86 | 1161 MHz | — | **起不来**，淘汰 |

> 1016.3 GB/s 出处：`_bwonly.txt` 的 `current` 行（同段 `at1107 = 1006.8`、`ratio-prep = 1018.2`）；
> `_memsoak` 场景记 1008.2 GB/s。都是 1107 MHz 下实测，不同工况略差，不是同一次测量。

## 完整性验证 / Integrity

用 `tools/memsoak.py` 做**字节级比对**（ECC 在 Tesla 上不可用作旁证，所以用 byte-exact compare）：
N=82 / 1107 MHz **两轮全过 PASS（0 错）**；N=85 FAIL；N=86 起不来。**只采用 N=82。**

```powershell
python tools/memsoak.py            # 跑完整性；看是否 0 mismatch
```

## 验收 / Verify

```powershell
nvidia-smi --query-gpu=clocks.mem,clocks.max.memory --format=csv
# clocks.mem = 1107, clocks.max.memory = 877（两者不同是正常的）
```

## 回退 / Rollback

`python tools/mempll.py write 65 --go --force`（回到原厂 N=65 / 877.5）；或重启（运行期写入
掉电即回原值）。

## 对应工具 / Tools

`tools/mempll.py`（写/读 strap）、`tools/memsoak.py`（完整性）、`tools/imgpll.py`/`tools/imgscan.py`
（镜像侧 PLL 检查）。
