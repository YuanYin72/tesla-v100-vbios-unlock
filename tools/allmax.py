# ---------------------------------------------------------------------------
# 用途: 一次 elevated 应用稳定最大值：HBM strap + xbar0 + xbarE
# 动哪个字段/寄存器: 0x98BC98（HBM N）/ 0x136404（xbar0 M）/ 0x136E04（xbarE M）
# 输入: [N] [M0] [ME]（默认 N=84/M0=22/ME=21）
# 回退: 重启回原值（运行期写入）
# 对应 docs: docs/04-xbar-domains.md
# 来源: 本项目实测清洗自 V1 研究脚本（已去除本地绝对路径/设备号/敏感信息）
# ---------------------------------------------------------------------------
# -*- coding: utf-8 -*-
"""Apply the stable maxima in one elevated pass.

  HBM   R[0x98BC98] = N=<argv[1]> (default 84 -> 1134 MHz; 82 -> 1107 MHz)
        single access, no scan
  xbar0 0x136404 M=<argv[2]> (default 22 -> 1776 MHz; M=21 faults GT1)
  xbarE 0x136E04 M=<argv[3]> (default 21 -> 1822.5 MHz; M=20 hard-hangs -> 0x133)
        xbarE's PMU granularity is N=189, so its integer M steps land at 1822
        (M=21) or 1739 (M=22) -- exact 1776 is only reachable on xbar0 (N=193).

Video is left alone: M=27 -> 1372.5 MHz is already the driver's declared max.
Every write is read back and reported.  Mem must go first: writing the HBM
strap re-inits the pstate and resets both xbar dividers.
"""
import os
import subprocess
import sys
import time

D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, D)
import rtcore  # noqa: E402

SMI = r"C:\Program Files\NVIDIA Corporation\NVSMI\nvidia-smi.exe"
MEMREG = 0x98BC98
XB0, XBE = 0x136404, 0x136E04

d = rtcore.RTCore()
bus, dev = d.find(0x10DE, 0x1DB1)
pa = d.bar(bus, dev, 0, 0) & 0xFFFFFFF0
VA, SLOT = d.map(pa, 0x1000000, bus, dev, 0, 0)
rd = lambda o: d.rd(VA, SLOT, o)
wr = lambda o, v: d.wr(VA, SLOT, o, v & 0xFFFFFFFF)


def smi(tag):
    q = ["--query-gpu=clocks.sm,clocks.mem,power.draw,temperature.gpu,utilization.gpu",
         "--format=csv,noheader"]
    try:
        out = subprocess.run([SMI] + q, capture_output=True, text=True).stdout.strip()
    except FileNotFoundError:
        out = subprocess.run(["nvidia-smi"] + q, capture_output=True, text=True).stdout.strip()
    print("  smi %-14s %s" % (tag, out))


smi("before")

# --- HBM -------------------------------------------------------------------
N_MEM = int(sys.argv[1]) if len(sys.argv) > 1 else 84
val = 0x00010000 | ((N_MEM & 0xFF) << 8) | 0x02
print("HBM  write R[0x%06X] = 0x%08X  (N=%d -> %.1f MHz)"
      % (MEMREG, val, N_MEM, 27.0 * N_MEM / 2))
wr(MEMREG, val)
time.sleep(0.5)

# --- xbar ------------------------------------------------------------------
M0 = int(sys.argv[2]) if len(sys.argv) > 2 else 22
ME = int(sys.argv[3]) if len(sys.argv) > 3 else 21
for name, reg, m in (("xbar0", XB0, M0), ("xbarE", XBE, ME)):
    v = rd(reg)
    if (v & 0xFF) != m:
        wr(reg, (v & 0xFFFFFF00) | m)
    v2 = rd(reg)
    n = (rd(reg + 0x4C) >> 8) & 0xFF
    p = ((v2 >> 16) & 0xFF) or 1
    print("%-6s [0x%06X] %08X -> %08X  M=%2d P=%d N=%3d  load(193) %.0f MHz  %s"
          % (name, reg, v, v2, v2 & 0xFF, p, n, 202.5 * n / ((v2 & 0xFF) * p),
             "OK" if (v2 & 0xFF) == m else "DID NOT STICK"))

smi("after")
time.sleep(3.0)
smi("t+3s")
d.unmap(VA, 0x1000000)
