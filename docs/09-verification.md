# 09 · 验收门：读回 / 稳定 / 正确性 / 显存完整性

> 每改一步都过这**四道门**。任一门不过就回滚、再排查——别在没验的情况下继续叠加改动。
> Pass these four gates after each change. Fail any gate → roll back and debug before adding
> more changes. 全部用**本仓库自己的工具**，不依赖任何上游脚本。

## 门 0：改之前先记基线 / Gate 0 — capture baseline first

```powershell
nvidia-smi --query-gpu=name,driver_version,vbios_version,clocks.sm,clocks.max.sm,clocks.max.memory,power.max_limit,clocks.mem --format=csv
```
把这行**抄下来存档**。后面每一步都和它对比。字段顺序：driver, vbios, clocks.sm, max.sm,
max.memory, power.max_limit, clocks.mem。原厂基线应类似 `… 1530 MHz, … 877 MHz, 300 W, 877 MHz`。

## 门 1：读回（上报没崩）/ Gate 1 — readback

改完立刻读回，确认**设备在、字段对了、没报错**：
```powershell
nvidia-smi --query-gpu=power.max_limit,clocks.sm,clocks.max.sm,clocks.mem --format=csv
```
- 功耗门：`power.max_limit = 450.00 W`（见 `02`）。
- 频率门：`clocks.sm ≈ 2197`（负载下）、`clocks.max.sm = 2497`（见 `03`）。
- 显存门：`clocks.mem = 1107`、`clocks.max.memory = 877`（两者不同正常，见 `06`）。
- 若 `nvidia-smi` 报 "failed / err" 或设备消失 → **立即回滚**（删覆盖 / 重启）。

## 门 2：稳定性（能持续压住）/ Gate 2 — stability soak

跑一段持续负载，看**中位==峰值**、不崩不降：
- 用 `tools/ffma.py` 循环压 FP32，或跑 3DMark Time Spy（实测原始 `14,251` 通过版；扣除 PCIe 带宽损耗的折算值 `16,386`）。
- 观察 `clocks.sm` 是否稳定在目标附近（热态会因温度落到 2122–2137，可接受；大幅掉档要排查）。
- 监控功耗/温度：满载功耗约 379–380 W、温度 ~50 ℃ 量级（你的散热不同，参考即可）。

## 门 3：正确性（算出来是对的）/ Gate 3 — correctness

**只改频率不算成功，结果必须正确。** `tools/ffma.py`：
- 8 条收敛链最终应精确求和到 `8.0`；任何非 `8.0` 都说明算错。
- `MHz = TFLOPS / 0.01024`；定稿 M=22 档 ~**21.26 TFLOPS**、`bad = 0`。
- 21.6 TFLOPS 高于 1770 MHz 的绝对上限（~18.12）约 19% → 物理上证明**真的跑在 2.1 GHz 上**。

```powershell
python tools/ffma.py            # 看 TFLOPS 与 bad 计数
```

## 门 4：显存完整性（存进去读出来一样）/ Gate 4 — memory integrity

`tools/memsoak.py` 做**字节级比对**（ECC 在 Tesla 上不能当旁证，用 byte-exact compare）：
- N=82 / 1107 MHz **两轮全过 PASS（0 mismatch）**——采用。
- 若出现 mismatch → strap 太激进（如 N=85 会 FAIL），回退到 N=82 或更低。
```powershell
python tools/memsoak.py
```

## 回滚演练 / Rollback drill（务必先练一次）

在任何正式改动前，先确认你能**一键回到原状**：
- 层①：删 `...\Class\{4d36e968-…}\NNNN\vbios` 与 `...\nvlddmkm\Parameters\vbios`，设备重启。
- 层②：`mempll write 65` 回原厂 strap；xbar 改回读到原值；或直接重启。
- 层③：`nvidia-smi -rgc`。
- 终极：**系统重启** → 回到 300 W / 1530 / 877。

## 一张验收总表 / Acceptance checklist

| 门 | 检查 | 命令/工具 | 通过标准 |
|---|---|---|---|
| 0 | 基线存档 | `nvidia-smi …` | 记下原厂 8 字段 |
| 1 | 读回 | `nvidia-smi …` | 450W / 2197 / 2497 / 1107，设备在 |
| 2 | 稳定 | `ffma.py` / TimeSpy | 中位≈峰值、不崩、TimeSpy 原始 ≥14,251（折算 16,386） |
| 3 | 正确 | `ffma.py` | bad=0、TFLOPS≈21 |
| 4 | 完整 | `memsoak.py` | 0 mismatch |

> 四门全绿，才算「这块配置在这块卡上站得住」。换卡/换固件请从门 0 重来，并重新推导偏移。
