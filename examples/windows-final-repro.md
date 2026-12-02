# Windows 定稿复现 / Windows final reproduction

> 目标：在一块 Tesla V100-SXM2-16GB（驱动 582.78，上报固件 88.00.4f.00.09）上，复现
> **450 W / 2197 MHz / ≈1.24 V / HBM 1107 MHz**。**0 字节写 flash**；全部可回退。
> 文件名均为占位符。**先备份 + 先读 `docs/09-verification.md`。**

## 预备 / Prerequisites

- 管理员权限 Windows；已安装来源可信的 **MSI Afterburner**（提供 `RTCore64.sys`，本仓库只调用不打包）。
- `python` 在 PATH；把 `tools/` 下所有脚本与 `rtcore.py` 放在同一目录。
- **先 dump 你自己的原始镜像**（完整 1 MiB），例如 `your-dump.rom`，并存好备份。**没备份别动手。**

## 步骤 / Steps

### 0) 记基线
```powershell
nvidia-smi --query-gpu=name,driver_version,vbios_version,clocks.sm,clocks.max.sm,clocks.max.memory,power.max_limit,clocks.mem --format=csv
```
抄下来存档（原厂应约 `1530 / … / 877 / 300W / 877`）。

### 1) 生成/准备 payload
用 `tools/build_payload.py` 从你自己的 dump 生成功耗行=450 W、静态表符合最终口径的 payload；
再用 `tools/mk_*.py` / `tools/ladpin.py` 按 `docs/05-voltage-rail.md` 编辑 VFE 电压阶梯镜像。
产物放到 `tools/payload.bin`（或改 `stage_vbios.ps1` 的 `-Payload`）。

> 你不必一次做到位：可以先用 `build_payload.py` 只把功耗行改到 450 W 验证第 1 层能生效，
> 再逐步加 VFE 阶梯改动。**一次只改一个变量。**

### 2) 写覆盖 + 设备重启（层①）
```powershell
powershell -ExecutionPolicy Bypass -File tools\stage_vbios.ps1 -Payload tools\payload.bin
# stage_vbios.ps1 写完 Class\...\NNNN\vbios 与 nvlddmkm\Parameters\vbios=1 后：
pnputil /restart-device "<你的显示适配器 instance id>"   # 设备重启（不是系统重启）
```
设备重启后 `nvidia-smi` 应能读到 `power.max_limit = 450.00 W`（若不能，回滚排查）。

### 3) 运行期写入（层②+③）
```powershell
powershell -ExecutionPolicy Bypass -File tools\apply_runtime.ps1
# 内部：sc start RTCore64 → mempll write 82 → xbset 22 → pllset xbarE 22 → nvidia-smi -lgc 0,2197
```

### 4) 验收（四道门，见 docs/09）
```powershell
nvidia-smi --query-gpu=power.max_limit,clocks.sm,clocks.max.sm,clocks.mem --format=csv
# 期望：450.00 W / ~2197 / 2497 / 1107
python tools\ffma.py       # 正确性 bad=0，~21 TFLOPS
python tools\memsoak.py    # 显存完整性 0 mismatch
```
再跑一次 3DMark Time Spy（定稿通过版实测原始 **14,251**；扣除 PCIe 带宽损耗的折算值 **16,386**）。

## 出问题怎么办 / If it breaks

- 设备消失 / `nvidia-smi` 报错 → 立刻 **回滚**（见下）后排查。
- 掉卡/花屏 → 多半是 HBM strap 或 xbar 太激进：`mempll write 65`、xbar 回原值、或重启。
- 完全起不来 → 系统重启（回原厂）；若有物理刷写步骤，用你事先的 1 MiB 备份恢复（见 `docs/08`）。

## 回滚 / Rollback

见 [`rollback.ps1`](rollback.ps1)：撤销锁频、写回原 strap、删除注册表覆盖，最后重启。
