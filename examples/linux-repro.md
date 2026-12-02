# Linux 复现 / Linux reproduction

> 目标同上：在 V100-SXM2（驱动 582.78）上复现 450 W / 2197 / ≈1.24 V / HBM 1107 MHz。
> Linux 侧的**覆盖装载**走「PCI remove → 写 `vbios=` → rescan」这条内存态路径，**不写 flash**。
> 文件名均为占位符；需要 root；**会中断图形会话**，请从 TTY / SSH 执行。

## 前置 / Prerequisites

- 已装 NVIDIA 582.78 驱动；`python`、`lspci` 可用；把 `tools/` 放同一目录。
- **先备份你自己的完整 1 MiB 镜像**（例如 `nvflash --save` 或外部方式），存好。没备份别动手。

## 覆盖装载（层①）/ Override (layer ①)

`tools/apply_linux.sh` 已封装这条链路（`docs/01-injection.md`）：

```bash
sudo bash tools/apply_linux.sh tools/payload.bin 0000:04:00.0
```
它做的事：
1. `rmmod nvidia_drm nvidia_modeset nvidia_uvm nvidia`
2. 把 GPU 从 PCI 总线摘下：`echo 1 > /sys/bus/pci/devices/<BDF>/remove`
3. `modprobe nvidia`（只加载核心，让它在"上线前"读 registry）
4. 把 payload 写进 `/proc/driver/nvidia/registry`：`{ printf 'vbios='; cat payload.bin; } > /proc/driver/nvidia/registry`
5. `echo 1 > /sys/bus/pci/rescan` 让设备重新枚举、从你的镜像初始化

> 关键：**必须在驱动第一次枚举设备之前**把 `vbios=` 写好，否则不生效。整套约 30 秒一轮，无需重启。

## 运行期写入（层②③）/ Runtime (layers ②③)

Linux 侧没有 RTCore64（那是 Windows 的）。运行期 BAR0 写入需要**你自己的 BAR0 访问方式**
（例如内核模块 `mmap` BAR0，或厂商工具）。本仓库的 `mempll.py` / `xbset.py` / `pllset.py`
是基于 RTCore64 的 Windows 实现，**不能直接在 Linux 跑**。

- 若你走 Linux，请用等价的 BAR0 访问去写同样三个寄存器（`0x98BC98` / `0x136404` / `0x136E04`），
  语义见 `docs/04-xbar-domains.md`、`docs/06-memory-clock.md`。
- SM 锁频仍可用 `nvidia-smi -lgc 0,2197`。

## 验收（四道门）/ Verify

```bash
nvidia-smi --query-gpu=power.max_limit,clocks.sm,clocks.max.sm,clocks.mem --format=csv
python3 tools/ffma.py       # 需 CUDA/PyCUDA 环境；正确性 bad=0
python3 tools/memsoak.py    # 显存完整性 0 mismatch
```
（`ffma.py`/`memsoak.py` 用 CUDA driver API；Linux 下同理可用，路径按需调整。）

## 回滚 / Rollback

```bash
sudo rmmod nvidia_drm nvidia_modeset nvidia_uvm nvidia
sudo modprobe nvidia nvidia_uvm nvidia_modeset nvidia_drm
nvidia-smi -rgc
# 或直接重启：覆盖只在内核内存里，reboot 即回原厂
```

> ⚠️ `apply_linux.sh` 是**骨架**：不同发行版 `/proc/driver/nvidia/registry` 的可写性、模块名、
> IOMMU/PCI 拓扑可能不同，请按你的环境核对后再跑。出问题先回滚。
