"""Reads the finished near tiles back into one height grid (32 m) and one water-distance grid (16 m): what the game itself will see."""
import sys, json, base64, struct, zlib, glob, os, numpy as np
from world import SRC
HALF = 131072; X0, Z0, NX, NZ = -HALF+7*8192, -HALF+12*8192, 18*256, 11*256   # cells ci 7..24, cj 12..22
def decode(path):
    a = base64.b64decode(json.load(open(path))); nh, nz, _ = struct.unpack('<III', a[:12]); head = json.loads(a[12:12+nh])['t']; num = np.frombuffer(zlib.decompress(a[12+nh:12+nh+nz], -15), np.uint8); o = 0
    for l, i, j, _, _ in head:
        hi = num[o:o+4096].astype(np.int32); lo = num[o+4096:o+8192]; z = (hi << 8) | lo; d = (z >> 1) ^ -(z & 1); d = ((d+32768) & 65535)-32768; h = np.cumsum(np.cumsum(d.reshape(64, 64), 0), 1)/8; o += 8192
        m = num[o:o+49152].reshape(3, 128, 128).astype(np.int64); o += 49152; r = m.copy(); r[:, :, 0] = np.cumsum(m[:, :, 0], 1); r = np.cumsum(r, 2) & 255
        yield l, i, j, h.astype(np.float32), r.astype(np.uint8)
def main(out):
    H = np.zeros((NZ, NX), np.float32); W = np.full((NZ*2, NX*2), -96, np.float32); T = np.zeros((NZ*2, NX*2), np.uint8); G = np.full((NZ*2, NX*2), 76, np.uint8)
    for f in glob.glob(f'{out}/n_*.json'):
        for l, i, j, h, m in decode(f):
            if l: continue
            a, b = i*64-(X0+HALF)//32, j*64-(Z0+HALF)//32
            H[b:b+64, a:a+64] = h; W[2*b:2*b+128, 2*a:2*a+128] = (m[0].astype(np.float32)-128)*.75; T[2*b:2*b+128, 2*a:2*a+128] = m[1]; G[2*b:2*b+128, 2*a:2*a+128] = m[2]
    np.savez(f'{SRC}/hgrid.npz', H=H, W=W, T=T, G=G); print('grid', H.shape, H.min(), H.max())
if __name__ == '__main__': main(sys.argv[1])
