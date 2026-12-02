# ---------------------------------------------------------------------------
# 用途: 只读持续记录 Vcore 设定点 + SM PLL 到 CSV（压测时用）
# 动哪个字段/寄存器: 只读（0x0ADE8 设定点 + SM PLL）
# 输入: [秒] [采样间隔]
# 回退: 只读，无副作用
# 对应 docs: docs/05-voltage-rail.md
# 来源: 本项目实测清洗自 V1 研究脚本（已去除本地绝对路径/设备号/敏感信息）
# ---------------------------------------------------------------------------
# -*- coding: utf-8 -*-
"""Log the applied Vcore setpoint + SM PLL continuously (read-only).

For capturing the real rail during a benchmark run: start it elevated before
the run, then correlate _railmon.csv with the benchmark's clock/temp series.

    py -I _railmon.py [seconds] [interval_s]

CSV columns: t, vcore_uV, aux_uV, M, P, N, f_MHz
0x0ADE8 = applied Vcore setpoint (the ladder row the PMU selected).
"""
import os
import struct
import sys
import time

D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, D)
from rtcore import Bar0  # noqa: E402

secs = float(sys.argv[1]) if len(sys.argv) > 1 else 600.0
dt = float(sys.argv[2]) if len(sys.argv) > 2 else 0.5
out = os.path.join(D, '_railmon.csv')


def main():
    b = Bar0()

    def dmem(a):
        b.wr(0x10A1C0, a)
        return b.rd(0x10A1C4)

    with open(out, 'w', encoding='utf-8') as f:
        f.write('t,vcore_uV,aux_uV,M,P,N,f_MHz\n')
        t0 = time.time()
        while time.time() - t0 < secs:
            d, g = b.rd(0x132A04), b.rd(0x132A50)
            M, P = d & 0xFF, (d >> 16) & 0xFF
            N = (g >> 8) & 0xFF
            v = struct.unpack('<f', struct.pack('<I', dmem(0x0ADE8)))[0]
            a = struct.unpack('<f', struct.pack('<I', dmem(0x0B39C)))[0]
            f.write('%.2f,%.0f,%.0f,%d,%d,%d,%.1f\n' % (
                time.time() - t0, v, a, M, P, N,
                202.5 * N / (M * P) if M * P else 0.0))
            f.flush()
            time.sleep(dt)
    print('wrote %s' % out)


if __name__ == '__main__':
    main()
