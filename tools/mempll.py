# ---------------------------------------------------------------------------
# 用途: 读写 HBM2 PLL 频率 strap（BAR0 0x98BC98），N 值决定显存频率
# 动哪个字段/寄存器: BAR0 0x98BC98（u32：M[23:16]/N[15:8]/P[7:0]，f=27·N/(M·P)；stock N=65→877.5）
# 输入: write <N> [--go] / read / status
# 回退: write 65 回原厂 877.5；或重启（运行期，掉电即回）
# 对应 docs: docs/06-memory-clock.md
# 来源: 本项目实测清洗自 V1 研究脚本（已去除本地绝对路径/设备号/敏感信息）
# ---------------------------------------------------------------------------
"""Targeted access to the HBM2 PLL frequency strap R[0x98BC98] (see log §112).

Word format: {M[23:16], N[15:8], P[7:0]},  f = 27 MHz * N / (M * P)
    stock V100-16G : 0x00014102  M=1 N=65 P=2 -> 877.5 MHz
    target >=1000  : 0x00014B02  M=1 N=75 P=2 -> 1012.5 MHz

This register is at BAR0 0x98BC98, i.e. ABOVE the 0x900000 line that crashed a
16 MB sweep on 11-07.  Therefore:
  * exactly ONE access per invocation, never a scan;
  * `status` uses nvidia-smi only and touches no register;
  * every mutating command needs an explicit --go;
  * stock value is known from the live shadow ROM, so no read-back is needed.

    py -3 -I _mempll.py status
    py -3 -I _mempll.py write 75 --go
    py -3 -I _mempll.py restore --go
"""
import os
import subprocess
import sys
import time

D = os.path.dirname(os.path.abspath(__file__))

REG = 0x98BC98
STOCK = 0x00014102
SMI = r"C:\Program Files\NVIDIA Corporation\NVSMI\nvidia-smi.exe"


def smi():
    q = ["--query-gpu=clocks.sm,clocks.mem,power.draw,temperature.gpu,utilization.gpu",
         "--format=csv,noheader"]
    try:
        out = subprocess.run([SMI] + q, capture_output=True, text=True).stdout.strip()
    except FileNotFoundError:
        out = subprocess.run(["nvidia-smi"] + q, capture_output=True, text=True).stdout.strip()
    return out.splitlines()[-1] if out else "(nvidia-smi failed)"


def procs():
    q = ["--query-compute-apps=pid,used_memory", "--format=csv,noheader"]
    try:
        out = subprocess.run([SMI] + q, capture_output=True, text=True).stdout.strip()
    except FileNotFoundError:
        out = subprocess.run(["nvidia-smi"] + q, capture_output=True, text=True).stdout.strip()
    return out or "(none)"


def word(n):
    return 0x00010000 | ((n & 0xFF) << 8) | 0x02


def main():
    if len(sys.argv) < 2 or sys.argv[1] == "status":
        print("sm/mem/power/temp/util:", smi())
        print("compute procs:", procs())
        return
    cmd = sys.argv[1]
    go = "--go" in sys.argv
    if cmd == "write":
        if len(sys.argv) < 3:
            raise SystemExit("need N")
        n = int(sys.argv[2])
        if not (1 <= n <= 255):
            raise SystemExit("N out of range")
        val = word(n)
        print("plan: R[0x%06X] = 0x%08X  (N=%d -> %.1f MHz)" % (REG, val, n, 27.0 * n / 2))
    elif cmd == "read":
        val = None
        print("plan: read R[0x%06X]" % REG)
    elif cmd == "restore":
        val = STOCK
        print("plan: R[0x%06X] = 0x%08X  (stock 877.5 MHz)" % (REG, val))
    else:
        raise SystemExit(__doc__)

    print("now:", smi())
    print("compute procs:", procs())
    if not go:
        print("\nDRY RUN. add --go to actually touch the register.")
        return

    sys.path.insert(0, D)
    import rtcore
    d = rtcore.RTCore()
    bus, dev = d.find(0x10DE, 0x1DB1)
    pa = d.bar(bus, dev, 0, 0) & 0xFFFFFFF0
    VA, SLOT = d.map(pa, 0x1000000, bus, dev, 0, 0)
    t0 = time.time()
    if val is None:
        got = d.rd(VA, SLOT, REG)
        print("R[0x%06X] = 0x%08X   N=%d M=%d P=%d -> %.1f MHz"
              % (REG, got, (got >> 8) & 0xFF, (got >> 16) & 0xFF or 1,
                 got & 0xFF or 1, 27.0 * ((got >> 8) & 0xFF) / 2))
        d.unmap(VA, 0x1000000)
        return
    d.wr(VA, SLOT, REG, val)
    time.sleep(0.2)
    d.unmap(VA, 0x1000000)
    print("write issued in %.1f ms" % ((time.time() - t0) * 1e3))
    for i in range(6):
        time.sleep(1.0)
        print("  t+%ds  %s" % (i + 1, smi()))


if __name__ == "__main__":
    main()
