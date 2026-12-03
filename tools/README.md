# tools/ 脚本索引 / Tool index

每个脚本都处理**你自己 dump 的**镜像或**你自己卡上的**运行期寄存器；仓库不含任何固件。
所有 `.py` 通过 `python -m py_compile`。用前先读 `docs/09-verification.md` 与 `docs/08-flashing-lessons.md`。

> 多数 `.py` 依赖同目录的 `rtcore.py`（RTCore64.sys 的 BAR0 封装）。把脚本和 `rtcore.py` 放一起、
> **管理员身份**运行。第三方驱动 `RTCore64.sys` 由 MSI Afterburner 提供，本仓库**只调用不打包**。

## 运行期工具 / Runtime tools（BAR0，掉电即回）

| 脚本 | 用途 | 动哪个字段/寄存器 | docs | 输入 | 回退 |
|---|---|---|---|---|---|
| `rtcore.py` | RTCore64 BAR0 读写封装（被其它工具 import） | 通用 BAR0 | 01 | 被 import / 可单独 probe | 按调用 |
| `mempll.py` | 读写 HBM2 PLL strap | BAR0 `0x98BC98`（N 决定频率） | 06 | `write <N> [--go]` / `read` | `write 65` / 重启 |
| `xbset.py` | 写 xbar0 后分频 M | BAR0 `0x136404`（低字节 M） | 04 | `<M>` | 改回原 M / 重启 |
| `pllset.py` | 写某 0xB9 PLL 块 M 并校验 | `0x136404/0x136604/0x136E04/0x132A04` | 04 | `<block> <M>` | 改回 / 重启 |
| `readpll.py` | 只读打印四 PLL 块 + HBM strap | 只读 | 04 | 无 | 只读 |
| `pllstate.py` | 只读 dump 四 PLL + strap | 只读 | 04 | 无 | 只读 |
| `pllscan_live.py` | 只读扫描 0xB9 PLL 块 | 只读 | 04 | 无 | 只读 |
| `rail_now.py` | 只读采样轨压 | 只读（NVAPI） | 05 | `[秒]` | 只读 |
| `railmon.py` | 只读记录 Vcore 设定点→CSV | 只读（`0x0ADE8`） | 05 | `[秒] [间隔]` | 只读 |
| `vidwatch.py` | 只读监视 PLL 分频跳变 | 只读 | 05 | `[秒] [间隔]` | 只读 |
| `allmax.py` | 一次应用稳定最大值（HBM+xbar0+xbarE） | `0x98BC98/0x136404/0x136E04` | 04 | `[N] [M0] [ME]` | 重启 |
| `pmudump.py` | 只读 dump PMU falcon 块 | 只读 | 00 | 无 | 只读 |
| `st.py` | 只读状态 dump（PLL+smi+ladder） | 只读 | 04 | 无 | 只读 |
| `dwtest.py` | 诊断 ladder 写入手法的四种方言 | 诊断写 ladder 行（恢复） | 05 | 无 | 读回恢复该行 |

## 验证 / 正确性 / 完整性 / Verification

| 脚本 | 用途 | docs | 输入 | 回退 |
|---|---|---|---|---|
| `ffma.py` | FFMA 负载 + 正确性（8 链收敛到 8.0） | 09 | `[秒]` | 只读 |
| `ffma2.py` | 更密 FFMA（逼近 TimeSpy 温度） | 09 | `[秒] [pi]` | 只读 |
| `memsoak.py` | HBM 满载 + 字节级完整性 | 06 | `[passes] [iters]` | 只读/无寄存器写 |
| `bench_win.py` + `bench.ptx` | 算力/频率验收压测件 | 09 | 见脚本 | 只读 |

## 镜像编辑（静态，生成新镜像）/ Image editing

| 脚本 | 用途 | 动哪个字段 | docs | 输入 | 回退 |
|---|---|---|---|---|---|
| `imgpll.py` | 解码镜像内 PLL 指令流 | 只读解析 | 03 | `[image.bin]` | 只读 |
| `imgscan.py` | 扫描镜像内 PLL 寄存器地址 | 只读解析 | 03 | `[image.bin]` | 只读 |
| `ladpin.py` | 把一段 ladder 行钉到 (f,V) | ladder 行 `0xD074+24*r` | 05 | `show/pin/orig …` | `orig` 子命令 |
| `mk_flat.py` | 改 eq17.hi + c1 | `0x3192B/0x31933`+校验 | 05 | `<base> <hi> <c1> <out>` | 用原镜像 |
| `mk_c0.py` | 改 eq17.c0 平移阶梯 | `0x3192F`+校验 | 05 | `<base> <c0> <out>` | 用原镜像 |
| `mk_c2.py` | 改 eq17.c0+c2 削平台 | `0x3192F/0x31937`+校验 | 05 | `<base> <c0> <c2> <out>` | 用原镜像 |
| `mk_vtop.py` | 改 eq17.c0 抬整条阶梯 | `0x3192F`+校验 | 05 | 改 BASE | 用原镜像 |
| `build_payload.py` | 构建 payload 的功耗行/静态表部分（默认 450 W） | 功耗 u32 / xbar 静态表 | 02 | `--power` | 用原镜像 |
| `build_4f_payload.py` | 按补丁清单重建定稿 payload 并核对 sha256 | `firmware/4f-ladp20.patch.json` 的 18 条 + 3 个块尾 | 10 | `--rom`/`--payload` `--out` `[--expect]` | 基座只读，输出另存 |

## 覆盖装载 / 回滚 / Apply & rollback

| 脚本 | 用途 | docs | 输入 | 回退 |
|---|---|---|---|---|
| `stage_vbios.ps1` | 写注册表 vBIOS 覆盖（需设备重启） | 01 | `-Payload <payload>`；可选 `-OnlyIndexes 3,4`、`-DryRun` | 删注册表值 + 设备重启 |
| `apply_runtime.ps1` | 运行期一键：mempll+xbset+pllset+`-lgc` | 01 | `-MemN 82 -XbarM 22 -XbarEM 22 -SmCap 2197`（默认=本卡定稿值） | `-rgc` / `mempll write 65` / 重启 |
| `apply_linux.sh` | Linux 侧覆盖装载（PCI remove→写 vbios=→rescan） | 01 | `<payload.bin> [PCI]` | rmmod/modprobe 或重启 |

> 文件名约定：`build_payload.py` 默认把功耗目标设 450 W；VFE 电压阶梯镜像用 `mk_*` / `ladpin.py`
> 另行生成。所有 `_img_*.bin` 是**你自己的**镜像占位名。
> `build_4f_payload.py` 只吃 `88.00.4F.00.09` 基座：本卡物理 EEPROM 是 `88.00.13.00.02`，
> 送进来会被**拒绝**（见 `docs/11-base-image-4f-vs-13.md`）；定稿重建的 sha256 必须等于
> `9d671da504ce8376…5a726c`（见 `docs/10-firmware-patch.md`）。

## 编码约定 / Encoding

- `.ps1` 一律 **UTF-8 with BOM**：Windows PowerShell 5.1 否则会把中文注释读成乱码并报语法错误。
- `.py` / `.md` / `.sh` 用 **UTF-8 无 BOM + LF**（见 `.gitattributes`）。
- 提交前自检：`python -m py_compile tools/*.py`、`bash -n tools/*.sh`、
  PowerShell 里 `[scriptblock]::Create((Get-Content -Raw x.ps1))` 或 Parser::ParseFile。
