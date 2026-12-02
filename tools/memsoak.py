# ---------------------------------------------------------------------------
# 用途: HBM 满载 + 全数据校验（字节级比对，ECC 不可用时唯一可靠信号）
# 动哪个字段/寄存器: 本身不写寄存器；配合 mempll 设的 strap
# 输入: [passes] [iters]
# 回退: 只读/无寄存器写
# 对应 docs: docs/06-memory-clock.md
# 来源: 本项目实测清洗自 V1 研究脚本（已去除本地绝对路径/设备号/敏感信息）
# ---------------------------------------------------------------------------
# -*- coding: utf-8 -*-
"""HBM soak with full data verification.

1. fills a 512 MB device buffer with a 64 KB pseudo-random pattern (H2D),
2. streams it through the read kernel N times (L2 -> HBM),
3. copies it back (D2H) and compares every byte.

ECC counters are N/A on this SKU, so a byte-exact compare is the only reliable
error signal.  The caller sets the strap with _mempll.py first.

    py -3 -I _memsoak.py [passes] [iters]
"""
import ctypes as C
import os
import sys
import time

D = os.path.dirname(os.path.abspath(__file__))
PASSES = int(sys.argv[1]) if len(sys.argv) > 1 else 600
ITERS = int(sys.argv[2]) if len(sys.argv) > 2 else 16
WORDS = 128 * 1024 * 1024          # 512 MB
BYTES = 4 * WORDS
BLOCKS, THREADS = 80, 1024
PERIOD = 64 * 1024

cu = C.CDLL("nvcuda.dll")
for _n, _a in [("cuInit", [C.c_uint]), ("cuDeviceGet", [C.POINTER(C.c_int), C.c_int]),
               ("cuCtxCreate_v2", [C.POINTER(C.c_void_p), C.c_uint, C.c_int]),
               ("cuModuleLoadDataEx", [C.POINTER(C.c_void_p), C.c_char_p, C.c_uint, C.c_void_p, C.c_void_p]),
               ("cuModuleGetFunction", [C.POINTER(C.c_void_p), C.c_void_p, C.c_char_p]),
               ("cuMemAlloc_v2", [C.POINTER(C.c_uint64), C.c_size_t]),
               ("cuMemAllocHost_v2", [C.POINTER(C.c_void_p), C.c_size_t]),
               ("cuMemcpyHtoD_v2", [C.c_uint64, C.c_void_p, C.c_size_t]),
               ("cuMemcpyDtoH_v2", [C.c_void_p, C.c_uint64, C.c_size_t]),
               ("cuLaunchKernel", [C.c_void_p] + [C.c_uint] * 7 +
                [C.c_void_p, C.POINTER(C.c_void_p), C.POINTER(C.c_void_p)]),
               ("cuEventCreate", [C.POINTER(C.c_void_p), C.c_uint]),
               ("cuEventRecord", [C.c_void_p, C.c_void_p]),
               ("cuEventSynchronize", [C.c_void_p]),
               ("cuEventElapsedTime", [C.POINTER(C.c_float), C.c_void_p, C.c_void_p]),
               ("cuCtxSynchronize", [])]:
    _f = getattr(cu, _n)
    _f.argtypes = _a
    _f.restype = C.c_int

# 64 KB LCG pattern, repeated to 512 MB
seed = 0x12345678
pat = bytearray(PERIOD)
x = seed
for i in range(PERIOD):
    x = (1103515245 * x + 12345) & 0xFFFFFFFF
    pat[i] = (x >> 16) & 0xFF
host_src = (C.c_char * BYTES).from_buffer_copy(bytes(pat) * (BYTES // PERIOD))
host_dst = (C.c_char * BYTES)()

assert cu.cuInit(0) == 0
dev = C.c_int()
assert cu.cuDeviceGet(C.byref(dev), 0) == 0
ctx = C.c_void_p()
assert cu.cuCtxCreate_v2(C.byref(ctx), 0, dev.value) == 0
mod = C.c_void_p()
rc = cu.cuModuleLoadDataEx(C.byref(mod), open(os.path.join(D, 'bw.ptx'), 'rb').read(),
                           0, None, None)
assert rc == 0, "module load rc=%d" % rc
fn = C.c_void_p()
assert cu.cuModuleGetFunction(C.byref(fn), mod, b'bw') == 0
dbuf = C.c_uint64()
assert cu.cuMemAlloc_v2(C.byref(dbuf), BYTES) == 0
print("H2D 512 MB ...")
assert cu.cuMemcpyHtoD_v2(dbuf, C.addressof(host_src), BYTES) == 0

hout = C.c_void_p()
assert cu.cuMemAllocHost_v2(C.byref(hout), 16) == 0
ev0, ev1 = C.c_void_p(), C.c_void_p()
cu.cuEventCreate(C.byref(ev0), 0)
cu.cuEventCreate(C.byref(ev1), 0)
pb, pw, pi, po = (C.c_uint64(dbuf.value), C.c_uint(WORDS), C.c_uint(ITERS),
                  C.c_uint64(hout.value))
params = (C.c_void_p * 4)(C.c_void_p(C.addressof(pb)), C.c_void_p(C.addressof(pw)),
                          C.c_void_p(C.addressof(pi)), C.c_void_p(C.addressof(po)))

t0 = time.time()
best = 0.0
for i in range(PASSES):
    cu.cuEventRecord(ev0, None)
    rc = cu.cuLaunchKernel(fn, BLOCKS, 1, 1, THREADS, 1, 1, 0, None, params, None)
    if rc != 0:
        print("launch rc=%d at pass %d" % (rc, i))
        break
    cu.cuEventRecord(ev1, None)
    cu.cuEventSynchronize(ev1)
    ms = C.c_float()
    cu.cuEventElapsedTime(C.byref(ms), ev0, ev1)
    if ms.value > 0:
        best = max(best, 4.0 * WORDS * ITERS / (ms.value * 1e-3) / 1e9)

print("stream done %d passes in %.1fs  best %.1f GB/s" % (PASSES, time.time() - t0, best))
assert cu.cuCtxSynchronize() == 0
print("D2H 512 MB ...")
assert cu.cuMemcpyDtoH_v2(C.addressof(host_dst), dbuf, BYTES) == 0

a = bytes(host_src)
b = bytes(host_dst)
if a == b:
    print("VERIFY OK  %d bytes identical" % BYTES)
else:
    diff = [i for i in range(0, BYTES, 4096) if a[i:i + 4096] != b[i:i + 4096]]
    print("VERIFY FAIL  %d differing 4K blocks, first at 0x%X" % (len(diff), diff[0] * 4096 if diff else 0))
