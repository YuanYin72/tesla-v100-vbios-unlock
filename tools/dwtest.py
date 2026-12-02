# ---------------------------------------------------------------------------
# 用途: 诊断 ladder 写入为何没落地（四种写法各试一行后恢复）
# 动哪个字段/寄存器: 写 ladder 行（诊断，含写入，事后恢复该行）
# 输入: 无
# 回退: 读回并恢复该行
# 对应 docs: docs/05-voltage-rail.md
# 来源: 本项目实测清洗自 V1 研究脚本（已去除本地绝对路径/设备号/敏感信息）
# ---------------------------------------------------------------------------
# -*- coding: utf-8 -*-
"""Why did the ladder write not land?  Four write dialects, one row, no PMU halt.

Baseline row 0 (lowest DVFS row, 405 MHz) is read, its V column nudged one
6250 uV grid step by each dialect in turn, read back, and restored.  Nothing
here halts the PMU: if a plain port write works we never need to.

    py -I _dwtest.py
"""
import os
import sys
import time

D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, D)
import rtcore  # noqa: E402

PORTA, PORTD = 0x10A1C0, 0x10A1C4
LAD, STRIDE = 0xD074, 24
ROW = 0

d = rtcore.RTCore()
bus, dev = d.find(0x10DE, 0x1DB1)
pa = d.bar(bus, dev, 0, 0) & 0xFFFFFFF0
VA, SLOT = d.map(pa, 0x1000000, bus, dev, 0, 0)
rd = lambda o: d.rd(VA, SLOT, o)
wr = lambda o, v: d.wr(VA, SLOT, o, v & 0xFFFFFFFF)


def dread(a, flag):
    wr(PORTA, (0x02000000 | (a & 0xFFFF)) if flag else a)
    return rd(PORTD)


def dwrite(a, v, flag, delay):
    wr(PORTA, (0x02000000 | (a & 0xFFFF)) if flag else a)
    if delay:
        time.sleep(delay)
    wr(PORTD, v & 0xFFFFFFFF)


base = LAD + ROW * STRIDE
before = [dread(base + 4 * i, False) for i in range(6)]
print("row %d before : %s" % (ROW, " ".join("%08X" % x for x in before)))
print("  flag-read  : %s" % " ".join("%08X" % dread(base + 4 * i, True) for i in range(6)))
target = before[2] + 6250
print("target V = %d (one grid step above %d)\n" % (target, before[2]))

dialects = [
    ("plain addr, no delay", False, 0.0),
    ("plain addr, 50 us", False, 50e-6),
    ("flag  addr, no delay", True, 0.0),
    ("flag  addr, 50 us", True, 50e-6),
]
landed = None
for name, flag, delay in dialects:
    dwrite(base + 8, target, flag, delay)
    dwrite(base + 12, target, flag, delay)
    time.sleep(0.05)
    got = [dread(base + 4 * i, False) for i in range(6)]
    ok = got[2] == target and got[3] == target
    print("%-22s -> %s  %s" % (name, "LANDED" if ok else "no effect",
                               " ".join("%08X" % x for x in got)))
    if ok:
        landed = name
        dwrite(base + 8, before[2], flag, delay)
        dwrite(base + 12, before[2], flag, delay)
        break

after = [dread(base + 4 * i, False) for i in range(6)]
print("\nrow %d after  : %s" % (ROW, " ".join("%08X" % x for x in after)))
print("restored=%s   landed_dialect=%s" % (after == before, landed or "NONE"))
d.unmap(VA, 0x1000000)
