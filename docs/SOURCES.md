# SOURCES · 每个数字 → 源文件 → 原话

> 这是 `FACT_SHEET` 的整理版：**每个关键数字**都给出「源文件:行 + 原话摘录」。源文件是作者本地
> 的实验记录（本仓库**不收录**这些原始日志/镜像，只引用其结论与原文）。
> Every key figure: source file:line + verbatim excerpt. The raw logs/images are NOT included in
> this repo — only their conclusions and quotes are cited here.

字段顺序（读来源行时的对照）：`driver, vbios(上报), clocks.sm, clocks.max.sm, clocks.max.memory, power.max_limit, clocks.mem`。

## 1. 最终配置总账 / Final ledger

| 值 | 来源 | 原话 |
|---|---|---|
| 驱动 582.78 | `_restore14251_apply.log:3` | `state: 582.78, 88.00.4f.00.09, 2197 MHz, 2497 MHz, 877 MHz, 450.00 W, 1107 MHz` |
| 上报 VBIOS 88.00.4f.00.09（覆盖镜像；物理真身 88.00.13.00.02） | `_restore14251_apply.log:3`；`PMU_DVFS_实验记录.md` | `版本 | 88.00.13.00.02 | 88.00.4f.00.09` |
| clocks.sm 2197 / max.sm 2497 / max.memory 877 / power 450.00 W / mem 1107 | `_restore14251_apply.log:9` | `final: 2197 MHz, 2497 MHz, 1107 MHz, 450.00 W, 38` |
| 空闲回 135 MHz | `_restore14251_apply.log:43` | `state: … 135 MHz, 2497 MHz, 877 MHz, 450.00 W, 1107 MHz` |
| Time Spy 实测原始 14,251 | `PMU_DVFS_实验记录.md` | `stage _img_ladp20.bin（sha16 9d671da504ce8376，TimeSpy 14,251 通过版）` |
| Time Spy 折算 **16,386** | 主控经验公式（扣除 PCIe 带宽损耗） | `16386 / 14251 = 1.1498`。背景：4K 下画面要经 PCIe Gen3×4 拷到核显呈现，实测呈现上限约 99–100 fps；本仓库**不收录**该折算公式的推导脚本，折算值不作为实测引用 |

## 2. 功耗 300 → 450 W

| 值 | 来源 | 原话 |
|---|---|---|
| payload 镜像 327680 B sha `9d671da504ce8376…` | `_restore14251_stage.log:2` | `blob len=327680 sha256=9d671da504ce8376fc67d0b78b36622e06c43ccd1f97c74b24e36253c35a726c` |
| 450000 mW @ `0x32A8F/0x32A93`（=`+0x0A00` 镜像 `0x3348F/0x33493`） | `PMU_DVFS_实验记录.md` | `0x32A8F / 0x32A93 | 0x0493E0 → 0x06DDD0 | 功耗 300000 → 450000 mW` |
| 两个 u32 一起写 | `build_payload.py`（V2 源，早期） | `# 3) 功耗行：rated 与 max 两个 u32 都要写`；`row['at']+6 / +10` |
| Class 键 `vbios` REG_BINARY + `Parameters\vbios=1` | `_restore14251_stage.ps1:17,24-25` | `Set-ItemProperty $p -Name vbios -Type Binary -Value $b`；`Parameters\vbios = 1` |
| 设备重启生效 | `PMU_DVFS_实验记录.md` | `tag restore20b → restart-device → OK/CM_PROB_NONE` |

## 3. 频率 2197（声明 2497）

| 值 | 来源 | 原话 |
|---|---|---|
| max.sm 2497 = 声明 2500 按 7.5 栅格落 2497.5 | `PMU_DVFS_实验记录.md` | `clocks.max.sm 2197 → 2497；Applications Clocks/Default = 2500`；`按 7.5 MHz 栅格落 2497.5 → 显示 2497` |
| 声明只改上报、不动天花 | `PMU_DVFS_实验记录.md` | `声明只改上报值，不动 PMU 的频率天花`；`阶梯顶端 f_max = 2197，max.sm 声明 2497 只是驱动侧标签` |
| 真跑 2197 靠 `-lgc 0,2197` + 阶梯顶 | `_restore14251_apply.log:8` | `lgc: GPU clocks set to "(gpuClkMin 0, gpuClkMax 2197)" … All done.` |
| 冷态 r121–r122=2197、r127=2212 | `PMU_DVFS_实验记录.md` | `冷态（26 ℃）阶梯：r121-r122=2197 … r127=2212`；`时钟 2122–2137（热态阶梯顶）` |

## 4. 轨压 ≈1.24 V

| 值 | 来源 | 原话 |
|---|---|---|
| 阶梯公式 450000+idx·6250 → 1,243,750 | `PMU_DVFS_实验记录.md` | `电压列逐点精确等于 450000 + idx*6250（128/128 命中），从 0.45 V 线性升到 1.24375 V` |
| 11-09「做不到 1.2 V」 | `结案_V100_电压与显存目标_2026-11-09.md:17` | `VFE 可调上限 = 1,156,250 µV（平台首行 r113）` |
| 结构性不可达原话 | `PMU_DVFS_实验记录.md` | `1.24 V 那一段不是坏了，是结构性不可达` |
| 打通：抬 eq2 + 削平台 eq17 c2 | `PMU_DVFS_实验记录.md` | `轨压 = min(模型请求值, eq2)，现在 eq2 就是那个天花板`；`杠杆：eq17 的二次项 c2…把 |c2| 降到 2.6432e-9` |
| 满载恒 r127=1,243,750 | `PMU_DVFS_实验记录.md` | `满载 49–52 ℃ 轨压恒为 r127 = 1,243,750 µV` |
| 实读 rail | `_tsmon.log` / `_hotlad.log` | `6.2 rail=1237500 2145 MHz, 1107 MHz, 379.77 W, 52, P0`；`21:44:13 0ADE8 4997D330 1243750.00` |
| 低温回落到 ~1.11 V | `PMU_DVFS_实验记录.md` | `46 ℃ 满载 0x0ADE8 = 1,106,250 µV（r105）/ 1,112,500（r106）` |

## 5. 显存 1107 MHz / 带宽 1016.3 GB/s

| 值 | 来源 | 原话 |
|---|---|---|
| strap 字 `0x00010000|(N<<8)|0x02`，f=27·N/2，REG `0x98BC98`，stock `0x00014102` | `_mempll.py` | `def word(n): return 0x00010000 | ((n & 0xFF) << 8) | 0x02`；`STOCK = 0x00014102 M=1 N=65 P=2 -> 877.5 MHz` |
| 写 82 → 1107，rc=0 | `_restore14251_apply.ps1:22`；`_restore14251_apply.log:5` | `mempll write82 rc=0` |
| 1107 带宽 1016.3 GB/s（current） | `_bwonly.txt` | `current | 1016.3 GB/s | 8.5 ms | warm=8s | 03:16:55`；`at1107 | 1006.8 GB/s`；`ratio-prep | 1018.2 GB/s` |
| 交叉核对 1008 GB/s（memsoak） | `PMU_DVFS_实验记录.md` | `带宽 877.5 原厂 804.7 GB/s → 1107 时 1008 GB/s，+25.3%` |
| 完整性 N=82 PASS / N=85 FAIL / N=86 起不来 | `PMU_DVFS_实验记录.md` | `82 → 1107 → 1008.2 GB/s 2 轮全过 PASS`；`85 → 1147.5 → 1040.0 FAIL`；`86 → 1161 起不来` |
| 时钟表只有 877 | `结案_…2026-11-09.md` | `整个 328 行的支持时钟表里，Memory 只有一条 877 MHz` |

## 6. 两个 xbar 域

| 值 | 来源 | 原话 |
|---|---|---|
| xbar0 `0x136404` 域 id=3，N=193 M=22→1776.5 | `_xbset.py`；`PMU_DVFS_实验记录.md` | `0x136404 holds whatever POST/VBIOS wrote (B901001B, M=27)` |
| xbarE `0x136E04` 域 id=2，N=189 M=22→1739.3 | `_pllset.py`；`PMU_DVFS_实验记录.md` | `xbarE: (0x136E04…), PMU domain id=2, GPU-Z CrossbarClock` |
| 换算 f=202.5·N/(M·P)；只有 M 持久 | `PMU_DVFS_实验记录.md` | `f = 202.5·N/(M·P)`；`往 0x136E50 写 N=193：…写不进去…只有 M 是持久的旋钮` |
| 静态表 XBAR 0x31597 / SYS 0x315E9（早期目标 478） | `vREADME.md`（V2 源，早期） | `| 0x31597 | XBAR 频率/比率 | 0x85FA/382 | 0x8778/478 |` |

## 7. 验证数字

| 值 | 来源 | 原话 |
|---|---|---|
| M=22 → 21.26 TFLOPS，bad=0；MHz=TFLOPS/0.01024 | `_ffma.py`；`PMU_DVFS_实验记录.md` | `MHz = TFLOPS/0.01024`；`22 2126–2135 MHz 21.26 TFLOPS 存活 0` |
| 21.6 TFLOPS 高于 1770 上限 18.12 约 19% | `PMU_DVFS_实验记录.md` | `21.6 TFLOPS 已高于 1770 MHz 的绝对上限（18.12）19%…硅片确实在 2.1 GHz 上跑` |

## 8. 失败 / 否决

| 值 | 来源 | 原话 |
|---|---|---|
| 擦空事故（2026-10-26 00:16，回读全 0xFF，1 MiB 备份救回） | `PMU_DVFS_实验记录.md`；`_ref_scvxzf1/01-总览与结论.md:6` | `擦除成功、写入失败，回读全 0xFF…靠动手前用编程器读的 1 MiB 完整备份重写，才救回来` |
| 跨 SKU：NPDS2 → CM_PROB_FAILED_POST_START，自动回滚 | `TITANV_移植实测.md` | `仅换入 Titan V 的 NPDS2…CM_PROB_FAILED_POST_START，驱动起不来 → 自动回滚` |
| A0 惰性（0x33C20=0，+100/+200/+300 无反应） | `_ref_scvxzf1/01-总览与结论.md:74` | `A0 出厂偏移 0x33C20 | 0 | ❌ 惰性（+100/+200/+300 全无反应）` |
| P38 惰性（设 1200 仍跑 1777） | `_ref_scvxzf1/01-总览与结论.md:75` | `P38 … ❌ 惰性（含压到 1200 仍跑 1777 的反向验证）` |
| 改板/OTP 被否（用户「不能动硬件」） | `结案_…2026-11-09.md` | `改板授权 已否决（2026-11-09，用户原话：『不能动硬件』）` |
| RTCore64 第三方（只调用不打包） | `PMU_DVFS_实验记录.md`；`_restore14251_apply.log:4` | `MSI Afterburner 自带的 RTCore64.sys（WHQL 签名…）`；`RTCore64 already running` |

## 9. 驱动侧（详见 `driver-side/README.md`）

| 结论 | 来源（driverwork 报告） | 原话 |
|---|---|---|
| 621.24 GameReady 无 Volta(1DB1) | `REPORT.md` | `621.24 GeForce DCH 包不含 Tesla V100 / GV100 支持…DEV_1DB1…全部 0 命中…最低支持架构为 Turing` |
| 582.78 GRID 原生支持 V100 | `REPORT.md` | `582.78 GRID/Server 包原生支持 V100…nvgridsw.inf 第 191 行即本机条目` |
| 仅改 INF 不可行 | `REPORT.md` | `结论：「仅改 INF」不可行…Code 43…蓝屏风险` |
| DLSS 不可能（sm_70 cubin 缺 / DLSS-G 缺 OFA / NGX 全 false） | `V100_NATIVE_DLSS_FEASIBILITY_REPORT.md` / `V100_DLSS_FINAL_REPORT.md` | `InitCubins 返回 0xFFFFFF98…没有 sm_70 镜像`；`dlss1/2/3/3G 全部 false`；`14/53 NN 核全部 JIT 失败` |
