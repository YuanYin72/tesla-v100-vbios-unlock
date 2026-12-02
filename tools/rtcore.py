# ---------------------------------------------------------------------------
# 用途: RTCore64.sys 的 BAR0 读写封装（第三方签名驱动，只调用不打包）
# 动哪个字段/寄存器: 通用 BAR0 访问（map/read/write，经 \\.\RTCore64）
# 输入: 被其它工具 import；也可直接跑做 probe
# 回退: 只读/按调用方；无持久写入
# 对应 docs: docs/01-injection.md
# 来源: 本项目实测清洗自 V1 研究脚本（已去除本地绝对路径/设备号/敏感信息）
# ---------------------------------------------------------------------------
"""BAR0 access through MSI Afterburner's RTCore64.sys -- no testsigning needed.

RTCore64 is a WHQL-signed driver that is already running (service RTCore64).
Its device \\\\.\\RTCore64 grants GENERIC_READ|WRITE to Administrators and
exposes, in this build (DDK 7600):

  0x80002040  map     in 48 B: qword pa @0, dword len @0x10,
                              {bus,fn,dev,bar} @0x20
                      out:    qword va @8, dword slot @0x2c
  0x80002048  read    in 48 B: qword va @8, dword off @0x14, dword size @0x18,
                              dword slot @0x2c  ->  dword value @0x1c
  0x8000204C  write   same layout, value in @0x1c
  0x80002050  pci cfg read  in 24 B: bus @0, fn @4, dev @8, off @0xc,
                              len @0x10  ->  dword value @0x14
  0x80002044  unmap   in 48 B: qword va @8, dword len @0x10

All METHOD_BUFFERED, so input and output share one buffer.

map() is gated: the pa must lie inside [bar_base, bar_base+16 MB) of the PCI
BAR named by the descriptor (@0x20: bus, function, device, bar index).
That gate is exactly what we need -- the V100's BAR0 is 16 MB.

    python rtcore.py            # probe: find V100, read 0x132A04
"""
import ctypes as C
import struct
import sys

GENERIC_READ, GENERIC_WRITE = 0x80000000, 0x40000000
OPEN_EXISTING = 3
IO_MAP, IO_RD, IO_WR, IO_PCI_RD, IO_UNMAP = (
    0x80002040, 0x80002048, 0x8000204C, 0x80002050, 0x80002044)

k32 = C.WinDLL('kernel32', use_last_error=True)
k32.CreateFileW.restype = C.c_void_p
k32.CreateFileW.argtypes = [C.c_wchar_p, C.c_uint, C.c_uint, C.c_void_p,
                            C.c_uint, C.c_uint, C.c_void_p]
k32.DeviceIoControl.restype = C.c_int
k32.DeviceIoControl.argtypes = [C.c_void_p, C.c_uint, C.c_void_p,
                                C.c_uint, C.c_void_p, C.c_uint,
                                C.POINTER(C.c_uint), C.c_void_p]


class RTCore:
    def __init__(self, path=r"\\.\RTCore64"):
        self.h = k32.CreateFileW(path, GENERIC_READ | GENERIC_WRITE, 0, None,
                                 OPEN_EXISTING, 0, None)
        if self.h in (None, C.c_void_p(-1).value):
            raise OSError("open %s failed: %d" % (path, C.get_last_error()))

    def _io(self, code, buf, n=48):
        got = C.c_uint(0)
        b = (C.c_ubyte * n).from_buffer(buf)
        ok = k32.DeviceIoControl(self.h, code, b, n, b, n, C.byref(got), None)
        if not ok:
            raise OSError("ioctl %08X failed: %d" % (code, C.get_last_error()))
        return bytes(buf)

    # -- PCI config ---------------------------------------------------
    def pci_read(self, bus, dev, fn, off, size=4):
        buf = C.create_string_buffer(
            struct.pack('<6I', bus, fn, dev, off, size, 0), 48)
        return struct.unpack_from('<I', self._io(IO_PCI_RD, buf, 24), 0x14)[0]

    def find(self, vid, did):
        for bus in range(256):
            for dev in range(8):
                v = self.pci_read(bus, dev, 0, 0)
                if v == (did << 16) | vid:
                    return bus, dev
        return None

    def bar(self, bus, dev, fn, idx):
        return self.pci_read(bus, dev, fn, 0x10 + 4 * idx)

    # -- BAR mapping --------------------------------------------------
    def map(self, pa, length, bus, dev, fn, bar_idx):
        buf = C.create_string_buffer(48)
        struct.pack_into('<Q', buf, 0, pa)
        struct.pack_into('<I', buf, 0x10, length)
        struct.pack_into('<4I', buf, 0x20, bus, fn, dev, bar_idx)
        out = self._io(IO_MAP, buf)
        va, slot = struct.unpack_from('<Q', out, 8)[0], struct.unpack_from('<I', out, 0x2C)[0]
        if not va:
            raise OSError("map pa=%08X failed (gate rejected)" % pa)
        return va, slot

    def unmap(self, va, length):
        buf = C.create_string_buffer(48)
        struct.pack_into('<Q', buf, 8, va)
        struct.pack_into('<I', buf, 0x10, length)
        self._io(IO_UNMAP, buf)

    def rd(self, va, slot, off, size=4):
        buf = C.create_string_buffer(48)
        struct.pack_into('<Q', buf, 8, va)
        struct.pack_into('<2I', buf, 0x14, off, size)
        struct.pack_into('<I', buf, 0x2C, slot)
        return struct.unpack_from('<I', self._io(IO_RD, buf), 0x1C)[0]

    def wr(self, va, slot, off, val, size=4):
        buf = C.create_string_buffer(48)
        struct.pack_into('<Q', buf, 8, va)
        struct.pack_into('<2I', buf, 0x14, off, size)
        struct.pack_into('<I', buf, 0x1C, val)
        struct.pack_into('<I', buf, 0x2C, slot)
        self._io(IO_WR, buf)


class Bar0:
    """Same surface as bar0v.Bar0, so existing scripts work unchanged."""

    def __init__(self):
        self.d = RTCore()
        hit = self.d.find(0x10DE, 0x1DB1)
        if not hit:
            raise OSError("V100 not found in PCI config space")
        self.bus, self.dev = hit
        self.pa = self.d.bar(self.bus, self.dev, 0, 0) & 0xFFFFFFF0
        self.va, self.slot = self.d.map(self.pa, 0x1000000,
                                        self.bus, self.dev, 0, 0)

    def rd(self, off):
        return self.d.rd(self.va, self.slot, off)

    def wr(self, off, val):
        self.d.wr(self.va, self.slot, off, val & 0xFFFFFFFF)


if __name__ == '__main__':
    try:
        d = RTCore()
    except OSError as e:
        print("FAIL", e)
        sys.exit(1)
    hit = d.find(0x10DE, 0x1DB1)
    print("V100 at bus %s" % (("%02X:%02X.0" % hit) if hit else "NOT FOUND"))
    if not hit:
        sys.exit(1)
    bus, dev = hit
    for i in range(6):
        print("  BAR%d = %08X" % (i, d.bar(bus, dev, 0, i)))
    pa = d.bar(bus, dev, 0, 0) & 0xFFFFFFF0
    va, slot = d.map(pa, 0x1000000, bus, dev, 0, 0)
    print("mapped pa=%08X -> va=%016X slot=%d" % (pa, va, slot))
    for off in (0x132A00, 0x132A04, 0x132A50):
        print("  [%08X] = %08X" % (off, d.rd(va, slot, off)))
