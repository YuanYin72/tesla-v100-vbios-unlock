# ---------------------------------------------------------------------------
# 用途: 只读实时扫描 BAR0 时钟窗口里的 0xB9 PLL 块
# 动哪个字段/寄存器: 只读：BAR0 时钟窗口
# 输入: 无
# 回退: 只读，无副作用
# 对应 docs: docs/04-xbar-domains.md
# 来源: 本项目实测清洗自 V1 研究脚本（已去除本地绝对路径/设备号/敏感信息）
# ---------------------------------------------------------------------------
# -*- coding: utf-8 -*-
"""Live read-only scan of the BAR0 clock windows for 0xB9-tagged PLL blocks.

Known blocks: sm 0x132A04, xbar0 0x136404, video 0x136604, xbarE 0x136E04.
The offline 11-07 dump also showed six more at 0x1E0204 + 0x400*k with the
same M=27/P=4/N=18 pattern as the SM block -- this checks them live.

    py -3 -I _pllscan_live.py
"""
import os
import sys

D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, D)
import rtcore  # noqa: E402

WINDOWS = ((0x132000, 0x137000), (0x1E0200, 0x1E1700))
KNOWN = {0x132A04: "sm", 0x136404: "xbar0", 0x136E04: "xbarE", 0x136604: "video"}

d = rtcore.RTCore()
bus, dev = d.find(0x10DE, 0x1DB1)
pa = d.bar(bus, dev, 0, 0) & 0xFFFFFFF0
VA, SLOT = d.map(pa, 0x1000000, bus, dev, 0, 0)
rd = lambda o: d.rd(VA, SLOT, o)

out = []
seen = set()
for a, z in WINDOWS:
    for o in range(a, z, 4):
        if o in seen:
            continue
        seen.add(o)
        v = rd(o)
        if (v >> 24) != 0xB9:
            continue
        m = v & 0xFF
        p = (v >> 16) & 0xFF
        if not (1 <= m <= 0xFF) or not (1 <= p <= 0x3F):
            continue
        gr = rd(o + 0x4C)
        n = (gr >> 8) & 0x1FF
        if not n:
            continue
        name = KNOWN.get(o, "?")
        out.append("%-6s 0x%06X = %08X  M=%3d P=%d N=%3d  f=%8.1f MHz"
                   % (name, o, v, m, p, n, 202.5 * n / (m * p)))

txt = "\n".join(out) if out else "(none)"
print(txt)
open(os.path.join(D, "_pllscan_live.txt"), "w", encoding="utf-8").write(txt + "\n")
