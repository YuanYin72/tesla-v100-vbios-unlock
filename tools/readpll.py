# ---------------------------------------------------------------------------
# 用途: 只读打印四个 PLL 块 + HBM strap 的当前分频/频率
# 动哪个字段/寄存器: 只读：0x132A04 / 0x136404 / 0x136604 / 0x136E04 / 0x98BC98
# 输入: 无
# 回退: 只读，无副作用
# 对应 docs: docs/04-xbar-domains.md
# 来源: 本项目实测清洗自 V1 研究脚本（已去除本地绝对路径/设备号/敏感信息）
# ---------------------------------------------------------------------------
import sys
sys.path.insert(0, r'.')
import rtcore
d = rtcore.RTCore()
bus, dev = d.find(0x10DE, 0x1DB1)
pa = d.bar(bus, dev, 0, 0) & 0xFFFFFFF0
VA, SLOT = d.map(pa, 0x1000000, bus, dev, 0, 0)
for name, off, n_off in [('xbar0', 0x136404, 0x136450), ('xbarE', 0x136E04, 0x136E50),
                         ('video', 0x136604, 0x136650), ('sm', 0x132A04, 0x132A50)]:
    v = d.rd(VA, SLOT, off); n = d.rd(VA, SLOT, n_off)
    print('%-6s [%06X]=%08X M=%d P=%d  Nword=%08X N=%d' % (name, off, v, v & 0xFF, (v >> 16) & 0xFF, n, (n >> 8) & 0xFF))
# HBM strap
v = d.rd(VA, SLOT, 0x98BC98)
print('HBM [0x98BC98]=%08X N=%d -> %.1f MHz' % (v, v & 0xFFFF, 877.5 * (v & 0xFFFF) / 65.0))