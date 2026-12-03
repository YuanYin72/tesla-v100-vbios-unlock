# 01 · 注入机制：两层 / Injection — two layers

> 我们**不写 flash**。一切都靠两层「内存态/注册表态」的东西叠加，重启即回原厂。
> 本文讲这两层各是什么、怎么装、什么时候生效、怎么回退。
> We never write flash. Everything is two stacked in-memory/registry layers; a reboot
> reverts it. This page covers both layers, how to apply, when they take effect, rollback.

## 层①：vBIOS 覆盖（payload 覆盖）/ Layer ① — vBIOS payload override

驱动在**每个模块生命周期第一次**枚举适配器时，会读一次「覆盖用 vBIOS blob」。我们把这个
blob 塞进去，于是驱动/PMU 看到的是改过的功耗行、VFE 电压阶梯、`max.sm` 声明、xbar 静态表。

### Windows

1. 准备 payload：**基座必须是 `88.00.4F.00.09`**——本卡物理 EEPROM 是 `88.00.13.00.02`，
   **dump 出来的是 13，不是 4f**（见 [`11-base-image-4f-vs-13.md`](11-base-image-4f-vs-13.md)）。
   拿到 4f 容器后切 `rom[0x0A00:0x50A00]`（327,680 B），或用
   [`../tools/build_4f_payload.py`](../tools/build_4f_payload.py) 按
   [`../firmware/4f-ladp20.patch.json`](../firmware/4f-ladp20.patch.json) 重建定稿镜像并核对
   sha256（见 [`10-firmware-patch.md`](10-firmware-patch.md)）。只改功耗行的轻量路线可用
   `tools/build_payload.py`。产物示例名 `payload.bin`。
2. 写入**适配器 Class 键**的 `vbios`（REG_BINARY）：
   `HKLM\SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}\NNNN`
   （`NNNN` 是匹配 `VEN_10DE` 的那个子键，脚本会自动找）。
3. 再置一个开关：`HKLM\SYSTEM\CurrentControlSet\Services\nvlddmkm\Parameters\vbios` = DWORD `1`。
4. **设备重启**让驱动重新初始化（`pnputil /restart-device <instance>`，或禁用/启用设备）。
   注意：是**设备重启**不是**系统重启**；见下文「生效时机」。

参考脚本：`tools/stage_vbios.ps1`（清洗自定稿 `_restore14251_stage.ps1`）。

### Linux

不重启即可命中（约 30 秒一轮）：卸载内核模块 → 把设备从 PCI 总线摘掉 → 重新 `modprobe` →
在**设备"上线之前"**把 `vbios=` 写进 `/proc/driver/nvidia/registry` → `rescan`。顺序很关键，
必须在驱动第一次枚举之前写好。参考 `tools/apply_linux.sh`（骨架，见 `examples/`）。

### 生效时机 / When it takes effect

- 驱动只在**第一次适配器初始化**时读这个 blob。要它生效，必须让设备重新走一次初始化：
  **设备重启**（restart-device）即可，**不需要系统重启**。
- 覆盖是驱动级、POST 之后才应用；它改的是「驱动/PMU 看到的东西」，**不动物理 EEPROM**。

### 回退 / Rollback

删掉 `...\Class\{…}\NNNN\vbios` 值和 `...\nvlddmkm\Parameters\vbios`，再设备重启；或直接
系统重启并以不带覆盖的方式启动。本卡上「重启即回 300 W / 1530 / 877」。

## 层②：运行期 BAR0 寄存器写入 / Layer ② — runtime BAR0 writes

覆盖能改**声明**和**静态表**，但有些东西（HBM strap、两个 xbar 域的分频）是**运行期寄存器**，
必须在系统起来、设备正常运行后，通过 BAR0 直接改。我们借第三方签名驱动 `RTCore64.sys`
（MSI Afterburner 自带）提供的服务来读写 BAR0——**只调用、不打包、不分发**。

| 改什么 | 寄存器 | 工具 | 效果 |
|---|---|---|---|
| HBM strap | BAR0 `0x98BC98` | `tools/mempll.py write 82` | `clocks.mem` → 1107 MHz |
| xbar0 分频 | BAR0 `0x136404` | `tools/xbset.py 22` | xbar0 → M=22 (~1776 MHz) |
| xbarE 分频 | BAR0 `0x136E04` | `tools/pllset.py xbarE 22` | xbarE → M=22 (~1739 MHz) |

这些写入**掉电/重启即回原值**，不碰 flash。参考 `tools/apply_runtime.ps1`（清洗自定稿
`_restore14251_apply.ps1`：先 `sc start RTCore64`，再依次 mempll / xbset / pllset / -lgc）。

## 层③：nvidia-smi 锁频 / Layer ③ — clock pin

`nvidia-smi -lgc 0,2197`：把 SM 的最小/最大锁到 `0,2197`，即请求顶在 2197。真正跑到 2197
还需要 VFE 阶梯顶配合（见 `03-clock-wall.md`）。撤销：`nvidia-smi -rgc`。

## 三层怎么叠 / How they stack

- 层①（覆盖）决定「上限/声明/静态表/电压阶梯」——**必须先做，且设备重启**。
- 层②（运行期）决定「HBM 与两 xbar 的真实频率」——**设备正常运行后做**。
- 层③（`-lgc`）把 SM 请求钉到顶——**最后做**。
- 定稿一键链路见 `examples/windows-final-repro.md`。

## 安全 / Safety

- BAR0 直写、注册表写入都是**高权限、可致不稳**的操作。只在你自己能承受变砖的机器上做。
- 只对你**验证过 sha256** 的镜像操作（4f 基座 `74771178…`，定稿 `9d671da5…`）。不要用来历
  不明的镜像，也不要拿 4f 的坐标去改 13 的镜像（见 `docs/11`）。
- 先读 `docs/09-verification.md` 与 `docs/08-flashing-lessons.md`。
