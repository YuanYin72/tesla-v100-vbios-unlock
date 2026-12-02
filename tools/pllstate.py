# ---------------------------------------------------------------------------
# 用途: 只读 dump 四个 0xB9 PLL 块 + HBM strap
# 动哪个字段/寄存器: 只读：同 readpll
# 输入: 无
# 回退: 只读，无副作用
# 对应 docs: docs/04-xbar-domains.md
# 来源: 本项目实测清洗自 V1 研究脚本（已去除本地绝对路径/设备号/敏感信息）
# ---------------------------------------------------------------------------
# -*- coding: utf-8 -*-
"""Read-only dump of the four 0xB9 PLL blocks + the HBM strap.

No writes.  Safe on a live system (unlike 0x98BC98, which is only *read* here
through the same single-access path _mempll.py uses -- see the 21:34 BSOD).

    py -3 -I _pllstate.py
"""
import os
import sys

D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, D)
import rtcore  # noqa: E402

BLOCKS = (
    ("xbar0", 0x136404, 0x136450, 193.0),
    ("xbarE", 0x136E04, 0x136E50, 189.0),
    ("video", 0x136604, 0x136650, 0.0),
    ("sm",    0x132A04, 0x132A50, 0.0),
)

d = rtcore.RTCore()
bus, dev = d.find(0x10DE, 0x1DB1)
pa = d.bar(bus, dev, 0, 0) & 0xFFFFFFF0
VA, SLOT = d.map(pa, 0x1000000, bus, dev, 0, 0)
rd = lambda o: d.rd(VA, SLOT, o)

out = ["bar0 pa=0x%X va=0x%X slot=%d" % (pa, VA, SLOT)]
for name, div, gr, load_n in BLOCKS:
    v, g = rd(div), rd(gr)
    m = v & 0xFF
    p = ((v >> 16) & 0xFF) or 1
    n = (g >> 8) & 0xFF
    line = "%-6s [0x%06X]=%08X M=%2d P=%d N=%3d" % (name, div, v, m, p, n)
    if n and m:
        line += "  idle %.0f" % (7.5 * n * 27.0 / (m * p))
        if load_n:
            line += "  load(%.0f) %.0f" % (load_n, 202.5 * load_n / (m * p))
    out.append(line)

txt = "\n".join(out)
print(txt)
open(os.path.join(D, "_pllstate.txt"), "w", encoding="utf-8").write(txt + "\n")
