# 02 · 功耗墙：300 → 450 W

> 原厂 300 W 的上限写在 vBIOS 的**功耗行（row4 / TGP）**里，是两个 `u32`（单位 mW）。
> 把它改成 450000 mW，靠**层①注册表 vBIOS 覆盖 + 设备重启**生效，**不写 flash**。
> Stock 300 W lives in the vBIOS power row as two u32 (mW). Set them to 450000 mW via the
> layer-① vBIOS override + device restart. No flash.

## 改哪两个字段 / Which two fields

| 字段 | 偏移（原始 payload 坐标） | 语义 | 原值 | 目标 |
|---|---|---|---|---|
| rated | `0x32A8F` | 功耗 row4 rated（u32, mW） | 300000 | **450000** |
| max   | `0x32A93` | 功耗 row4 max（u32, mW） | 300000 | **450000** |

**为什么有两种坐标？** 原始 payload（`rom[0x0A00:0x50A00]`，剔除 `0x0A00` NVGIO 前缀后）
里这两个字段在 `0x32A8F/0x32A93`；如果直接在**完整 1 MiB dump**（带 `0x0A00` 前缀）上编辑，
坐标就是 **`0x3348F/0x33493`（+0x0A00 镜像）**。两者是同一个字段。上游/早期文档里的
`0x3348F → 350000` 是**早期 350 W 目标的旧值**，不是最终值。

> 校验：`0x32A8F` 与 `0x3348F` 相差正好 `0xA00`；同一镜像里 `0x30B97↔0x31597`（XBAR）、
> `0x30BE9↔0x315E9`（SYS）也是 `+0x0A00`，可交叉自证。

**必须两个一起写**：只改 rated 或只改 max，驱动会取更保守的那个，等于没提。

## payload 镜像 / The payload blob

定稿用的镜像是 `_img_ladp20.bin`，327,680 字节，sha256
`9d671da504ce8376fc67d0b78b36622e06c43ccd1f97c74b24e36253c35a726c`，即「TimeSpy 14,251
通过版」。它是在**原厂 4f 基座**（sha256 `7477117852ba0533…`）上改了功耗行（450 W）+ VFE
电压阶梯（见 `05-voltage-rail.md`）+ `max.sm` 声明（见 `03-clock-wall.md`）得到的——全部改动
只有 **18 条内容补丁 + 3 个块尾**（触及 76 字节，实际与基座不同的字节 69 个），逐条列在
[`../firmware/4f-ladp20.patch.json`](../firmware/4f-ladp20.patch.json)。

重建方式：`python tools/build_4f_payload.py --rom STOCK_4F.rom --out payload.bin --expect
9d671da5…`（规则见 [`10-firmware-patch.md`](10-firmware-patch.md)）。**基座必须是 88.00.4F.00.09**：
本卡物理 EEPROM 是 `88.00.13.00.02`，dump 不出来 4f（见
[`11-base-image-4f-vs-13.md`](11-base-image-4f-vs-13.md)）。只改功耗行的轻量路线仍可用
`tools/build_payload.py`。**绝不要**用来历不明的镜像。

## 怎么装 / How to apply

1. `tools/build_payload.py` 生成 `payload.bin`（或你自己的定稿镜像）。
2. `tools/stage_vbios.ps1` 写入 Class 键 `vbios`（REG_BINARY）+ `nvlddmkm\Parameters\vbios=1`。
3. **设备重启**（`pnputil /restart-device <instance>`）。
4. 读回确认。

详见 `docs/01-injection.md`。

## 验收 / Verify

```powershell
nvidia-smi --query-gpu=power.max_limit,power.limit,power.draw --format=csv
# power.max_limit 应为 450.00 W
```
- 定稿读数：`power.max_limit = 450.00 W`（`_restore14251_apply.log`）。
- 实跑峰值：满载采样到约 **379–380 W**（`_tsmon.log` 有 `379.77 W` 行），不再撞 300 W 墙。
- 综合稳定性用 3DMark Time Spy 验证：实测原始 **14,251** 通过；扣除 PCIe 带宽损耗后的折算值 **16,386**（系数 1.1498）。

## 注意 / Caveats

- 抬到 450 W 之后，**板卡供电、外接供电线、散热、整机电源**都得跟得上；300 W 是原厂给整条
  供电链留的余量，450 W 会吃掉这部分余量。供电不足会掉卡/重启，不是软件 bug。
- 功耗墙只是**上限**；实际能跑多高还取决于 V-F 曲线与温度（见 `03`、`05`）。
- 这一层改的是**声明/上限**；真正的持续频率看 `clocks.sm`，别拿 `power.max_limit` 当性能指标。

## 回退 / Rollback

删 `...\Class\{4d36e968-…}\NNNN\vbios` 与 `...\nvlddmkm\Parameters\vbios`，设备重启；或系统重启
以无覆盖方式启动——回到 300 W。

## 对应工具 / Tools

- `tools/build_payload.py` — 生成 payload（改功耗行等）
- `tools/stage_vbios.ps1` — 写注册表覆盖
- 见 `docs/09-verification.md` 的功耗读回步骤
