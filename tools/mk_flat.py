# ---------------------------------------------------------------------------
# 用途: 同时改 eq17.hi（0x3192B）与 eq17.c1（0x31933）
# 动哪个字段/寄存器: 镜像 0x3192B(hi)/0x31933(c1) + 校验
# 输入: <base.bin> <hi> <c1> <out.bin>
# 回退: 保留/使用原镜像
# 对应 docs: docs/05-voltage-rail.md
# 来源: 本项目实测清洗自 V1 研究脚本（已去除本地绝对路径/设备号/敏感信息）
# ---------------------------------------------------------------------------
# -*- coding: utf-8 -*-
"""Patch eq17.hi (0x3192B) and eq17.c1 (0x31933) together.

Same checksum convention as _mk_c1b.py: chk = base[CHK] - sum(delta) mod 256,
summed over every edited 4-byte region.

eq17 @0x31924: header 01 08 12 (in=var8 voltage, out=var18), lo @0x31927,
hi @0x3192B, c0 @0x3192F, c1 @0x31933, c2 @0x31937.

    py -I _mk_flat.py <base.bin> <hi> <c1> <out.bin>
"""
import hashlib
import os
import struct
import sys

D = os.path.dirname(os.path.abspath(__file__))
HI, C1, CHK = 0x3192B, 0x31933, 0x3DDFF

base_path, hi_s, c1_s, out_s = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
out = os.path.join(D, out_s)

base = open(base_path, 'rb').read()
img = bytearray(base)
f = lambda o: struct.unpack_from('<f', base, o)[0]
print("base %s sha16=%s" % (os.path.basename(base_path), hashlib.sha256(base).hexdigest()[:16]))
print("  hi %.9g -> %s" % (f(HI), hi_s))
print("  c1 %.9g -> %s" % (f(C1), c1_s))

delta = 0
for off, val in ((HI, float(hi_s)), (C1, float(c1_s))):
    old = bytes(img[off:off + 4])
    struct.pack_into('<f', img, off, val)
    delta += sum(img[off + k] - old[k] for k in range(4))
    print("  @0x%05X %s -> %s" % (off, old.hex(), bytes(img[off:off + 4]).hex()))
img[CHK] = (base[CHK] - (delta & 0xFF)) & 0xFF

open(out, 'wb').write(bytes(img))
diffs = [i for i in range(len(base)) if base[i] != img[i]]
print("chk 0x%02X -> 0x%02X   diffs %s" % (base[CHK], img[CHK], [hex(i) for i in diffs]))
print("segment sums: %s" % [hex(sum(img[a:b]) & 0xFF) for a, b in
                            ((0, 0xE400), (0xE400, 0x3DE00), (0x3DE00, 0x50000))])
print("sha16 %s  out %s" % (hashlib.sha256(bytes(img)).hexdigest()[:16], out_s))
