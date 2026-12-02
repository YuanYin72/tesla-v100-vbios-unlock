# ---------------------------------------------------------------------------
# 用途: 更密的 FFMA 负载（每 launch 更长，逼近 TimeSpy 温度）
# 动哪个字段/寄存器: 无（纯 CUDA 计算）
# 输入: [秒] [pi]
# 回退: 只读，无副作用
# 对应 docs: docs/09-verification.md
# 来源: 本项目实测清洗自 V1 研究脚本（已去除本地绝对路径/设备号/敏感信息）
# ---------------------------------------------------------------------------
# -*- coding: utf-8 -*-
"""Denser FFMA load (longer kernel per launch) to reach TimeSpy-like temps.

Same kernel/correctness check as _ffma.py; pi (inner iterations) is tunable so
each launch runs long enough that sync gaps stop dominating power.

    py -I _ffma2.py [seconds] [pi]
"""
import ctypes as C
import os
import subprocess
import sys
import time

D = os.path.dirname(os.path.abspath(__file__))
secs = float(sys.argv[1]) if len(sys.argv) > 1 else 180.0
pi_n = int(sys.argv[2]) if len(sys.argv) > 2 else 2000000

cu = C.CDLL('nvcuda.dll')


def bind(name, args):
    f = getattr(cu, name)
    f.argtypes = args
    f.restype = C.c_int
    return f


init = bind('cuInit', [C.c_uint])
dev_get = bind('cuDeviceGet', [C.POINTER(C.c_int), C.c_int])
ctx_ret = bind('cuCtxCreate_v2', [C.POINTER(C.c_void_p), C.c_uint, C.c_int])
ctx_set = bind('cuCtxSetCurrent', [C.c_void_p])
mod_load = bind('cuModuleLoadDataEx', [C.POINTER(C.c_void_p), C.c_char_p, C.c_uint,
                                       C.c_void_p, C.c_void_p])
mod_fn = bind('cuModuleGetFunction', [C.POINTER(C.c_void_p), C.c_void_p, C.c_char_p])
cu.cuMemAlloc_v2.argtypes = [C.POINTER(C.c_uint64), C.c_size_t]
cu.cuMemAlloc_v2.restype = C.c_int
cu.cuMemcpyDtoH_v2.argtypes = [C.c_void_p, C.c_uint64, C.c_size_t]
cu.cuMemcpyDtoH_v2.restype = C.c_int
launch = bind('cuLaunchKernel', [C.c_void_p] + [C.c_uint] * 7 +
              [C.c_void_p, C.POINTER(C.c_void_p), C.c_void_p])
ctx_sync = bind('cuCtxSynchronize', [])

assert init(0) == 0, 'cuInit failed'
dev = C.c_int()
assert dev_get(C.byref(dev), 0) == 0, 'cuDeviceGet failed'
ctx = C.c_void_p()
_rc = ctx_ret(C.byref(ctx), 0, dev.value)
if _rc != 0:
    raise SystemExit('cuCtxCreate rc=%d' % _rc)
ctx_set(ctx)
mod = C.c_void_p()
_rc = mod_load(C.byref(mod), open(os.path.join(D, 'flops.ptx'), 'rb').read(), 0, None, None)
if _rc != 0:
    raise SystemExit('cuModuleLoadDataEx rc=%d' % _rc)
fn = C.c_void_p()
assert mod_fn(C.byref(fn), mod, b'flops') == 0, 'cuModuleGetFunction failed'
out = C.c_uint64()
assert cu.cuMemAlloc_v2(C.byref(out), 4) == 0, 'cuMemAlloc failed'
po = C.c_uint64(out.value)
pi = C.c_uint(pi_n)
params = (C.c_void_p * 2)(C.c_void_p(C.addressof(po)), C.c_void_p(C.addressof(pi)))


def clocks():
    try:
        return subprocess.run(
            ['nvidia-smi', '--query-gpu=clocks.sm,clocks.mem,power.draw,temperature.gpu',
             '--format=csv,noheader'], capture_output=True, text=True, timeout=10
        ).stdout.strip()
    except Exception as e:                       # noqa: BLE001
        return 'smi err %s' % e


def result():
    b = C.c_float()
    cu.cuMemcpyDtoH_v2(C.byref(b), po, 4)
    return b.value


print('%6s %s' % ('t', 'smi (sm, mem, power, temp) | result'))
t0 = time.time()
k = 0
bad = 0
while time.time() - t0 < secs:
    for _ in range(8):
        launch(fn, 80, 1, 1, 1024, 1, 1, 0, None, params, None)
    ctx_sync()
    k += 8
    r = result()
    if r != 8.0:
        bad += 1
    print('%6.1f %s | %.3f' % (time.time() - t0, clocks(), r))
    if bad:
        print('BAD RESULT - aborting')
        break
print('launches=%d bad=%d' % (k, bad))
