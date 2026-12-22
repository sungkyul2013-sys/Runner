"""Airport ground plans as pictures: 1 runway strip, taxiway or shoulder, 2 apron"""
import json, base64, zlib, numpy as np, cv2
def masks(path, s=2.):
    for a in json.load(open(path)):
        un = lambda t, d: np.frombuffer(zlib.decompress(base64.b64decode(a[t]), -15), d); v = un('v', '<i2').reshape(2, -1).T*.1+np.array(a['o']); i = un('i', '<u2' if a['nv'] < 65536 else '<u4').reshape(-1, 3); k = un('k', 'u1'); x0, z0 = v.min(0)-200; W, H = ((v.max(0)+200-[x0, z0])/s).astype(int); M = np.zeros((H, W), np.uint8); T = lambda p: np.round((np.asarray(p)-[x0, z0])/s*16).astype(np.int32)
        for t in i: cv2.fillPoly(M, [T(v[t])], 2 if k[t[0]] == 2 else 1, 8, 4)
        for r in a['run']:
            p, q = np.array(r['a']), np.array(r['b']); d = (q-p)/np.hypot(*(q-p)); n = np.array([-d[1], d[0]])*(r['w']/2+55); cv2.fillPoly(M, [T([p-d*60-n, q+d*60-n, q+d*60+n, p-d*60+n])], 1, 8, 4)
        yield x0, z0, s, M
