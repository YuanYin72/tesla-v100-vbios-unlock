# ---------------------------------------------------------------------------
# 用途: 只读 dump PMU falcon 块 0x10A000..0x10A400（找 DMEM 读写端口）
# 动哪个字段/寄存器: 只读：0x10A000..0x10A400
# 输入: 无
# 回退: 只读，无副作用
# 对应 docs: docs/00-overview.md
# 来源: 本项目实测清洗自 V1 研究脚本（已去除本地绝对路径/设备号/敏感信息）
# ---------------------------------------------------------------------------
# -*- coding: utf-8 -*-
"""Read-only dump of the PMU falcon block 0x10A000..0x10A400.

Looking for a DMEMC/DMEMD-style pair: a register that takes an address and a
partner that serves the data.  0x10A1C0/0x10A1C4 is known to serve DMEM reads
but ignores writes, so the write port (if any) is elsewhere in this block.
Nothing is written here.
"""
import os
import sys

D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, D)
import rtcore  # noqa: E402

d = rtcore.RTCore()
bus, dev = d.find(0x10DE, 0x1DB1)
pa = d.bar(bus, dev, 0, 0) & 0xFFFFFFF0
VA, SLOT = d.map(pa, 0x1000000, bus, dev, 0, 0)
rd = lambda o: d.rd(VA, SLOT, o)

for base in range(0x10A000, 0x10A400, 0x40):
    print("%06X: %s" % (base, " ".join("%08X" % rd(base + 4 * i) for i in range(16))))
d.unmap(VA, 0x1000000)
