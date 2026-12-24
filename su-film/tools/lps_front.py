import sys, json, struct, numpy as np, cv2; sys.path.insert(0, '/tmp/claude-0/s/673020358756/scratchpad/scripts'); import meshpic
S = '/tmp/claude-0/s/673020358756/scratchpad/'; A = S + 'assets/lps/'
def load():
    d = open(A + 'LeePerrySmith.glb', 'rb').read(); n = struct.unpack('<I', d[12:16])[0]; j = json.loads(d[20:20 + n]); b = d[20 + n + 8:]; pr = j['meshes'][0]['primitives'][0]
    def acc(i):
        a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; t = {5126: np.float32, 5123: np.uint16, 5125: np.uint32}[a['componentType']]; c = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]; o = v.get('byteOffset', 0) + a.get('byteOffset', 0); st = v.get('byteStride', 0) or c * np.dtype(t).itemsize; return np.stack([np.frombuffer(b, t, c, o + k * st) for k in range(a['count'])]) if st != c * np.dtype(t).itemsize else np.frombuffer(b, t, c * a['count'], o).reshape(-1, c)
    V, T, F = acc(pr['attributes']['POSITION']).astype(float), acc(pr['attributes']['TEXCOORD_0']).astype(float), acc(pr['indices']).reshape(-1, 3).astype(int); return V, T, F, j
if __name__ == '__main__':
    V, T, F, j = load(); print(V.shape, len(F), V.min(0).round(2), V.max(0).round(2), j.get('nodes')); k = 235. / (V[:, 1].max() - V[:, 1].min()) * 1.35; W = (V - (V.min(0) + V.max(0)) / 2) * k; print('scale to mm (guess)', k)
    tex = cv2.imread(A + 'Map-COL.jpg').astype(np.float32); P, c, f, r = meshpic.dense(W, F, T, F, tex, .35); im, zb, ix = meshpic.splat(P, c, (900, 1100), 3.2, (0, 0)); im = cv2.medianBlur(np.clip(im, 0, 255).astype(np.uint8), 3); cv2.imwrite(S + 'work/ava/front_LPS.png', im); np.savez(S + 'work/ava/front_LPS.npz', zb=zb, scale=3.2, centre=[0, 0], size=[900, 1100], k=k, off=(V.min(0) + V.max(0)) / 2); cv2.imwrite(S + 'renders/check/lpsf.jpg', cv2.resize(im, None, fx=.6, fy=.6, interpolation=cv2.INTER_AREA))
