# ---------------------------------------------------------------------------
# 用途: NVAPI 只读采样当前轨压（rail µV）
# 动哪个字段/寄存器: 只读（NVAPI 0x465F9BCF，读 rail）
# 输入: [秒数，默认 8]
# 回退: 只读，无副作用
# 对应 docs: docs/05-voltage-rail.md
# 来源: 本项目实测清洗自 V1 研究脚本（已去除本地绝对路径/设备号/敏感信息）
# ---------------------------------------------------------------------------
import ctypes as C, os, struct, subprocess, sys, time
sys.path.insert(0, r'.')
P = r'.'
SECS = float(sys.argv[1]) if len(sys.argv) > 1 else 8.0

nv = C.WinDLL('nvapi64.dll')
nv.nvapi_QueryInterface.restype = C.c_void_p
nv.nvapi_QueryInterface.argtypes = [C.c_uint]
qi = nv.nvapi_QueryInterface
C.WINFUNCTYPE(C.c_int)(qi(0x0150E828))()
enum = C.WINFUNCTYPE(C.c_int, C.POINTER(C.c_void_p), C.POINTER(C.c_uint))(qi(0xE5AC921F))
h = (C.c_void_p * 64)(); n = C.c_uint(64); enum(h, C.byref(n))
getv = C.WINFUNCTYPE(C.c_int, C.c_void_p, C.c_void_p)(qi(0x465F9BCF))
vb = (C.c_ubyte * 4096)()

def rail():
    struct.pack_into('<I', vb, 0, (1 << 16) | 76)
    rc = getv(h[0], C.byref(vb))
    return struct.unpack_from('<I', bytes(vb), 40)[0], rc

def smclk():
    try:
        out = subprocess.run(['nvidia-smi','--query-gpu=clocks.sm,power.draw','--format=csv,noheader,nounits'],
                             capture_output=True, text=True, timeout=3).stdout.strip()
        return out
    except Exception:
        return '?'

v, rc = rail()
print('idle rail_uV=%d rc=%d smi=%s' % (v, rc, smclk()))

cu = C.CDLL('nvcuda.dll')
for name, args, res in [
    ('cuInit',[C.c_uint],C.c_int), ('cuDeviceGet',[C.POINTER(C.c_int),C.c_int],C.c_int),
    ('cuDevicePrimaryCtxRetain',[C.POINTER(C.c_void_p),C.c_int],C.c_int),
    ('cuCtxSetCurrent',[C.c_void_p],C.c_int),
    ('cuModuleLoadDataEx',[C.POINTER(C.c_void_p),C.c_char_p,C.c_uint,C.c_void_p,C.c_void_p],C.c_int),
    ('cuModuleGetFunction',[C.POINTER(C.c_void_p),C.c_void_p,C.c_char_p],C.c_int),
    ('cuMemAlloc_v2',[C.POINTER(C.c_uint64),C.c_size_t],C.c_int),
    ('cuLaunchKernel',[C.c_void_p,C.c_uint,C.c_uint,C.c_uint,C.c_uint,C.c_uint,C.c_uint,C.c_uint,C.c_void_p,C.POINTER(C.c_void_p),C.c_void_p],C.c_int),
]:
    fn = getattr(cu,name); fn.argtypes=args; fn.restype=res
dev = C.c_int(); assert cu.cuInit(0)==0 and cu.cuDeviceGet(C.byref(dev),0)==0
ctx = C.c_void_p(); assert cu.cuDevicePrimaryCtxRetain(C.byref(ctx),dev.value)==0
assert cu.cuCtxSetCurrent(ctx)==0
mod = C.c_void_p()
assert cu.cuModuleLoadDataEx(C.byref(mod), open(os.path.join(P,'burn.ptx'),'rb').read(),0,None,None)==0
fn = C.c_void_p(); assert cu.cuModuleGetFunction(C.byref(fn),mod,b'burn')==0
dout = C.c_uint64(); assert cu.cuMemAlloc_v2(C.byref(dout),4)==0
a = (C.c_uint64*2)(); a[0]=dout.value; a[1]=400000
base = C.addressof(a); params = (C.c_void_p*2)(C.c_void_p(base), C.c_void_p(base+8))
print('  t  rail_uV  smi')
t0=time.time(); nxt=0.0
while time.time()-t0 < SECS:
    cu.cuLaunchKernel(fn,1024,1,1,256,1,1,0,None,params,None)
    now=time.time()-t0
    if now>=nxt:
        v,rc=rail(); print('%5.1f  %8d  %s' % (now, v, smclk())); nxt=now+1.0
print('done rc=%d' % rc)