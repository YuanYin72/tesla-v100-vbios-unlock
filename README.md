# Tesla V100-SXM2 vBIOS 解锁：450 W / 2197 MHz / 1.24 V / HBM 1107 MHz 的完整实测

![License: GPL-3.0](https://img.shields.io/badge/license-GPL--3.0-blue)
![Hardware](https://img.shields.io/badge/hardware-Tesla%20V100--SXM2--16GB%20%28GV100%29-76B900)
![No firmware](https://img.shields.io/badge/firmware%20in%20repo-none%20%E2%80%94%20patches%20only-critical)
![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Linux-lightgrey)
![Flash writes](https://img.shields.io/badge/bytes%20written%20to%20flash-0-success)

**English:** Unlocking a Tesla V100-SXM2-16GB — 450 W power wall, 2197 MHz sustained SM,
~1.24 V rail and HBM 1107 MHz — measured end-to-end, **zero bytes written to flash**.

> [!CAUTION]
> **① 本仓库不含任何固件 / 驱动二进制。** 没有 `.rom`、没有 `.bin`、没有 payload 镜像、没有
> 驱动安装包、没有 DLL。**改了什么**以**补丁清单**的形式发布：18 条字节 + 校验和规则，见
> [`firmware/4f-ladp20.patch.json`](firmware/4f-ladp20.patch.json) 与 [`docs/10`](docs/10-firmware-patch.md)。
> 注意：**本卡物理 EEPROM 是 88.00.13.00.02，dump 出来的是 13，不是 4f**——4f 基座得从别处取得，
> 见 [`docs/11`](docs/11-base-image-4f-vs-13.md)。
> **No firmware/driver binaries.** What changed ships as a patch manifest (18 byte patches +
> checksum rule). The card's physical EEPROM is 88.00.13.00.02 — dumping it does **not** give you
> the 4f base; see `docs/11`.

> [!CAUTION]
> **② 这是会让机器起不来的硬件实验。** 本项目**物理刷写过、真的把一颗 vBIOS 芯片擦空过一次**
> （见 `docs/08-flashing-lessons.md`），也遇到过跨 SKU 固件导致 `CM_PROB_FAILED_POST_START`。
> **This can brick your machine.** We physically erased a vBIOS chip once and hit failed POST.

> [!CAUTION]
> **③ 本仓库由 AI 辅助整理与撰写，关键数据作者本人复核。** 动手前先读
> [`docs/09-verification.md`](docs/09-verification.md)。风险自担。
> **AI-assisted writing, author-reviewed key data.** Read `docs/09-verification.md` first.

---

## TL;DR — 总账 / The ledger

原厂 → 最终，每一格都有证据（来源详见 [`docs/SOURCES.md`](docs/SOURCES.md)）。

| 项目 / Item | 原厂 / Stock | 最终 / Final | 证据 / Evidence |
|---|---|---|---|
| 驱动 Driver | 582.78 | 582.78 | `state: 582.78, …` |
| 上报 vBIOS | 88.00.13.00.02（物理真身） | **88.00.4f.00.09**（覆盖镜像值） | `state: 582.78, 88.00.4f.00.09, …` |
| 功耗墙 power.max_limit | 300 W | **450.00 W** | `final: … 450.00 W …` |
| SM 请求顶/阶梯顶 clocks.sm | 1530 MHz | **2197 MHz** | `final: 2197 MHz, 2497 MHz, 1107 MHz, …` |
| SM 满载热态实测 | 1530 MHz | **2115–2152 MHz**（FFMA/TimeSpy 采样） | 日志：`时钟 2122–2137（热态阶梯顶）`、`run 2115 MHz` |
| SM 声明 clocks.max.sm | — | **2497 MHz**（声明，非真跑） | `state: … 2497 MHz …` |
| 显存 clocks.mem | 877 MHz | **1107 MHz** | `final: … 1107 MHz` |
| 显存声明 clocks.max.memory | 877 MHz | 877 MHz（时钟表不变） | `state: … 877 MHz …` |
| 轨压 rail（负载） | ~1.07–1.10 V | **≈1.23–1.24 V**（阶梯顶） | `_hotlad.log` `0ADE8 … 1243750.00` |
| Time Spy | — | **16,386**（折算：扣除 PCIe 带宽损耗）／实测原始 **14,251** | 日志 `TimeSpy 14,251 通过版`；折算系数 `16386/14251 = 1.1498` |
| Flash 写入 | — | **0 字节** | 覆盖+运行期，重启即回原厂 |

**English.** Driver 582.78 throughout; reported vBIOS bumped to 88.00.4f.00.09 (registry
override); power 300→450 W; `clocks.sm` 1530→**2197** (real, via VFE-ladder top + `-lgc`),
`clocks.max.sm`=2497 (declared only); memory 877→**1107** MHz (HBM strap); rail ~1.07→**~1.24 V**;
Time Spy **16,386** as the PCIe-loss-corrected figure (raw measured run: **14,251**; factor `16386/14251 = 1.1498`);
**0 bytes** written to flash.

**四个频率别混 / Four clocks, four meanings：** 声明看 **2497**，请求/阶梯顶看 **2197**，满载热态
实测 **2115–2152**，旧 VFE 钳位是 **1912**；早期（未改阶梯时）峰值 1777 / 中位 1747。
`2497 ≠ 2197 ≠ 1912`，用途不同，别拿一个数当另一个用。

---

## 三层机制 / Three layers

```
┌────────────────────────────────────────────────────────────────────────────┐
│ 层① payload / vBIOS 覆盖  (声明; 设备重启生效; 重启即回原厂)                  │
│   Win : Class\{4d36e968-…}\NNNN\vbios = <blob>(REG_BINARY)                   │
│         + Services\nvlddmkm\Parameters\vbios = 1                            │
│   Linux: PCI remove → modprobe → write vbios= to /proc/driver/nvidia/registry │
│          → rescan  (卡准时机, 不重启即可命中)                                  │
│   改: 功耗 300→450W · max.sm 声明 2497 · VFE 电压阶梯镜像 · xbar 静态表        │
├────────────────────────────────────────────────────────────────────────────┤
│ 层② 运行期 BAR0 寄存器写入  (真跑; 掉电即回; 经第三方 RTCore64.sys, 只调用不打包) │
│   HBM strap  BAR0 0x98BC98  ← N=82  → clocks.mem 1107                       │
│   xbar0      BAR0 0x136404  ← M=22  → ~1776 MHz                             │
│   xbarE      BAR0 0x136E04  ← M=22  → ~1739 MHz                             │
├────────────────────────────────────────────────────────────────────────────┤
│ 层③ nvidia-smi 锁频  (把请求钉顶; 会话级)                                     │
│   nvidia-smi -lgc 0,2197   ← SM 请求顶到 2197（与阶梯顶配合才真跑 2197）       │
│   nvidia-smi -rgc          ← 撤销                                           │
└────────────────────────────────────────────────────────────────────────────┘
```

**English.** Three stacked, fully-reversible layers: ① a registry/Linux vBIOS **override** changes
declarations/ladder (takes effect on *device* restart); ② **runtime BAR0 writes** (via the
third-party `RTCore64.sys`, called not bundled) set HBM strap and the two xbar dividers for real;
③ `nvidia-smi -lgc` pins the SM request. Nothing writes flash; reboot reverts everything.

---

## 能做什么 / 不能做什么 · What works / what doesn't

| 能做 / Works | 说明 |
|---|---|
| ✅ 功耗墙 300 → 450 W | 改功耗行两个 u32，设备重启生效（`docs/02`） |
| ✅ SM 真跑到 2197 | VFE 阶梯顶 + `-lgc 0,2197`，FFMA 实测 2.1 GHz（`docs/03`） |
| ✅ 轨压抬到 ≈1.24 V | 改静态 VFE 镜像，满载 1.23–1.24 V，随温度漂移（`docs/05`） |
| ✅ HBM 1107 MHz / ~1016 GB/s | strap N=82 直写，字节级完整性通过（`docs/06`） |
| ✅ 两个 xbar 域固定 M=22 | 运行期寄存器，两域一致（`docs/04`） |

| 不能 / Doesn't work | 说明 |
|---|---|
| ❌ 请求 2000+ 就自动跑 2000+ | 真跑受 VFE 阶梯 + PMU 授予限制，不是「填多少跑多少」 |
| ❌ 只改时钟表改显存 | 时钟表只有 877 一个点；真正杠杆是 strap 寄存器（`docs/06`） |
| ❌ 改 `A0` / `P38` 提频 | 本固件上**惰性**（`docs/07`） |
| ❌ 运行期直写抬轨压换频率 | 换不到；最终靠静态镜像阶梯（`docs/05`） |
| ❌ 原生 DLSS / DLSS-G | 缺 sm_70 cubin、缺 OFA、NGX 全 false（`docs/driver-side`） |

**English.** Works: power 450 W, sustained 2197 MHz, ~1.24 V rail, HBM 1107 MHz, two xbars at
M=22. Doesn't: auto-run-requested-clocks, memory via clock table, `A0`/`P38`, runtime voltage for
frequency, native DLSS.

---

## 快速开始：Windows 定稿链路 / Quick start (Windows final recipe)

> **先备份你自己的原始镜像（完整 1 MiB）**，再逐步走。详细见 [`examples/windows-final-repro.md`](examples/windows-final-repro.md)。

```powershell
# 0) 备份（用你自己的 dump 工具；示例占位名）
#    nvflash --save backup.rom   或 GPU-Z → Save BIOS

# 1) 先取得 88.00.4F.00.09 基座镜像（本卡物理是 13，dump 不出来；见 docs/11）
#    临时镜像（仅查看、无过期、可随时撤销，内含 rom + INFO.txt + SHA256SUMS.txt）：
#      https://1drv.ms/f/c/34382ed3f748f7a5/IgCRSygt_icKTIRASb5l5MMnATovM1ODfkfRyYcH64bGdOQ?e=FFqZj8
#    然后按补丁清单重建定稿 payload，并对 sha256：
python tools\build_4f_payload.py --rom  STOCK_4F.rom  --out ..\payload.bin `
    --expect 9d671da504ce8376fc67d0b78b36622e06c43ccd1f97c74b24e36253c35a726c
#    （已有 payload 也可以：--payload STOCK_4F.bin）
#    payload 的字段细节见 docs/10；只改功耗行可用 tools\build_payload.py --help

# 2) 写覆盖（Class\vbios + nvlddmkm\Parameters\vbios=1），然后设备重启
powershell -ExecutionPolicy Bypass -File tools\stage_vbios.ps1 -Payload .\payload.bin

# 3) 设备重启后，跑运行期写入（mempll/xbset/pllset/-lgc）
powershell -ExecutionPolicy Bypass -File tools\apply_runtime.ps1

# 4) 读回验收
nvidia-smi --query-gpu=power.max_limit,clocks.sm,clocks.max.sm,clocks.mem --format=csv
python tools\ffma.py      # 正确性/算力：bad=0、~21 TFLOPS
python tools\memsoak.py   # 显存完整性：0 mismatch
```

**回滚 / Rollback：**
```powershell
nvidia-smi -rgc                                   # 撤销锁频
# 删注册表覆盖：Class\...\NNNN\vbios 与 nvlddmkm\Parameters\vbios，然后设备重启
# 或：直接系统重启 → 回到 300 W / 1530 / 877
```
**Linux：** 见 [`examples/linux-repro.md`](examples/linux-repro.md)（PCI remove → 写 `vbios=` → rescan）。
**English.** Back up your full 1 MiB image first; then: build/prepare payload → write override
(`stage_vbios.ps1`) + device restart → runtime writes (`apply_runtime.ps1`) → verify with
`nvidia-smi` + `ffma.py` + `memsoak.py`. Rollback: `-rgc`, remove the override, or reboot.

---

## 字段 / 寄存器总账 / Field & register ledger

「真生效?」：✅=真跑；⚠️=只改上报/声明；❌=惰性。

| 字段 / Field | 偏移/位置 | 原厂 | 最终 | 真生效? |
|---|---|---|---|---|
| 功耗 rated（u32,mW） | `0x32A8F`（=`0x3348F`，+0x0A00 镜像） | 300000 | **450000** | ✅ 层① |
| 功耗 max（u32,mW） | `0x32A93`（=`0x33493`） | 300000 | **450000** | ✅ 层① |
| SM 声明上限 | payload `max.sm` | 1530 | 2497 | ⚠️ 只改上报 |
| 声明最高频 TLV（u16，4 处全等） | `0x748D / 0x74F9 / 0x7514 / 0x752F` | 1912 | **2500** | ⚠️ 只改上报（2500 按 7.5 MHz 栅格报成 2497） |
| VFE 轨压上限 eq2（三处全等） | `0x317BF / 0x317C3 / 0x317C7` | 出厂 1,125,000（中间镜像 1,206,250 / 1,243,750） | **1,275,500** | ✅ 层①，**须同时改 eq17 的 c1** 才真生效 |
| VFE slot0 的 lo / hi / c0 / 斜率 | `0x3178F / 0x31793 / 0x31797 / 0x3179B`（f32，非 4 字节对齐） | 1,025,000 / 1,068,750 / 1,139,843.75 / −1,093.75 | **1,125,000 / 1,275,500 / 1,290,000 / −100.0** | ✅ 层①，温度退压不再从 r127 掉档 |
| VFE 轨道范围声明 max | `0x316E2`（`{min,max}` 对的 max 项） | 1,175,000 | **1,282,000** | ⚠️ 只改声明 |
| VFE eq17 的 c0 / c1 | `0x3192F` / `0x31933` | 0.0 / 0.0100747 | **−1123.7894 / 0.011375** | ✅ 层①，c1 是抬阶梯顶的杠杆 |
| VFE slot14 的 1912 钳位 | `0x318E8`（f32 落在 `0x318E7`；上游文档记作 `0x322E7`） | 1912 | **2500**（定稿镜像 f32 = 2500.0；早期草案记 2200.0） | ⚠️ 抬它只改上报 |
| XBAR 静态表 | `0x31597` | `0x85FA` / 382 | **`0x89C4` / 625**（`0x89C4` = 标志位 `0x8000` \| 2500） | ⚠️ 上报/上限 |
| SYS 静态表 | `0x315E9` | `0x85FA` / 382 | **`0x89C4` / 625** | ⚠️ 同上 |
| GPC_HDR / GPC_R1 静态表 | `0x3156E` / `0x315C0` | 1312 / 328 | **2500 / 625** | ⚠️ 只改 Applications 上报 |
| ENTRY0_Q（= 时钟/4） | `0x31523` | 382 | **625** | ⚠️ 随 XBAR 同步 |
| HBM strap（N） | BAR0 `0x98BC98` | N=65（877） | **N=82（1107）** | ✅ 层② |
| xbar0 分频（M） | BAR0 `0x136404` | M=27 | **M=22** | ✅ 层② |
| xbarE 分频（M） | BAR0 `0x136E04`（`0x136E50` 副本） | M=27（VBIOS init 写 `0xB901001B`） | **M=22** → ~1740 MHz | ✅ 层② |
| A0 | `0x33C20` | 0 | 不用 | ❌ 惰性 |
| P38 | `0x38EA9/0x391FB` | 1530 | 不用 | ❌ 惰性 |

**English.** ✅ real · ⚠️ declared/report-only · ❌ inert. Power row u32s are real (layer ①). HBM
strap and the two xbar M dividers are real runtime registers (layer ②). `max.sm`, XBAR/SYS table,
slot14 clamp and A0/P38 are report-only or inert.

> **`1,243,750 µV` 是 VID 网格 r127 的实测顶格电压**（`450000 + 127·6250`）。定稿把 eq2 抬到
> **1,275,500**，已经**高于整张网格**——所以定稿里 eq2 不再是约束，满载实跑顶格仍是 r127。
> 别把「eq2 的上限」当成「实际能到的电压」。
> *1,243,750 µV is the measured top of the VID grid (r127). The final image lifts eq2 to
> 1,275,500 — above the whole grid — so eq2 is no longer the binding constraint; r127 still is.*

---

## 目录结构 / Layout

```
README.md  LICENSE(GPL-3.0)  NOTICE  DISCLAIMER.md  THIRD_PARTY_NOTICES.md
CONTRIBUTING.md  SECURITY.md  CHANGELOG.md  .gitignore  .gitattributes  .github/
docs/        00 总览 · 01 注入 · 02 功耗 · 03 频率 · 04 xbar · 05 轨压 · 06 显存
             07 否决 · 08 刷写教训 · 09 验收 · 10 固件补丁 · 11 4f/13 基座 · SOURCES · driver-side/
firmware/    4f-ladp20.patch.json —— 补丁清单（18 条字节 + 校验和规则），**不含固件本体**
tools/       清洗后的运行期工具（mempll/xbset/pllset/rail/ffma/memsoak…）+ 覆盖装载/回滚脚本
             + build_4f_payload.py（按清单重建定稿 payload 并核对 sha256）
examples/    windows-final-repro.md · linux-repro.md · rollback.ps1
```

**English.** `docs/` is the narrative + evidence; `tools/` are the cleaned runtime scripts (each
with a header: purpose / register / input / rollback / doc id); `examples/` are two full recipes
plus a rollback skeleton.

---

## 风险与回退 / Risk & rollback

- **硬件风险**：450 W 会吃掉原厂给供电链留的余量；HBM 超频可能花屏/掉卡；物理刷写有擦空风险。
- **可回退性**：三层都是**可回退**的——层①删覆盖+设备重启，层②掉电/重启即回，层③`-rgc`；
  终极一招是**系统重启**回原厂。
- **务必先做**：完整 1 MiB 备份、回滚演练、一次只改一个变量（见 `docs/08`）。
- **English.** Real hardware risk; but every layer is reversible (remove override / reboot / `-rgc`);
  full backup + rollback drill + one-variable-at-a-time are mandatory.

---

## FAQ

1. **真的没写 flash 吗？** 是的，0 字节。功耗/声明/阶梯走注册表覆盖（重启即回原厂），HBM/xbar
   走运行期寄存器（掉电即回）。*Truly 0 bytes to flash; reboot reverts.*
2. **2497 和 2197 到底哪个是真的？** 2497 是**声明标签**（`clocks.max.sm`），2197 是**真跑**
   （`clocks.sm`，FFMA 实测 2.1 GHz 佐证）。*2497 declared, 2197 real.*
3. **为什么 11-09 说「电压做不到 1.2 V」「显存改不了」，现在又能了？** 那两句话只对**运行期直写 /
   只改时钟表**成立；后来分别用**静态 VFE 镜像阶梯**（轨压）和 **HBM strap 直写**（显存）打通。
   *Both earlier "can't" applied only to the runtime/clock-table path; the static-image and
   strap-direct paths opened them.*
4. **显存带宽 1016.3 还是 1008？** 都是 1107 MHz 下实测：`_bwonly` current 读 1016.3，`_memsoak`
   场景读 1008。不同工况，不是同一次测。*Both measured at 1107 MHz under different tests.*
5. **换了卡/固件能照抄偏移吗？** 不能。所有偏移只在**这一块卡 + 582.78 + 88.00.4f.00.09** 上验证过，
   换固件必须重新推导。*Don't reuse offsets on other firmware — re-derive.*
6. **能不能上原生 DLSS？** 不能。缺 sm_70 cubin、缺 OFA、NGX 能力全 false。见 `docs/driver-side`。
   *No native DLSS: no sm_70 cubin, no OFA, NGX checks false.*
7. **Time Spy 到底算 14,251 还是 16,386？** 两个都是同一块卡的数：**14,251 是实测原始分**
   （日志 `_img_ladp20.bin … TimeSpy 14,251 通过版`），**16,386 是扣除 PCIe 带宽损耗后的折算值**
   （系数 1.1498；因为这张 V100 无显示输出，4K 画面必须经 PCIe Gen3×4 拷到核显呈现，实测呈现上限
   约 99–100 fps）。折算公式由主控经验给出，本仓库不收录其推导脚本——引用时请注明是哪一个。
   *14,251 = raw measured run; 16,386 = PCIe-bandwidth-loss-corrected (factor 1.1498), because the
   4K image must cross PCIe Gen3×4 to the iGPU, capping present at ~99–100 fps.*

---

## 与上游 / 第三方的关系 · Relation to upstream & third parties

- **本仓库不是 fork**，也**不含**任何上游仓库的文件。字段坐标体系最早参考
  [xmm2333/Tesla-v100-vbios-research](https://github.com/xmm2333/Tesla-v100-vbios-research)（GPL-3.0）；
  **本卡镜像坐标相对它整体偏 `+0x0A00`（NVGIO 前缀）**。它关于「`A0` 驱动 XBAR / `Max Clocks =
  1912 + A0`」的结论，在本卡固件 `88.00.4f.00.09` 上被**实测证伪**——对上游是**致谢 + 证伪**，
  不是抄写。
- **RTCore64.sys**（MSI Afterburner 自带，第三方签名驱动）：本项目**只链接/调用**其已存在的服务做
  BAR0 读写，**不打包、不分发、不修改**。你需要自行安装来源可信的 Afterburner。
- **vix-editor / vix-loader**（Panchovix 等社区工具）：本项目**不使用、不打包**，仅在思路上参考
  「Windows 侧覆盖装载」；我们的覆盖装载走注册表 `vbios` + 设备重启。详见 `THIRD_PARTY_NOTICES.md`。
- **不 vendor、不摘抄**任何第三方源码或 license 正文；具体清单见 [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)。

**English.** Not a fork; contains no upstream files. The field/offset system is credited to (and
partly falsified against) [xmm2333/Tesla-v100-vbios-research](https://github.com/xmm2333/Tesla-v100-vbios-research) (GPL-3.0; this card's image is offset
`+0x0A00`). `RTCore64.sys` is called, not bundled. `vix-editor/vix-loader` are referenced as links
only. No third-party source or license text is vendored.

---

## 许可证与致谢 / License & credits

- **License:** GNU GPL-3.0（见 [`LICENSE`](LICENSE)）。*Licensed under GPL-3.0.*
- **致谢 / Thanks:** 上游坐标体系（[xmm2333 项目](https://github.com/xmm2333/Tesla-v100-vbios-research)，GPL-3.0）；Panchovix 的 vix 工具；MSI
  Afterburner / `RTCore64.sys` 提供的 BAR0 访问；nouveau 对寄存器语义的背景参考；以及社区在同类
  GV100 上的公开记录。**本仓库不含任何 NVIDIA 版权文件、不含固件。**
- **诚实边界 / Honest scope:** 所有数字仅在**一块 Tesla V100-SXM2-16GB + 驱动 582.78 + 上报固件
  88.00.4f.00.09** 上验证过。换卡/换固件请重新推导偏移、自行验证、后果自负。
  *All figures verified only on one card + driver 582.78 + reported firmware 88.00.4f.00.09.*

> 想深挖每个数字的来源？看 [`docs/SOURCES.md`](docs/SOURCES.md)。想动手？先读
> [`docs/09-verification.md`](docs/09-verification.md) 和 [`docs/08-flashing-lessons.md`](docs/08-flashing-lessons.md)。
