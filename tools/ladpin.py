# ---------------------------------------------------------------------------
# 用途: 把一段 PMU ladder 行钉到同一 (f,V) 对
# 动哪个字段/寄存器: 镜像 ladder 行 0xD074 + 24*r（改 dword1/2/3）
# 输入: show/pin/orig <lo> <hi> <f_MHz> <uV>
# 回退: orig 子命令可撤销
# 对应 docs: docs/05-voltage-rail.md
# 来源: 本项目实测清洗自 V1 研究脚本（已去除本地绝对路径/设备号/敏感信息）
# ---------------------------------------------------------------------------
# -*- coding: utf-8 -*-
"""Pin a range of PMU ladder rows to one (f, V) pair.

Row layout (confirmed): 0xD074 + 24*r = {tag=0x00030000|r, f_MHz, V_uV, V_uV, 0, 0}

    py -I _ladpin.py show <lo> <hi>
    py -I _ladpin.py pin  <lo> <hi> <f_MHz> <uV>
    py -I _ladpin.py orig <lo> <hi> <f_MHz> <uV>     # same as pin, for undo

Only dwords 1,2,3 (f, V, V) are written; tag and the two trailing zeros are
left alone and verified unchanged.
"""
import os
import sys

D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, D)
from rtcore import Bar0                      # noqa: E402

LAD = 0xD074
STRIDE = 24
ROWS = 128

b = Bar0()


def dmem(a, tries=6):
    last = None
    for _ in range(tries):
        b.wr(0x10A1C0, a)
        v = b.rd(0x10A1C4)
        if last == v:
            return v
        last = v
    return last


def dmem_wr(a, v):
    b.wr(0x10A1C0, a)
    b.wr(0x10A1C4, v & 0xFFFFFFFF)


def row(r):
    base = LAD + r * STRIDE
    return [dmem(base + 4 * i) for i in range(6)]


def fmt(r, v):
    return ("  r%-3d tag=0x%08X f=%5d V=%8d %8d  x4=0x%08X x5=0x%08X"
            % (r, v[0], v[1], v[2], v[3], v[4], v[5]))


def show(lo, hi):
    for r in range(lo, hi + 1):
        print(fmt(r, row(r)))


def pin(lo, hi, f, uv):
    assert 0 <= lo <= hi < ROWS
    bad = 0
    for r in range(lo, hi + 1):
        before = row(r)
        base = LAD + r * STRIDE
        dmem_wr(base + 4, f)
        dmem_wr(base + 8, uv)
        dmem_wr(base + 12, uv)
        after = row(r)
        ok = (after[1] == f and after[2] == uv and after[3] == uv
              and after[0] == before[0] and after[4] == before[4]
              and after[5] == before[5])
        if not ok:
            bad += 1
            print("MISMATCH r%d" % r)
            print("  before" + fmt(r, before)[5:])
            print("  after " + fmt(r, after)[5:])
    print("pinned r%d..r%d -> f=%d V=%d  mismatches=%d" % (lo, hi, f, uv, bad))
    return bad


if len(sys.argv) >= 4 and sys.argv[1] == 'show':
    show(int(sys.argv[2]), int(sys.argv[3]))
elif len(sys.argv) >= 6 and sys.argv[1] in ('pin', 'orig'):
    lo, hi = int(sys.argv[2]), int(sys.argv[3])
    f, uv = int(sys.argv[4]), int(sys.argv[5])
    pin(lo, hi, f, uv)
    print("--- readback")
    show(lo, hi)
else:
    print(__doc__)
