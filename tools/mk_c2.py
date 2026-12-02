# ---------------------------------------------------------------------------
# 用途: 改 eq17.c0+c2 削平台，使膝行落到 r127=1,243,750 µV
# 动哪个字段/寄存器: 镜像 0x3192F(c0)/0x31937(c2) + 校验
# 输入: <base.bin> <c0> <c2> <out.bin>
# 回退: 保留/使用原镜像
# 对应 docs: docs/05-voltage-rail.md
# 来源: 本项目实测清洗自 V1 研究脚本（已去除本地绝对路径/设备号/敏感信息）
# ---------------------------------------------------------------------------
# -*- coding: utf-8 -*-
"""Patch eq17 c0 (0x3192F) and c2 (0x31937) to steepen the top of the V/F curve
without moving f(V_top).  Reducing |c2| raises the slope at high V
(df/dV = c1 + 2*c2*V); lowering c0 keeps the top frequency unchanged, so the
driver's POST model check (which sees the same f_max) should still pass.

Why: the ladder f-column is quantised to 7.5 MHz (one PLL N step) and the
selection rule is "first row with f >= grant".  With the stock top slope
(~0.4 N/row) the top value repeats over 2-4 rows, so the knee sits 1-3 rows
below r127 and the rail drops 6,250-18,750 uV as the temperature drifts.
A slope >= 1 N/row makes every row distinct, so the top grant always lands on
r127 = 1,243,750 uV (max rail).

    py -3 -I _mk_c2.py <base.bin> <c0> <c2> <out.bin>
"""
import hashlib
import os
import struct
import sys

D = os.path.dirname(os.path.abspath(__file__))
C0, C2 = 0x3192F, 0x31937
CHK = 0x3DDFF

base_path = sys.argv[1]
c0 = float(sys.argv[2])
c2 = float(sys.argv[3])
out = os.path.join(D, sys.argv[4])

base = open(base_path, 'rb').read()
img = bytearray(base)
old_c0 = struct.unpack_from('<f', base, C0)[0]
old_c2 = struct.unpack_from('<f', base, C2)[0]
delta = 0
for off, val in ((C0, c0), (C2, c2)):
    old = bytes(img[off:off + 4])
    struct.pack_into('<f', img, off, val)
    delta += sum(img[off + k] - old[k] for k in range(4))
img[CHK] = (base[CHK] - (delta & 0xFF)) & 0xFF

open(out, 'wb').write(bytes(img))
diffs = [i for i in range(len(base)) if base[i] != img[i]]
print("base %s sha16=%s" % (os.path.basename(base_path), hashlib.sha256(base).hexdigest()[:16]))
print("c0 %.9g -> %.9g" % (old_c0, struct.unpack_from('<f', img, C0)[0]))
print("c2 %.9g -> %.9g" % (old_c2, struct.unpack_from('<f', img, C2)[0]))
print("diffs %d: %s" % (len(diffs), [hex(i) for i in diffs]))
print("chk 0x%02X -> 0x%02X" % (base[CHK], img[CHK]))
print("segment sums: %s" % [hex(sum(img[a:b]) & 0xFF) for a, b in
                            ((0, 0xE400), (0xE400, 0x3DE00), (0x3DE00, 0x50000))])
print("sha16 %s  out %s" % (hashlib.sha256(bytes(img)).hexdigest()[:16], os.path.basename(out)))
