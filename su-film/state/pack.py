"""Keeps the results of long simulations small enough for the repository, and gives them back.
pack.py pack   <workspace> <folder>     workspace results -> packed files
pack.py unpack <folder> <workspace>     packed files -> the same paths in a workspace
Moving cloth and liquid are stored to a few hundredths of a millimetre (16 bits, differences from frame to frame); everything else keeps 32-bit floats."""
import sys, os, io, glob, json, lzma, numpy as np

FINE = ['work/uni3/E1_12.npz', 'work/uni3/A3_3.npz', 'work/uni2/faces5.npz', 'work/uni2/faces.npz', 'work/uni2/look.npz', 'work/uni2/ids.npz', 'work/uni2/cap3.npz', 'work/pair/V20.npz', 'work/bagpack/h1.npz', 'work/bags/*.npz', 'actors/son/base.npz', 'actors/build_soldier.npy', 'perf/fit_all.npz', 'work/plume/*.npz']
MOVE = ['work/man5/*.npz', 'work/man4/stand_0*.npz', 'work/man4/rise_70*.npz']
STEP = .02      # speeds of the liquid are kept to this step; its particles change places in the list from frame to frame, so they cannot be measured from the positions
FLUID = ['work/blood/D1/*.npz', 'work/blood/I1/*.npz', 'work/blood/F1/*.npz']


def shuffle(a): b = np.ascontiguousarray(a).view(np.uint8).reshape(-1, a.dtype.itemsize); return b.T.tobytes()
def unshuffle(b, dt, shape): dt = np.dtype(dt); return np.frombuffer(b, np.uint8).reshape(dt.itemsize, -1).T.copy().view(dt).reshape(shape)


def write(path, arrays, fine):
    """arrays: name -> numpy array. One file: a header (JSON) and the planes of bytes, squeezed with xz."""
    head, body = [], []
    for k, v in arrays.items():
        v = np.asarray(v)
        if v.dtype.kind in 'UO': head.append(dict(k=k, kind='text', v=v.tolist())); continue
        if v.dtype == np.float64: v = v.astype(np.float32)
        if not fine and v.dtype == np.float32 and v.ndim == 3 and v.shape[-1] == 3 and v.shape[1] > 100:
            lo, hi = v.min((0, 1)), v.max((0, 1)); st = np.maximum((hi - lo) / 65535., 1e-12); q = np.round((v - lo) / st).astype(np.uint16); d = q.copy(); d[1:] = q[1:] - q[:-1]; b = shuffle(np.moveaxis(d, -1, 0)); head.append(dict(k=k, kind='move', shape=list(v.shape), lo=[float(x) for x in lo], st=[float(x) for x in st], n=len(b)))
        else: b = shuffle(v) if v.size else b''; head.append(dict(k=k, kind='raw', dt=v.dtype.str, shape=list(v.shape), n=len(b)))
        body.append(b)
    h = json.dumps(head).encode(); os.makedirs(os.path.dirname(path), exist_ok=True)
    with lzma.open(path, 'wb', preset=6) as f: f.write(len(h).to_bytes(8, 'little')); f.write(h); [f.write(b) for b in body]


def read(path):
    with lzma.open(path, 'rb') as f:
        n = int.from_bytes(f.read(8), 'little'); head = json.loads(f.read(n)); out = {}
        for e in head:
            if e['kind'] == 'text': out[e['k']] = np.array(e['v'])
            elif e['kind'] == 'raw': out[e['k']] = unshuffle(f.read(e['n']), e['dt'], e['shape']) if np.prod(e['shape'], dtype=int) else np.zeros(e['shape'], e['dt'])
            else: F, N, _ = e['shape']; d = unshuffle(f.read(e['n']), '<u2', (3, F, N)); q = np.cumsum(d, 1, dtype=np.uint16); out[e['k']] = (np.moveaxis(q, 0, -1).astype(np.float64) * np.array(e['st']) + np.array(e['lo'])).astype(np.float32)
    return out


def load(p):
    if p.endswith('.npy'): return {'array': np.load(p)}
    d = np.load(p, allow_pickle=True); return {k: d[k] for k in d.files}


def pack(ws, out, only=None):
    for pats, fine in ((FINE, True), (MOVE, False)):
        for pat in pats:
            for p in sorted(glob.glob(os.path.join(ws, pat))):
                r = os.path.relpath(p, ws)
                if only and only not in r: continue
                if not os.path.exists(f'{out}/{r}.xz'): write(f'{out}/{r}.xz', load(p), fine); print(r, round(os.path.getsize(p) / 1e6, 1), '->', round(os.path.getsize(f'{out}/{r}.xz') / 1e6, 2), 'MB', flush=True)
    for pat in FLUID:                                               # one file per run: positions of the particles, frame by frame
        L = sorted(p for p in glob.glob(os.path.join(ws, pat)) if os.path.basename(p)[:3].isdigit())
        if not L or (only and only not in pat): continue
        r = os.path.relpath(os.path.dirname(L[0]), ws); D = [np.load(p) for p in L]; f = f'{out}/{r}.fluid.xz'
        if os.path.exists(f): continue
        write(f, dict(X=np.stack([d['X'] for d in D]), speed=np.round(np.stack([d['V'] for d in D]).astype(np.float32) / STEP).clip(-32000, 32000).astype(np.int16), d=np.array([float(d['d']) for d in D]), t=np.array([float(d['t']) for d in D]), names=np.array([os.path.basename(p) for p in L])), False); print(r, len(L), 'frames', round(sum(map(os.path.getsize, L)) / 1e6, 1), '->', round(os.path.getsize(f) / 1e6, 2), 'MB', flush=True)


def unpack(src, ws):
    for p in sorted(glob.glob(os.path.join(src, '**', '*.xz'), recursive=True)):
        r = os.path.relpath(p, src)[:-3]; d = read(p); q = os.path.join(ws, r)
        if r.endswith('.fluid'):
            q = q[:-6]; os.makedirs(q, exist_ok=True); V = d['speed'].astype(np.float32) * STEP
            for i, n in enumerate(d['names']): np.savez(os.path.join(q, str(n)), X=d['X'][i], V=V[i].astype(np.float16), d=np.float64(d['d'][i]), t=np.float64(d['t'][i]))
            if os.path.basename(q) == 'I1': np.savez(os.path.join(q, 'last.npz'), **dict(np.load(os.path.join(q, str(d['names'][-1])))))
        else: os.makedirs(os.path.dirname(q), exist_ok=True); np.save(q, d['array']) if r.endswith('.npy') else np.savez_compressed(q, **d)
        print(r, flush=True)


if __name__ == '__main__': (pack if sys.argv[1] == 'pack' else unpack)(sys.argv[2], sys.argv[3], *sys.argv[4:])
