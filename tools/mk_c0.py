# ---------------------------------------------------------------------------
# 用途: 改 eq17.c0 平移整条 V/F 阶梯约 dF MHz
# 动哪个字段/寄存器: 镜像 0x3192F(c0) + 校验
# 输入: <base.bin> <new_c0> <out.bin>
# 回退: 保留/使用原镜像
# 对应 docs: docs/05-voltage-rail.md
# 来源: 本项目实测清洗自 V1 研究脚本（已去除本地绝对路径/设备号/敏感信息）
# ---------------------------------------------------------------------------
# -*- coding: utf-8 -*-
"""Patch eq17 c0 (0x3192F) to shift the whole V/F ladder up by ~dF MHz.

Calibration (11-14, slope1 vs lad6500, same base, only c0/c2 differ):
row-by-row r115..r126 gives df/dc0 = 1.03 +- 0.05 (quantisation 7.5 MHz).
So dF = +50 MHz needs c0 += ~50 (new c0 = -1093.7894287109375).

The f-column is quantised to 7.5 MHz, so the realised shift is 45..52.5.
No other lever is touched; V column is PMU-owned and read-only.

Usage: py -3 -I _mk_c0.py <base.bin> <new_c0> <out.bin>
"""
import hashlib
import os
import struct
import sys

D = os.path.dirname(os.path.abspath(__file__))
C0, CHK = 0x3192F, 0x3DDFF
OLD_C0 = -1143.7894287109375

base_path, new_c0, out_name = sys.argv[1], float(sys.argv[2]), sys.argv[3]
base = open(base_path, 'rb').read()
img = bytearray(base)
old = struct.unpack_from('<f', base, C0)[0]
assert abs(old - OLD_C0) < 1e-6, "unexpected c0 %.9g at 0x3192F" % old
ob = bytes(img[C0:C0 + 4])
struct.pack_into('<f', img, C0, new_c0)
delta = sum(img[C0 + k] - ob[k] for k in range(4))
img[CHK] = (base[CHK] - (delta & 0xFF)) & 0xFF
out = os.path.join(D, out_name)
open(out, 'wb').write(bytes(img))

diffs = [i for i in range(len(base)) if base[i] != img[i]]
print("base %s sha16=%s" % (os.path.basename(base_path),
                            hashlib.sha256(base).hexdigest()[:16]))
print("c0 %.9g -> %.9g  (dF ~ %+.1f MHz at df/dc0=1.03)"
      % (old, struct.unpack_from('<f', img, C0)[0],
         (struct.unpack_from('<f', img, C0)[0] - old) * 1.03))
print("diffs %d: %s" % (len(diffs), [hex(i) for i in diffs]))
print("chk 0x%02X -> 0x%02X" % (base[CHK], img[CHK]))
print("segment sums: %s" % [hex(sum(img[a:b]) & 0xFF) for a, b in
                            ((0, 0xE400), (0xE400, 0x3DE00), (0x3DE00, 0x50000))])
print("sha16 %s  out %s" % (hashlib.sha256(bytes(img)).hexdigest()[:16], out_name))
