# 10 · 固件补丁清单：用 18 条字节重建定稿镜像 / Firmware patch manifest

> 仓库**不放固件**，只放「怎么从一个 4f 基座算出定稿镜像」的完整描述：字节偏移 + old/new +
> 校验和规则。拿到一份 `88.00.4F.00.09` 基座，跑一条命令就能得到 sha256 完全相同的镜像。
> No firmware here — only the recipe (offsets, old/new bytes, checksum rule). Given a
> `88.00.4F.00.09` base, one command reproduces a byte-identical image.

## 1. 为什么不放固件本体 / Why a manifest instead of an image

- 固件是 NVIDIA 的版权物，也是**能直接刷坏卡**的东西，仓库里不该有。
- 补丁清单是**可审的**：18 条、每条 2–8 字节，读一眼就知道改了什么，不需要信任一个 blob。
- 清单可**独立验证**：builder 逐条检查 old 字节，任何一条对不上就停——基座不对，改不出来。
- 基座镜像怎么来（自己的 4f 板卡 dump / TechPowerUp / 临时镜像）以及各自的 sha256，见
  [`11-base-image-4f-vs-13.md` §3](11-base-image-4f-vs-13.md)。

**English.** Firmware is NVIDIA's copyrighted, brick-capable binary, so it stays out of this repo.
The manifest is auditable — 18 entries of 2–8 bytes each, readable without trusting a blob — and the
builder asserts every `old_hex` before writing, so a wrong base fails loudly instead of silently
producing a plausible image. See `docs/11` §3 for where to obtain a base image and its digests.

## 2. 一分钟用法 / Usage

```bash
# 基座：完整 330,240 B 的 NVGI 容器（脚本自己切 rom[0x0A00:0x50A00]）
python tools/build_4f_payload.py --rom  STOCK_4F.rom  --out /tmp/out.bin \
    --expect 9d671da504ce8376fc67d0b78b36622e06c43ccd1f97c74b24e36253c35a726c

# 或：已经切好的 327,680 B payload
python tools/build_4f_payload.py --payload STOCK_4F.bin --out /tmp/out.bin --expect 同上
```

- 可选 `--manifest <json>`（默认 `firmware/4f-ladp20.patch.json`）、`--quiet`。
- 输出必须写在仓库外（仓库禁 `*.rom/*.bin`）；输入以只读方式打开，不会被就地改写。
- 基座不对（版本串不是 4f、长度不是 327,680、或某条 old 字节不符）→ **退出码 1**，不产出半成品。

**English.** One command, one output file. Bad base ⇒ exit 1, nothing half-written.

## 3. 校验和规则 / The checksum rule

4f 镜像用**前缀累加零和**，三个块尾各 1 字节，且**尾字节本身不在被求和的前缀里**：

```
payload[tail] = (-sum(payload[0:tail])) & 0xFF
tails = 0x0E3FF / 0x3DDFF / 0x4FFFF     # payload 坐标（ROM 坐标 +0x0A00）
```

- **必须按偏移升序依次重算**：后面块的前缀包含前面刚改好的块尾字节。先算 `0x4FFFF` 再算
  `0x0E3FF`，结果一定错。
- 原厂 4f 基座前两块本来就归零（`0x6F`+前缀和 `0x91`、`0x7E`+`0x82`），第三块是 `0xFF`、
  前缀和 `0x8D`——**残差 `0x8C`，从来没归零**。定稿写成 `0x73` 把它归零，这是唯一一处
  「顺手修正」的块尾，也是重建能对上 sha256 的原因之一。

**English.** Prefix zero-sum on three tail bytes, evaluated in ascending offset order. The
stock third block was never zeroed (residual `0x8C`); the final image zeroes it.

## 4. 重建必须对上的那个 sha256 / The one sha256 to match

```
base   : 327680 B  ver 88.00.4F.00.09  sha256 7477117852ba053331915b5bc8c6bb278ebfb69cda6631b95916c13340e93cf3
patched: 18/18 条，共 76 B 内容改动
tails  : 0x0E3FF 0x6F->0x37 / 0x3DDFF 0x7E->0x1B / 0x4FFFF 0xFF->0x73
output : 327680 B  sha256 9d671da504ce8376fc67d0b78b36622e06c43ccd1f97c74b24e36253c35a726c  MATCH
```

全 32 字节的 sha256 = `9d671da504ce8376fc67d0b78b36622e06c43ccd1f97c74b24e36253c35a726c`，与
`_restore14251_stage.log:2` 里暂存进注册表的那一份**逐字节相同**（`staged 0003 … sha_ok=True`）。
对不上就是基座不对或补丁清单被改过——**不要**往下走。

**English.** A full 32-byte match against the staged blob is the acceptance gate; anything
else means a wrong base or a tampered manifest.

## 5. 18 条内容补丁 / The 18 content patches

| offset（payload） | 语义 | 原 → 新 | 置信 |
|---|---|---|---|
| `0x0748D` `0x074F9` `0x07514` `0x0752F` | 声明最高频 TLV（4 处全等） | 1912 → **2500** | 高 |
| `0x30B23` | ENTRY0_Q（= 时钟/4） | 382 → **625** | 高 |
| `0x30B6E` / `0x30BC0` | GPC_HDR / GPC_R1（时钟, /4） | 1312,328 → **2500,625** | 高 |
| `0x30B97` / `0x30BE9` | XBAR / SYS（`0x8000\|`时钟, /4） | `0x85FA`,382 → **`0x89C4`,625** | 高 |
| `0x316E2` | VFE 轨道范围声明 max | 1,175,000 → **1,282,000** µV | 高 |
| `0x3178F` | slot0 eq0 的 lo / hi | 1,025,000 / 1,068,750 → **1,125,000 / 1,275,500** | 高 |
| `0x31797` | slot0 eq0 常数项 c0 | 1,139,843.75 → **1,290,000** | 高 |
| `0x3179C` | slot0 eq0 温度退压斜率（f32 在 `0x3179B`） | −1,093.75 → **−100.0** | 中 |
| `0x317BF` (×2) / `0x317C7` | eq2 轨压上限（三处全等） | 1,125,000 → **1,275,500** | 高 |
| `0x318E8` | slot14 频率钳位（f32 在 `0x318E7`） | 1912.0 → **2500.0** | 高 |
| `0x3192F` | eq17 的 c0 / c1 | 0.0 / 0.0100747 → **−1123.7894 / 0.011375** | 高 |
| `0x32A8F` | 功耗 rated + max | 300000 → **450000** mW ×2 | 高 |

ROM 坐标 = payload + `0x0A00`（`0x30B97 ↔ 0x31597`）。逐条字段、old/new hex、位宽都在
[`../firmware/4f-ladp20.patch.json`](../firmware/4f-ladp20.patch.json) 里。

**English.** Twelve rows, eighteen byte patches; every value, width and hex pair lives in the
JSON manifest, this table is the human summary.

## 6. `unknown` 与低置信项怎么处理 / Handling unknowns

清单里每条补丁都带 `label` + `confidence`，**没有一条是 `unknown`**——但有一条是 `medium`：

- `0x3179C`：它落在 slot0 四元组 `{lo, hi, c0, 斜率}` 的第 4 个 f32（`0x3179B`，**非 4 字节
  对齐**），字节层面铁证是 `−1,093.75 → −100.0`（µV/℃）。**不要按 u32 读**：那样会得到
  `12,880,056 → 12,765,184`，没有任何量纲意义，只是同一个浮点的位模式。
- 遇到真正读不出语义的字段，正确做法是 `label: "unknown"` + `confidence: "low"` + 保留
  old/new hex，**不要**编一个物理含义。字节仍可复现，语义留白比编造安全。

**English.** No `unknown` left; one `medium`: `0x3179C` is the 4th float of slot0 (misaligned
at `0x3179B`), provably `−1,093.75 → −100.0` µV/°C — reading it as u32 is meaningless. If a
field truly has no known meaning, keep the hex and say `unknown`; never invent semantics.

## 7. 覆盖注入 ≠ 物理刷写 / Override injection vs. physical flashing

- **本仓库做的事（层①）**：把重建出来的 payload 写进注册表 `vbios`，设备重启生效，
  **0 字节写 flash**，重启即回原厂（见 [`01-injection.md`](01-injection.md)）。
- **本仓库不做的事**：物理刷写。我们真的**擦空过一颗 vBIOS 芯片**（擦除成功、写入失败、回读
  全 `0xFF`，靠动手前的完整备份救回），也见过跨 SKU 固件直接 `CM_PROB_FAILED_POST_START`——
  见 [`08-flashing-lessons.md`](08-flashing-lessons.md)。
- 还有一层：`88.00.4F.00.09` **不是这块卡物理 EEPROM 里的固件**，本卡是
  `88.00.13.00.02`。拿 4f 的字节去刷 13 的芯片，坐标全错。见
  [`11-base-image-4f-vs-13.md`](11-base-image-4f-vs-13.md)。

**English.** We inject; we do not flash. We once erased a vBIOS chip, and the 4f image is not
this card's physical firmware to begin with.

## 8. 相关 / See also

- [`../firmware/4f-ladp20.patch.json`](../firmware/4f-ladp20.patch.json) — 机器可读的权威清单。
- [`../tools/build_4f_payload.py`](../tools/build_4f_payload.py) — 重建 + 校验。
- [`11-base-image-4f-vs-13.md`](11-base-image-4f-vs-13.md) — 4f 与 13 是两套固件。
- [`02-power-wall.md`](02-power-wall.md)、[`05-voltage-rail.md`](05-voltage-rail.md)、
  [`SOURCES.md`](SOURCES.md) — 每个数字的来源与原话。