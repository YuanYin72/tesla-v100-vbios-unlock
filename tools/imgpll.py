# ---------------------------------------------------------------------------
# 用途: 解码覆盖镜像里的 PLL 相关指令流（静态分析）
# 动哪个字段/寄存器: 镜像内 PLL/strap 地址（只读解析）
# 输入: [image.bin]
# 回退: 只读，无副作用
# 对应 docs: docs/03-clock-wall.md
# 来源: 本项目实测清洗自 V1 研究脚本（已去除本地绝对路径/设备号/敏感信息）
# ---------------------------------------------------------------------------
# -*- coding: utf-8 -*-
"""Decode the PLL-related instruction stream inside the override image.

Looking at the blob, instructions appear to be encoded as

    <op:1> <addr:4 LE> <val:4 LE>        (op 0x7A = write, 0x58 = ?, ...)

so every PLL register access shows up as a little-endian address dword with a
one-byte opcode in front of it.  This tool finds all such accesses in the PLL /
strap address windows and prints them in file order, so the whole video-block
init sequence (and anything else that touches 0x136604) is visible at once.

    py -3 -I _imgpll.py [_img_v1243.bin]
"""
import os
import struct
import sys

D = os.path.dirname(os.path.abspath(__file__))
name = sys.argv[1] if len(sys.argv) > 1 else '_img_v1243.bin'
img = open(os.path.join(D, name), 'rb').read()

WINDOWS = [
    ("sm",    0x132A00, 0x132B00),
    ("xbar0", 0x136400, 0x136500),
    ("xbarE", 0x136E00, 0x136F00),
    ("video", 0x136600, 0x136700),
    ("hbm",   0x98BC00, 0x98BD00),
]

OPS = {0x7A: "write", 0x58: "write?", 0x6E: "mask?", 0x25: "?", 0x74: "?",
       0x64: "?", 0x5C: "?", 0x6D: "?"}

rows = []
for off in range(1, len(img) - 8):
    addr = struct.unpack_from('<I', img, off)[0]
    for tag, lo, hi in WINDOWS:
        if lo <= addr < hi:
            op = img[off - 1]
            val = struct.unpack_from('<I', img, off + 4)[0]
            rows.append((off - 1, tag, op, addr, val))
            break

print("image %s  len=%d" % (name, len(img)))
print("%-9s %-6s %-4s %-10s %-10s %s" % ("offset", "block", "op", "addr", "value", "note"))
for off, tag, op, addr, val in rows:
    note = ""
    if op == 0x7A and addr in (0x132A04, 0x136404, 0x136E04, 0x136604):
        note = "M=%d P=%d tag=0x%02X" % (val & 0xFF, (val >> 16) & 0xFF, val >> 24)
    print("0x%06X  %-6s 0x%02X  0x%08X 0x%08X  %s" % (off, tag, op, addr, val, note))

print("\n%d accesses" % len(rows))
