# ---------------------------------------------------------------------------
# 用途: 一次性写某个 0xB9 PLL 块的 M 字节并校验是否保持（xbarE/xbar0/video/sm）
# 动哪个字段/寄存器: 0x136404 / 0x136604 / 0x136E04 / 0x132A04（低字节 M）
# 输入: <block> <M>（如 xbarE 22）
# 回退: 写回原 M；或重启
# 对应 docs: docs/04-xbar-domains.md
# 来源: 本项目实测清洗自 V1 研究脚本（已去除本地绝对路径/设备号/敏感信息）
# ---------------------------------------------------------------------------
"""Write the M byte of a named 0xB9 PLL block, one shot, and verify it holds.

The four blocks share one layout: low byte = M, bits[23:16] = P, and the N
granularity word sits at +0x50 bits[15:8].  Only the M byte is touched, so tag
and P stay exactly as the PMU left them (log §51 / §115.1).

    py -3 -I _pllset.py xbarE 26      # 0x136E04, the block GPU-Z calls Crossbar
    py -3 -I _pllset.py xbar0 21      # 0x136404, the block the ladder used

Exit 3 if the write did not stick (PMU rewrote it immediately).
"""
import os
import sys

D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, D)
import rtcore  # noqa: E402

BLOCKS = {
    "xbar0": (0x136404, 0x136450),   # PMU domain id=3
    "xbarE": (0x136E04, 0x136E50),   # PMU domain id=2, GPU-Z CrossbarClock
    "video": (0x136604, 0x136650),   # PMU domain id=0x0B
    # SM PLL.  The PMU owns N (the +0x50 word does not take writes), but M is
    # free: M=26 makes every PMU-selected N run 27/26 = +3.85% faster than the
    # clock the driver believes it requested (log §128).  The PMU never
    # rewrites M, so one shot per boot holds -- verified 120 s under full load.
    "sm": (0x132A04, 0x132A50),
}

name = sys.argv[1] if len(sys.argv) > 1 else "xbar0"
m = int(sys.argv[2], 0) if len(sys.argv) > 2 else 27
assert name in BLOCKS, "pick one of %s" % ", ".join(BLOCKS)
assert 19 <= m <= 27, "M outside the tested 19..27 range"
DIV, GR = BLOCKS[name]

d = rtcore.RTCore()
bus, dev = d.find(0x10DE, 0x1DB1)
pa = d.bar(bus, dev, 0, 0) & 0xFFFFFFF0
VA, SLOT = d.map(pa, 0x1000000, bus, dev, 0, 0)
rd = lambda o: d.rd(VA, SLOT, o)
wr = lambda o, v: d.wr(VA, SLOT, o, v & 0xFFFFFFFF)


def show(tag):
    v, g, a = rd(DIV), rd(GR), rd(0x00 + DIV - 0x04)
    n = (g >> 8) & 0xFF
    p = ((v >> 16) & 0xFF) or 1
    print("%s %s[0x%06X]=%08X M=%2d P=%d N=%3d -> idle %.0f / load(193) %.0f MHz"
          % (tag, name, DIV, v, v & 0xFF, p, n,
             7.5 * n * 27.0 / ((v & 0xFF) * p), 202.5 * 193.0 / ((v & 0xFF) * p)))
    return v


v = show("before")
if (v & 0xFF) != m:
    wr(DIV, (v & 0xFFFFFF00) | m)
v2 = show("after ")
if (v2 & 0xFF) != m:
    print("WRITE DID NOT STICK (PMU owns this block)")
    sys.exit(3)
