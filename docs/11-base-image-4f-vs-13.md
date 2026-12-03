# 11 · 基座镜像：4f 与 13 是两套固件 / Base image — 4f vs 13

> **一句话**：这块卡的物理 EEPROM 是 `88.00.13.00.02`（2017-06-28），而本项目**所有**
> payload / 覆盖 / 补丁用的都是 `88.00.4F.00.09`（2018-03-26）——**那是另一套固件，不是从
> 这块卡里 dump 出来的**。`nvidia-smi` 报 4f，只是因为驱动 init 时优先消费了注册表里的
> `vbios` 覆盖。
> The card's physical EEPROM is `88.00.13.00.02`; every payload in this project is
> `88.00.4F.00.09` — a different firmware, not dumped from this card. `nvidia-smi` reports 4f
> only because the driver consumes the registry `vbios` override first.

## 1. 对照表 / The two images side by side

出处：`PMU_DVFS_实验记录.md:694-710`（§「确认：卡上的 VBIOS 和我们一直在改的不是同一个」）。

| 项 | 物理 EEPROM（真身） | 覆盖镜像 / 所有历史 payload | 差多少 |
|---|---|---|---|
| 版本 / version | **88.00.13.00.02** | **88.00.4F.00.09** | 两套固件 |
| 日期 / date | 2017-06-28（06/28/17） | 2018-03-26（03/26/18） | 9 个月 |
| 镜像 / image | **323,584 B**（`0x4F000`） | **327,680 B**（`0x50000`） | **+4,096 B** |
| 容器 / container | 326,144 B（`0x4FA00` = 头部 `0xA00` + 镜像） | 330,240 B（`0x50A00` = `0xA00` + 镜像） | `nvflash --save` 的实读长度 |
| 校验结构 | `0xE400` / `0x3DE00` 处前缀和**不为 0**，另一套封装 | 前缀累加零和，块尾 `0x0E3FF` / `0x3DDFF` / `0x4FFFF` | 块边界完全不同 |
| 最高频 TLV（u16×4） | 记录头 `0x7459/0x74C7/0x74E3/0x74FD`，**值在 +4**：`0x745D/0x74C9/0x74E4/0x74FF` = 1912 | 记录头 `0x7489`，值 `0x748D/0x74F9/0x7514/0x752F` = 1912 → 定稿 2500 | 间隔不等，不是常数偏移 |
| float 频率钳位 | 1912.0 @ `0x312CE` | 1912.0 @ `0x318E7` → 定稿 2500.0 | `+0x619` |
| 功率字段（u32×2） | 300000 @ `0x3240A` / `0x3240E` | 300000 @ `0x32A8F` / `0x32A93` → 定稿 450000 | `+0x685` |
| sha256（镜像） | `bcecaaff4ab0b46f…`（本卡实读 dump） | `7477117852ba0533…`（4f 基座） | 见 `SOURCES.md` |

**English.** Same silicon, different container: 4 KiB longer, different block boundaries,
different (non-constant) field offsets, and the stock 13 image's prefix sums are non-zero.

## 2. 为什么「13 的卡 dump 不出 4f」/ Why you cannot dump 4f out of a 13 card

- `nvflash --save` 读到的就是物理芯片里的东西：326,144 B 容器 / 323,584 B 镜像 / 版本
  `88.00.13.00.02`。**dump 是忠实的**——它忠实到把「这张卡不是 4f」这件事直接证明出来。
- 所以「先 dump 自己的固件，再打补丁」这句话**对这块卡是错的**：dump 出来的是 13，坐标体系
  完全不同（上面那张表已逐项列出）。
- 4f 只能**从外部获得**（一块 4f 板卡的 dump、或厂商分发的镜像）。这也正是本仓库只发布
  「补丁清单」而不发布镜像的原因之一：基座不是我们能替你 dump 的东西。

**English.** A dump of a 13 card is honestly 13. "Dump your own firmware, then patch it" is
false for this card; the 4f base has to come from elsewhere.

## 3. 4f 基座从哪来 / Getting a 4f base

本仓库**不分发任何固件**，但提供一份可校验的临时镜像，让「重建定稿 payload」这件事今天就能做。取得 `88.00.4F.00.09` 基座有三条路，无论哪条，**打补丁前先核对 sha256**：

| 途径 / route | 说明 / how | 状态 / status |
|---|---|---|
| A. 自己 dump 一块本来就是 4f 的板卡 | `GPU-Z → Save BIOS`，或 `nvflash --save out.rom`（需先卸载驱动） | 随时可行 |
| B. 本项目临时镜像（OneDrive） | 文件夹级分享，**仅查看、无密码、个人账户链接不带过期**，可随时撤销。内含 `NVIDIA.TeslaV100SXM2.16384.180326.rom` + `INFO.txt` + `SHA256SUMS.txt` | <https://1drv.ms/f/c/34382ed3f748f7a5/IgCRSygt_icKTIRASb5l5MMnATovM1ODfkfRyYcH64bGdOQ?e=FFqZj8> |
| C. TechPowerUp vBIOS 数据库 | 核实之日其 Tesla V100 仅 3 条且全为 PCIe（`88.00.48.00.02` 32G、`88.00.1A.00.03` 16G ×2），**无 SXM2、无 4F.00.09**。未走该渠道：TPU 的收录要求用 GPU-Z 从本机提取上传，而研究用这张卡物理是 13，无法如实以「本机 dump」提交 | 未提交 / not submitted |

> 镜像说明：链接指向的是**个人 OneDrive 账号下的分享**，URL 里带有该账号的不透明 ID；
> 文件本身是 NVIDIA 专有固件，仅为复现补丁清单而托管，**收到权利方通知即撤**。
> 撤销后本页会改成「镜像已撤，请走途径 A 自行 dump」。

核对命令 / verify:

```powershell
certutil -hashfile STOCK_4F.rom SHA256
```
```bash
sha256sum STOCK_4F.rom
```

期望值 / expected digests（容器与 payload 切片是两个不同文件）：

| 对象 | 大小 | sha256 |
|---|---|---|
| 完整容器（`0xA00` NVGI 头 + 镜像） | 330,240 B | `88ab94ac77beb8301a49e94a183cba7d481e49d43d992712171a06b25f16361b` |
| payload 切片 `rom[0x0A00:0x50A00]` | 327,680 B | `7477117852ba053331915b5bc8c6bb278ebfb69cda6631b95916c13340e93cf3` |
| 打完补丁的定稿成品 | 327,680 B | `9d671da504ce8376fc67d0b78b36622e06c43ccd1f97c74b24e36253c35a726c` |

> 往第三方 BIOS 数据库投稿时请如实写明：这份 4f 镜像**不是**研究所用那张卡的物理固件
> （那张卡物理是 `88.00.13.00.02`），否则来源声明就是假的。

**English.** No firmware ships inside this repo. Today the practical routes are: dump a board that
actually is 4f, or use the interim mirror above (view-only link, no expiry, revocable at any time).
TechPowerUp was not used: their intake requires GPU-Z to extract and upload the BIOS of the card in
that machine, and the study card's physical firmware is 13 — so a 4f submission could not be
described truthfully as "dumped from my card". Whichever route you use, verify the container/payload
sha256 before patching, and if you ever submit a BIOS to a third-party archive, state honestly that
the 4f image is not the study card's physical firmware (that one reports 88.00.13.00.02).

## 4. 13 的卡上还有两个可行选项 / Two honest options on a 13 card

1. **只走覆盖路线（本仓库路线）**：拿到一份 `88.00.4F.00.09` 基座 → 用
   [`../tools/build_4f_payload.py`](../tools/build_4f_payload.py) 打
   [`../firmware/4f-ladp20.patch.json`](../firmware/4f-ladp20.patch.json) → 写注册表覆盖
   （[`01-injection.md`](01-injection.md)）。**物理芯片仍是 13，一个字节都不动**；重启即回原厂。
2. **老老实实为 13 重新推导**：块边界、前缀和规则、字段坐标都要从头定位——源日志原话是
   **「88.00.4f 那套不同，块边界需要重新推导」**。这条路要在一台能承受 POST 失败的机器上做，
   见 [`08-flashing-lessons.md`](08-flashing-lessons.md)。

**English.** Either keep the 13 chip untouched and use a 4f override (this repo's route), or
re-derive offsets and block boundaries for 13 from scratch. There is no third option where
4f bytes happen to fit 13.

## 5. 严禁跨版本物理刷写 / Never cross-flash one into the other

- 4f 镜像 **327,680 B** 比 13 的镜像 **323,584 B** 大 4 KiB——连容器都塞不进同一个尺寸；
  硬刷的结果是被 nvflash 的完整性/签名校验拒掉，或者（用编程器绕过时）让卡起不来。
- 我们在别处已经付过学费：物理刷写**擦空过一颗 vBIOS 芯片**（擦除成功、写入失败、回读全
  `0xFF`），跨 SKU 固件（Titan V 的 NPDS2）也直接 `CM_PROB_FAILED_POST_START`。
  见 [`08-flashing-lessons.md`](08-flashing-lessons.md)。
- 一句话：**不同版本 = 不同封装 = 不同坐标**。跨版本刷写不是「大胆」，是「换了张图纸还按老
  坐标下刀」。

**English.** Different version ⇒ different container ⇒ different coordinates. Cross-flashing
is not bold, it is machining with the wrong drawing.

## 6. 「上报版本 = 覆盖镜像版本 ≠ 物理版本」/ Reported ≠ physical

这一整条机制值得单独记住，因为它是本项目很多「读数」的来源：

```
物理 EEPROM（芯片里）          88.00.13.00.02        ← nvflash --save 实读
        │
        ├─ 驱动 init：若注册表有 vbios 覆盖，优先消费覆盖 blob
        ▼
驱动/PMU 看到的 vBIOS          88.00.4F.00.09        ← nvidia-smi / GPU-Z 报的就是这个
        │
        ▼
电源上限 / 声明频率 / VFE 阶梯  全部来自覆盖镜像，不是芯片里的 13
```

- 因此 `nvidia-smi` 显示的 `88.00.4f.00.09`、2497 声明、450 W，**全部**由覆盖镜像决定。
- 删掉覆盖（`...\Class\{…}\NNNN\vbios` 与 `nvlddmkm\Parameters\vbios`）+ 设备重启，上报就
  回到 `88.00.13.00.02`——**芯片从来没变过**。
- 源日志原话：`nvflash --save` 实读闪存 → `88.00.13.00.02，slot14=1912，时钟对 1312`。

**English.** The reported vBIOS, the declared clocks and the 450 W all come from the override
blob. Remove it and the card reports 13 again — the chip was never touched.

## 7. 相关 / See also

- [`10-firmware-patch.md`](10-firmware-patch.md) — 4f 基座 → 定稿镜像的 18 条补丁与校验和规则。
- [`01-injection.md`](01-injection.md) — 覆盖怎么装、怎么回退。
- [`08-flashing-lessons.md`](08-flashing-lessons.md) — 擦空事故与四条铁律。
- [`SOURCES.md`](SOURCES.md) — 上表每个数字的来源行与原话。