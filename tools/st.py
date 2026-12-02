# ---------------------------------------------------------------------------
# 用途: 只读状态 dump：四个 PLL 块 + nvidia-smi + ladder 两次
# 动哪个字段/寄存器: 只读
# 输入: 无
# 回退: 只读，无副作用
# 对应 docs: docs/04-xbar-domains.md
# 来源: 本项目实测清洗自 V1 研究脚本（已去除本地绝对路径/设备号/敏感信息）
# ---------------------------------------------------------------------------
# -*- coding: utf-8 -*-
"""Read-only state dump: four PLL blocks + nvidia-smi + ladder rows twice.

The double ladder read answers one question: is the f column a static table
(identical on both reads) or a value the PMU rewrites live?
"""
import os
import subprocess
import sys
import time

D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, D)
import rtcore  # noqa: E402

BLOCKS = {
    "xbar0": (0x136404, 0x136450),
    "xbarE": (0x136E04, 0x136E50),
    "video": (0x136604, 0x136650),
    "sm": (0x132A04, 0x132A50),
}
SMI = r"C:\Program Files\NVIDIA Corporation\NVSMI\nvidia-smi.exe"
LAD, STRIDE = 0xD074, 24

d = rtcore.RTCore()
bus, dev = d.find(0x10DE, 0x1DB1)
pa = d.bar(bus, dev, 0, 0) & 0xFFFFFFF0
VA, SLOT = d.map(pa, 0x1000000, bus, dev, 0, 0)
rd = lambda o: d.rd(VA, SLOT, o)


def smi():
    q = ["--query-gpu=clocks.sm,clocks.mem,power.draw,temperature.gpu,utilization.gpu",
         "--format=csv,noheader"]
    try:
        return subprocess.run([SMI] + q, capture_output=True, text=True).stdout.strip()
    except FileNotFoundError:
        return subprocess.run(["nvidia-smi"] + q, capture_output=True, text=True).stdout.strip()


def dmem(a, tries=6):
    last = None
    for _ in range(tries):
        d.wr(VA, SLOT, 0x10A1C0, a)
        v = rd(0x10A1C4)
        if last == v:
            return v
        last = v
    return last


print("smi:", smi())
print()
for k, (div, gr) in BLOCKS.items():
    v, g = rd(div), rd(gr)
    n = (g >> 8) & 0xFF
    p = ((v >> 16) & 0xFF) or 1
    m = v & 0xFF
    print("%-6s [0x%06X]=%08X M=%2d P=%d N=%3d -> idle %6.0f / load(193) %6.0f MHz"
          % (k, div, v, m, p, n, 7.5 * n * 27.0 / (m * p), 202.5 * n / (m * p)))


def snap():
    return {r: [dmem(LAD + r * STRIDE + 4 * i) for i in range(4)] for r in range(108, 128)}


a = snap()
time.sleep(6.0)
b = snap()
print("\nladder rows 108..127  (f, V, V, x4)")
for r in range(108, 128):
    tag = a[r][0]
    diff = "" if a[r] == b[r] else "   <-- CHANGED"
    print("  r%-3d tag=%08X f=%5d V=%8d %8d%s"
          % (r, tag, a[r][1], a[r][2], a[r][3], diff))
print("\nstatic_f=%s  static_all=%s"
      % (all(a[r][1] == b[r][1] for r in a), all(a[r] == b[r] for r in a)))
print("smi:", smi())
d.unmap(VA, 0x1000000)
