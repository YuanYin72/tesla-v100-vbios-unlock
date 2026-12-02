# ---------------------------------------------------------------------------
# 用途: 一次性写 xbar0 后分频 M（寄存器 0x136404 低字节）
# 动哪个字段/寄存器: BAR0 0x136404（低字节 M；只改 M，保留 P/N tag）
# 输入: <M>（默认 27；定稿用 22）
# 回退: 改回读到的原 M；或重启
# 对应 docs: docs/04-xbar-domains.md
# 来源: 本项目实测清洗自 V1 研究脚本（已去除本地绝对路径/设备号/敏感信息）
# ---------------------------------------------------------------------------
"""Set the xbar post-divider M (0x136404 low byte) to a given value, one shot.

0x136404 holds whatever POST/VBIOS wrote (B901001B, M=27); nothing else ever
rewrites it (log §115.1), so a single write is enough -- no keeper needed.
The M byte only: the rest of the word (P, N tag) is left exactly as found.

    py -3 -I _xbset.py 24
"""
import os, sys
D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, D)
import rtcore

m = int(sys.argv[1], 0) if len(sys.argv) > 1 else 27
assert 19 <= m <= 27, "M outside the legal 19..27 range"

d = rtcore.RTCore()
bus, dev = d.find(0x10DE, 0x1DB1)
pa = d.bar(bus, dev, 0, 0) & 0xFFFFFFF0
VA, SLOT = d.map(pa, 0x1000000, bus, dev, 0, 0)
rd = lambda o: d.rd(VA, SLOT, o)
wr = lambda o, v: d.wr(VA, SLOT, o, v & 0xFFFFFFFF)

def show(tag):
    v = rd(0x136404); g = rd(0x136450)
    n = (g >> 8) & 0xFF
    print("%s 0x136404=%08X M=%2d  0x136E04=%08X M=%2d  N=%d -> %.0f MHz"
          % (tag, v, v & 0xFF, rd(0x136E04), rd(0x136E04) & 0xFF, n,
             7.5 * n * 27.0 / (m * ((v >> 16) & 0xFF or 1))))

show("before")
v = rd(0x136404)
t = (v & 0xFFFFFF00) | m
if (v & 0xFF) != m:
    wr(0x136404, t)
show("after ")
