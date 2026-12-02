# ---------------------------------------------------------------------------
# 用途: 只读监视四个 PLL 分频字的跳变
# 动哪个字段/寄存器: 只读：0x132A04/0x136404/0x136E04/0x136604
# 输入: [秒] [间隔]
# 回退: 只读，无副作用
# 对应 docs: docs/05-voltage-rail.md
# 来源: 本项目实测清洗自 V1 研究脚本（已去除本地绝对路径/设备号/敏感信息）
# ---------------------------------------------------------------------------
# -*- coding: utf-8 -*-
"""Read-only watcher for the four PLL divider words.

Samples 0x132A04 / 0x136404 / 0x136E04 / 0x136604 a few times a second and logs
only the transitions, so a PLL power-down + re-init shows up as the divider
falling to 0 / a BADF* transient and then coming back to whatever value the
re-init source uses.  That tells us whether the video M=22 baked into the image
is what the block returns to (image is the source) or whether it comes back as
27 (the driver / another table owns it).

No writes at all.

    py -I _vidwatch.py [seconds] [interval]
"""
import os
import sys
import time

D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, D)
import rtcore  # noqa: E402

secs = float(sys.argv[1]) if len(sys.argv) > 1 else 300.0
dt = float(sys.argv[2]) if len(sys.argv) > 2 else 0.5
REGS = (("sm", 0x132A04), ("xbar0", 0x136404), ("xbarE", 0x136E04), ("video", 0x136604))
out_path = os.path.join(D, "_vidwatch.txt")

d = rtcore.RTCore()
bus, dev = d.find(0x10DE, 0x1DB1)
pa = d.bar(bus, dev, 0, 0) & 0xFFFFFFF0
VA, SLOT = d.map(pa, 0x1000000, bus, dev, 0, 0)
rd = lambda o: d.rd(VA, SLOT, o)

f = open(out_path, "w", encoding="utf-8")


def L(s):
    line = "%s  %s" % (time.strftime("%H:%M:%S"), s)
    f.write(line + "\n")
    f.flush()
    print(line)


prev = None
L("watch start: %d s @ %.2f s" % (secs, dt))
t0 = time.time()
n = 0
while time.time() - t0 < secs:
    cur = tuple(rd(r) for _, r in REGS)
    if cur != prev:
        parts = []
        for (name, _), v in zip(REGS, cur):
            parts.append("%s=%08X(M=%d)" % (name, v, v & 0xFF))
        L(" ".join(parts))
        prev = cur
    n += 1
    time.sleep(dt)
L("watch end: %d samples, %d transitions" % (n, 0))
d.unmap(VA, 0x1000000)
f.close()
