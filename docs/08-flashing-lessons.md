# 08 · 刷写教训：两次事故、四条铁律 / Flashing lessons

> 这一篇讲**我们真实踩过的坑**：一次物理刷写把芯片擦空，一次跨 SKU 固件把驱动搞挂。目的不是
> 吓你，是让你**不必重复**。**本项目最终路线是 0 字节写 flash**——正是因为物理刷写太危险。
> Two real accidents: a physical flash that erased the chip, and a cross-SKU firmware that
> bricked the driver. Our final route writes 0 bytes to flash — because flashing is dangerous.

## 事故一：物理刷写擦空一颗芯片 / Accident 1 — chip erased

- **时间**：2026-10-26 00:16。
- **经过**：拆卡 + 用外部编程器（CH341A 类）写 vBIOS 芯片：**擦除成功、写入失败**，回读
  **全 `0xFF`**，六个镜像 magic 全没了——芯片被擦成空白。
- **救回**：靠**动手前用编程器读的完整 1 MiB 备份**重写，才恢复。
- **原话**：「擦除成功、写入失败，回读全 0xFF，六个镜像 magic 全没了」；「靠动手前用编程器读的
  1 MiB 完整备份重写，才救回来」。

## 事故二：跨 SKU 固件导致 POST 失败 / Accident 2 — cross-SKU firmware

- **时间**：2026-11-01 前后。
- **经过**：把 Titan V 的 NPDS2 段换进本卡镜像，结果设备 `CM_PROB_FAILED_POST_START`、驱动起不来
  （Code 43 一类），靠**自动回滚**才恢复。
- **原话**：「仅换入 Titan V 的 NPDS2…`CM_PROB_FAILED_POST_START`，驱动起不来 → 自动回滚」。
- **结论**：**不同 SKU 的固件不能整块套用**，哪怕硅片同源（GV100）。

## 四条铁律 / Four rules

1. **先做完整 1 MiB 备份，再动任何东西。** 事故一就是靠读出来的完整备份救回的。没有备份，别动手。
   *Back up the full 1 MiB first.*
2. **能用 0 字节写 flash 的覆盖，就别物理刷。** 本项目所有有效改动都能用「注册表 vBIOS 覆盖 +
   运行期 BAR0」完成，重启即回原厂。物理刷写只在万不得已、且已备份时才考虑。
   *Prefer 0-byte-flash overrides; reboot reverts them.*
3. **别跨 SKU 整块套固件。** 同硅片不等于同固件布局；坐标偏移/段布局不同会直接 POST 失败。
   *Never swap whole firmware across SKUs.*
4. **一次只改一个变量，留回退与自动回滚。** 记住「改前能一键回到原状」；出问题先回滚再排查。
   *Change one variable at a time; always have an automatic rollback.*

## 与最终路线的关系 / Relation to the final route

最终配置 **0 字节写 flash**：功耗/声明/阶梯走层①注册表覆盖（设备重启生效，重启即回原厂）；
HBM/xbar 走层②运行期 BAR0（掉电即回）。两条都是**可回退**的。这正是我们从两次事故里学到的。

## 相关 / See also

- `docs/09-verification.md` — 每次改动后怎么验、怎么回滚。
- `docs/07-negative-results.md` — 为什么改板/OTP/外部编程器路线被否决。
