# ---------------------------------------------------------------------------
# 用途: 静态扫描覆盖镜像里的 PLL 寄存器地址（静态分析）
# 动哪个字段/寄存器: 镜像内地址（只读解析）
# 输入: [image.bin] [--ctx N]
# 回退: 只读，无副作用
# 对应 docs: docs/03-clock-wall.md
# 来源: 本项目实测清洗自 V1 研究脚本（已去除本地绝对路径/设备号/敏感信息）
# ---------------------------------------------------------------------------
# -*- coding: utf-8 -*-
"""Static scan of a PMU/VBIOS override image for PLL register addresses.

The PMU firmware has to program the PLL blocks by address, so the register
numbers (0x136604 = video divider, 0x132A04 = SM, ...) should appear as
little-endian dwords somewhere in the blob.  Finding them is the first step to
locating the video clock table / equation.

    py -3 -I _imgscan.py [_img_v1243.bin] [--ctx N]
"""
import os
import struct
import sys

D = os.path.dirname(os.path.abspath(__file__))
img_name = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith('-') else '_img_v1243.bin'
ctx = 48
if '--ctx' in sys.argv:
    ctx = int(sys.argv[sys.argv.index('--ctx') + 1])

img = open(os.path.join(D, img_name), 'rb').read()
print("image %s  len=%d (0x%X)" % (img_name, len(img), len(img)))

PATTERNS = [
    ("video  div  0x136604", 0x00136604),
    ("video  grn  0x136650", 0x00136650),
    ("video  blk  0x136600", 0x00136600),
    ("sm     div  0x132A04", 0x00132A04),
    ("sm     grn  0x132A50", 0x00132A50),
    ("sm     blk  0x132A00", 0x00132A00),
    ("xbar0  div  0x136404", 0x00136404),
    ("xbar0  grn  0x136450", 0x00136450),
    ("xbarE  div  0x136E04", 0x00136E04),
    ("xbarE  grn  0x136E50", 0x00136E50),
    ("hbm    strap 0x98BC98", 0x0098BC98),
    ("hbm    base  0x98BC00", 0x0098BC00),
    ("pll word B901001B", 0xB901001B),
    ("pll word B9010016", 0xB9010016),
    ("pll tag  0x0001B9xx", None),      # handled separately
]

for name, val in PATTERNS:
    if val is None:
        continue
    b = struct.pack('<I', val)
    hits = []
    i = img.find(b)
    while i >= 0 and len(hits) < 24:
        hits.append(i)
        i = img.find(b, i + 1)
    print("\n%-24s %d hit(s): %s" % (name, len(hits), ' '.join('0x%X' % h for h in hits)))
    for h in hits[:6]:
        lo = max(0, h - ctx)
        hi = min(len(img), h + ctx)
        chunk = img[lo:hi]
        hexs = ' '.join('%02X' % c for c in chunk)
        print("   @0x%06X  ...%s..." % (h, hexs))
