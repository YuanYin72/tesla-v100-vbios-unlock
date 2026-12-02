# ---------------------------------------------------------------------------
# 用途: 算力/频率验收压测件（配套 bench.ptx）
# 动哪个字段/寄存器: 无（CUDA 计算）
# 输入: 见脚本用法
# 回退: 只读，无副作用
# 对应 docs: docs/09-verification.md
# 来源: 本项目实测清洗自 V1 研究脚本（已去除本地绝对路径/设备号/敏感信息）
# ---------------------------------------------------------------------------
import ctypes as C, time, sys, os
C.cdll.LoadLibrary('nvcuda.dll')
cu = C.WinDLL('nvcuda.dll')

def ck(r, m):
    if r != 0:
        raise RuntimeError(f'{m} -> {r}')

ck(cu.cuInit(0), 'init')
dev = C.c_int(); ck(cu.cuDeviceGet(C.byref(dev), 0), 'dev')
ctx = C.c_void_p(); ck(cu.cuCtxCreate_v2(C.byref(ctx), 0, dev), 'ctx')

ptx = open('bench.ptx', 'rb').read()
mod = C.c_void_p()
ck(cu.cuModuleLoadDataEx(C.byref(mod), C.c_char_p(ptx), 0, None, None), 'load')
fn = C.c_void_p(); ck(cu.cuModuleGetFunction(C.byref(fn), mod, b'burn'), 'fn')

dout = C.c_void_p(); ck(cu.cuMemAlloc_v2(C.byref(dout), 4), 'alloc')

ITERS = 200000
BLOCKS = 132*4      # 132 SMs x 4 blocks
THREADS = 256
ARGS = (C.c_uint64 * 2)()
ARGS[0] = dout.value
ARGS[1] = ITERS
base = C.addressof(ARGS)
params = (C.c_void_p * 2)(C.c_void_p(base), C.c_void_p(base + 8))

# warm-up
cu.cuLaunchKernel(fn, BLOCKS, 1, 1, THREADS, 1, 1, 0, C.c_void_p(0), params, None)
ck(cu.cuCtxSynchronize(), 'warmup sync')

t0 = time.time()
N = int(sys.argv[1]) if len(sys.argv) > 1 else 20
for _ in range(N):
    cu.cuLaunchKernel(fn, BLOCKS, 1, 1, THREADS, 1, 1, 0, C.c_void_p(0), params, None)
ck(cu.cuCtxSynchronize(), 'sync')
dt = time.time() - t0

flops = N * BLOCKS * THREADS * ITERS * 30 * 2
print(f'elapsed   : {dt:.3f} s')
print(f'GFLOPS    : {flops/dt/1e9:.2f}')
print(f'per-SM MHz-equiv = GFLOPS / (132 SM * 256 thr * 2) * 1000 = ...')
# FP32 FMA per SM per clock on GV100 = 64 (2 per core x 32 cores... actually 64 FMA/SM/clk)
per_sm_fma = 64
est_mhz = (flops/dt) / (132 * per_sm_fma) / 1e6
print(f'estimated SM clock (FLOPS model) : {est_mhz:.0f} MHz')
