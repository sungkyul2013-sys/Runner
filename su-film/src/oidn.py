"""Direct call into the OpenImageDenoise library that ships with Blender."""
import ctypes as C, glob, os, numpy as np

_L = None
def lib():
    global _L
    if _L is None:
        import importlib.util as u; d = os.path.dirname(u.find_spec('bpy').origin) + '/lib'
        for n in ('tbb.so.12', 'tbb.so', 'OpenImageDenoise_core.so'):
            for f in glob.glob(f'{d}/lib{n}*')[:1]:
                try: C.CDLL(f, mode=C.RTLD_GLOBAL)
                except OSError: pass
        _L = C.CDLL((glob.glob(d + '/libOpenImageDenoise.so*') or glob.glob(d + '/libOpenImageDenoise*2*'))[0]); P = C.c_void_p; S = C.c_size_t
        for n, r, a in (('oidnNewDevice', P, [C.c_int]), ('oidnCommitDevice', None, [P]), ('oidnNewFilter', P, [P, C.c_char_p]), ('oidnSetSharedFilterImage', None, [P, C.c_char_p, P, C.c_int, S, S, S, S, S]), ('oidnSetFilterBool', None, [P, C.c_char_p, C.c_bool]), ('oidnCommitFilter', None, [P]), ('oidnExecuteFilter', None, [P]), ('oidnGetDeviceError', C.c_int, [P, C.POINTER(C.c_char_p)]), ('oidnReleaseFilter', None, [P]), ('oidnReleaseDevice', None, [P])): f = getattr(_L, n); f.restype, f.argtypes = r, a
    return _L


def run(rgb, alb=None, nrm=None, clean=True):
    L = lib(); d = L.oidnNewDevice(1); L.oidnCommitDevice(d); h, w = rgb.shape[:2]
    def filt(col, aux, hdr, pre=False):
        im = {k: np.ascontiguousarray(v, np.float32) for k, v in aux.items() if v is not None}; im['color' if col is not None else list(im)[0]] = np.ascontiguousarray(col, np.float32) if col is not None else list(im.values())[0]; out = np.empty((h, w, 3), np.float32); f = L.oidnNewFilter(d, b'RT')
        for k, v in im.items(): L.oidnSetSharedFilterImage(f, k.encode(), v.ctypes.data, 3, w, h, 0, 0, 0)
        L.oidnSetSharedFilterImage(f, b'output', out.ctypes.data, 3, w, h, 0, 0, 0)
        if hdr: L.oidnSetFilterBool(f, b'hdr', True)
        if not pre and clean and alb is not None: L.oidnSetFilterBool(f, b'cleanAux', True)
        L.oidnCommitFilter(f); L.oidnExecuteFilter(f); m = C.c_char_p(); e = L.oidnGetDeviceError(d, C.byref(m)); L.oidnReleaseFilter(f)
        if e: raise RuntimeError(m.value)
        return out
    if alb is not None and clean: alb = filt(None, {'albedo': alb}, False, True); nrm = filt(None, {'normal': nrm}, False, True)
    o = filt(rgb, {'albedo': alb, 'normal': nrm}, True); L.oidnReleaseDevice(d); return o
