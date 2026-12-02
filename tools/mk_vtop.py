# ---------------------------------------------------------------------------
# 用途: 编辑 VFE eq17.c0（0x3192F）抬高整条 V/F 阶梯，生成新镜像
# 动哪个字段/寄存器: 镜像 0x3192F（eq17.c0 float32）+ 校验和 0x3DDFF
# 输入: 改 BASE 为你自己的镜像；输出 _img_ladp*.bin
# 回退: 保留/使用原镜像
# 对应 docs: docs/05-voltage-rail.md
# 来源: 本项目实测清洗自 V1 研究脚本（已去除本地绝对路径/设备号/敏感信息）
# ---------------------------------------------------------------------------
import struct, hashlib, sys
D = r'.'
BASE = D + r'\_img_ladp50.bin'
C0 = 0x3192F          # eq17.c0 (LE float32), current -1093.7894
CHK = 0x3DDFF         # partition checksum
b = open(BASE, 'rb').read()
cur = struct.unpack('<f', b[C0:C0+4])[0]
print('base c0 = %.4f  chk=0x%02X  sha16=%s' % (cur, b[CHK], hashlib.sha256(b).hexdigest()[:16]))
for delta, name in ((40.0, '_img_ladp90.bin'), (50.0, '_img_ladp100.bin'), (60.0, '_img_ladp110.bin')):
    img = bytearray(b)
    old = bytes(img[C0:C0+4])
    struct.pack_into('<f', img, C0, cur + delta)
    d = sum(img[C0+k] - old[k] for k in range(4)) & 0xFF
    img[CHK] = (b[CHK] - d) & 0xFF
    out = D + '\\' + name
    open(out, 'wb').write(bytes(img))
    print('%s c0=%.4f chk=0x%02X sha16=%s' % (name, cur+delta, img[CHK], hashlib.sha256(bytes(img)).hexdigest()[:16]))