# 驱动侧 / 软件侧：GameReady vs GRID，以及为什么 V100 不可能原生 DLSS

> # ⚠️ 本页非硬件、与本仓库的 vBIOS 解锁无关
> # ⚠️ NO NVIDIA FILES. 本目录不含任何 NVIDIA 版权文件、不含驱动、不含注入方案。
> # ⚠️ This page is about the driver/software side only. No NVIDIA binaries are included.

> **一句话结论**：V100（GV100 / Volta / SM70）在「不改内核、不进测试模式、只用用户态」的约束下，
> **无法启用原生 DLSS / DLSS-G**；新版 GeForce GameReady 包内**根本没有** Volta 支持，只有 582.78
> GRID/Server 包原生支持。社区替代（OptiScaler 注入类）有反作弊封号风险，**本仓库不采用、不提供**。

## 1. GameReady vs GRID/Server：Volta 到底有没有

- **621.24 GeForce GameReady（DCH）包不含 V100 / GV100**：全包 47 个 INF 中，`DEV_1DB1`、`1DB1`、
  `GV100`、`Volta`、`V100` 全部 **0 命中**；43 个显示 INF 的设备 ID 并集 284 个，最小 `0x1E02`
  （Turing TU102）——**最低支持架构已是 Turing**。
- **582.78 GRID/Server 包原生支持 V100**：唯一 INF `Display.Driver\nvgridsw.inf` 第 191 行即本机条目
  `…PCI\VEN_10DE&DEV_1DB1&SUBSYS_121210DE`，名称 `"NVIDIA Tesla V100-SXM2-16GB"`。
- **建议**：V100 继续留在 **582.78 GRID/Server DCH** 上用；不要装 621.24 还期待 V100 可用。

## 2. 「只改 INF」能不能让 V100 上 GameReady？——不能

- 新内核 `nvlddmkm.sys`（r620）里 GV100 只剩 1 条调试符号；缺 `CNvDisplay_Volta_GV100`、
  `fifoChannelGroupEnable/Disable_GV100`、`kchangrpUpdateSubcontextMask_GV100`、`ActiveHeadPreVolta/
  VoltaDiag` 等初始化/显示/FIFO 代码，UTF-16 架构名表从 Turing 起。
- 即使改 INF 强行绑定，Windows 也只会把 V100 绑到**一个已无 GV100 代码的内核驱动**上 → 设备无法
  启动（Code 43）/初始化失败，存在蓝屏风险。二进制移植同样不可行/不建议。**必须改签名内核驱动**，
  破坏 WHQL 签名且无源码——不可行。

## 3. 为什么 DLSS / DLSS-G 在 V100 上不可能（三道独立阻塞）

1. **没有 `sm_70` 的 cubin**：`NvAPI_GPU_GetArchInfo → smArch=unknown → InitCubins` 返回
   `0xFFFFFF98`；驱动声明的 fatbin/PTX 里只有 `sm75/sm86 cubin + sm_80 PTX`，**没有 sm_70 镜像**。
   snippet 内 53 个 PTX 模块里有 14 个（全部 `dltss_nhwc_*` NN 卷积核）用了 `mma.sync.m16n8k16`
   （sm_80）/`ldmatrix`（sm_75）/`.relu`（sm_80）/`cp.async`（sm_80）；改 `.target sm_70` 后
   39/53 通用核 JIT 成功，**14/53 NN 核全部 JIT 失败**（`CUDA_ERROR_INVALID_PTX`）。
2. **DLSS-G（帧生成）架构上需要 Ada/RTX 40 + Optical Flow Accelerator**；V100 **没有 OFA**。
3. **NGX 能力查询全 false**：即便 `NVSupportNGX=2` 且装了 `nvngx_dlssg.dll`，真实能力查询仍是
   `dlss1Supported=false, dlss2Supported=false, dlss3Supported=false, dlss3GSupported=false`；
   NGX 日志 `NGXCheckHardwareSupportUsingINF:339 error: failed GPU Architecture check`。

> 结论：不是缺某个注册表开关，而是**硬件元数据/内核代码只支持 Turing 及以上**。改注册表、改 INF、
> 换 DLL 都绕不过「没有 sm_70 内核 + 没有 OFA」。

## 4. 社区替代（OptiScaler / 注入类）为什么排除

- OptiScaler 是**代理 DLL，拦截游戏对 DLSS 的调用**，替换成 FSR3/XeSS；fakenvapi 伪造 NVIDIA API。
- **反作弊封号风险**：官方明确「不要在多人游戏使用」，War Thunder（EAC）、明日方舟终末地等属高危。
- 因此本仓库**不采用、不提供任何注入/代理 DLL 方案**，也不打包任何第三方 DLL。

## 5. 研究边界（我们做了什么、没做什么）

- **没做**：安装/卸载任何驱动；运行包内任何二进制；修改注册表/系统文件；改内核 `nvlddmkm.sys`；
  进测试模式。
- **只做**：静态分析驱动包（INF / `.sys` 符号 / NGX cubin），用 NGX/Futuremark 做**只读**能力查询。
- 本页仅为记录「驱动侧为什么走不通」，**与 vBIOS 解锁（`docs/00`–`09`）无关**，也不含任何 NVIDIA 文件。

## 来源

- `REPORT.md`、`A~D_findings.md`、`V100_DLSS_FINAL_REPORT*.md`、`V100_NATIVE_DLSS_FEASIBILITY_REPORT.md`
  （作者本地研究记录，未收录于本仓库）。数字与引文见 `docs/SOURCES.md` 第 9 节。
