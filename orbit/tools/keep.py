"""Keeps the work resumable: packs the large source arrays (satellite pictures, heights, land cover, roads, buildings) small enough for the repository, and rebuilds the whole working folder from it.
  python3 orbit/tools/keep.py save WORK          WORK/src -> orbit/source   (about 4 minutes on 4 cores)
  python3 orbit/tools/keep.py check WORK         compares what is stored with WORK/src
  python3 orbit/tools/keep.py load WORK          orbit/source, orbit/data, orbit/tools/dev -> WORK (src, out2, test scripts, sounds), then prints the next steps
Heights are kept to 5 cm, coordinates to 1 mm, satellite pictures as WebP (3 to 5 % per value); everything else is exact."""
import sys, os, json, lzma, glob, re, shutil, time
import numpy as np
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__)); ORB = os.path.dirname(HERE); BOX = ORB+'/source'; PART = 45_000_000; NAN = -(1 << 40)
OLD = '/tmp/claude-0/-home-user-Runner/2fda49e3-f685-5feb-9761-a14bd043c267/scratchpad/n'; PIECES = ['bay', 'fuji', 'seoul', 'oshima', 'baywide', 'fujiwide', 'seoulwide']

def small(a):
    lo, hi = (int(a.min()), int(a.max())) if a.size else (0, 0)
    for t in (np.int8, np.int16, np.int32, np.int64):
        if np.iinfo(t).min <= lo and hi <= np.iinfo(t).max: return a.astype(t)
def squeeze(a, lv=6):  # bytes of equal weight together, then xz
    b = a.reshape(-1).view(np.uint8).reshape(-1, a.itemsize).T.tobytes(); return lzma.compress(b, preset=lv)
def swell(b, dt, n): dt = np.dtype(dt); return np.zeros(0, dt) if n == 0 else np.frombuffer(np.frombuffer(lzma.decompress(b), np.uint8).reshape(dt.itemsize, n).T.tobytes(), dt)

def enc_grid(q):  # whole numbers on a grid: what the left and the upper neighbour do not foretell
    d = q.astype(np.int32); d[:, 1:] -= q[:, :-1]; e = d.copy(); e[1:] -= d[:-1]; e = small(e); return dict(k='grid', t=str(e.dtype), s=list(q.shape)), squeeze(e)
def dec_grid(m, b): e = swell(b, m['t'], m['s'][0]*m['s'][1]).reshape(m['s']).astype(np.int32); return np.cumsum(np.cumsum(e, 0, dtype=np.int32), 1, dtype=np.int32)
def enc_cols(a, sc):  # a table column by column: differences between neighbours
    A = a.reshape(len(a), int(np.prod(a.shape[1:]))) if a.ndim else a.reshape(1, 1); out, ms = [], []
    for c in range(A.shape[1]):
        x = A[:, c]; s = sc[c] if isinstance(sc, (list, tuple)) else sc
        if x.dtype.kind == 'f': q = np.where(np.isnan(x), NAN, np.round(np.nan_to_num(x)*s)).astype(np.int64)
        else: q = x.astype(np.int64); s = 0
        d = small(np.diff(q, prepend=0)); b = squeeze(d); out.append(b); ms.append([str(d.dtype), len(b), s])
    return dict(k='cols', t=str(a.dtype), s=list(a.shape), c=ms), b''.join(out)
def dec_cols(m, b):
    n = m['s'][0] if m['s'] else 1; A = []; o = 0
    for t, z, s in m['c']:
        q = np.cumsum(swell(b[o:o+z], t, n).astype(np.int64)); o += z; A.append(np.where(q == NAN, np.nan, q/s) if s else q)
    return (np.stack(A, 1) if A else np.zeros((n, 0))).astype(m['t']).reshape(m['s'])
def enc_raw(a): return dict(k='raw', t=str(a.dtype), s=list(a.shape)), lzma.compress(a.tobytes(), preset=4)
def dec_raw(m, b): return np.frombuffer(lzma.decompress(b), m['t']).reshape(m['s'])
K0 = 200.; K1 = np.log1p(1e4/K0)/255  # satellite values 0..10000 on a logarithmic scale of 255 steps
def enc_s2(a):
    import cv2
    t = np.round(np.log1p(np.minimum(np.arange(65536), 10000)/K0)/K1).astype(np.uint8); im = np.stack([t[a[c]] for c in (2, 1, 0)], -1); ok, b = cv2.imencode('.webp', im, [cv2.IMWRITE_WEBP_QUALITY, 90]); assert ok
    return dict(k='s2', t='uint16', s=list(a.shape)), b.tobytes()
def dec_s2(m, b):
    import cv2
    im = cv2.imdecode(np.frombuffer(b, np.uint8), cv2.IMREAD_COLOR); t = np.round(np.expm1(np.arange(256)*K1)*K0).astype(np.uint16); return np.stack([t[im[..., c]] for c in (2, 1, 0)])
DEC = dict(grid=dec_grid, cols=dec_cols, raw=dec_raw, s2=dec_s2)

def jobs(src):
    J = []
    for p in PIECES:
        for k in ('s2', 'lc', 'dem', 'cut'): J.append((f'{k}_{p}', k, p))
    J += [('hgrid.'+k, 'hgrid', k) for k in 'HWTG'] + [('net.'+k, 'npz', 'net') for k in ('co', 'off', 'vid', 'h', 'g', 'A', 'deg', 'nn', 'mouths')] + [('aside.M', 'npz', 'aside')]
    J += [(f'road_{p}.{k}', 'npz', 'road_'+p) for p in PIECES[:3] for k in 'EV']
    for f in sorted(glob.glob(src+'/bx_*.npz')): n = os.path.basename(f)[:-4]; J += [(f'{n}.{k}', 'npz', n) for k in 'RPO']
    return J
def grab(src, j):
    name, k, p = j
    if k in ('s2', 'lc'): return np.load(f'{src}/{k}_{p}.npy', mmap_mode='r')
    if k == 'dem': return np.load(f'{src}/dem_{p}.npy')[0]
    if k == 'cut': return np.load(f'{src}/dem_{p}.npy')[0], np.load(f'{src}/dtm_{p}.npy')[0]
    return np.load(f'{src}/{"hgrid" if k == "hgrid" else p}.npz')[name.split('.')[1]]
R5 = lambda a: np.round(a.astype(np.float64)*20).astype(np.int32)
def pack(a):
    src, j = a; name, k, p = j; t0 = time.time(); x = grab(src, j)
    if k == 's2': m, b = enc_s2(x)
    elif k == 'lc': m, b = enc_raw(np.asarray(x))
    elif k == 'dem': m, b = enc_grid(R5(x))
    elif k == 'cut': m, b = enc_grid(R5(x[0])-R5(x[1]))
    elif k == 'hgrid': m, b = (enc_grid(np.round(x.astype(np.float64)*100).astype(np.int32)) if x.dtype.kind == 'f' else enc_raw(x))
    else: m, b = enc_cols(x, [1000, 1000, 1000, 1000, 100000]+[1000]*6 if name.endswith('.R') else 1000)
    parts = []
    for i in range(0, max(1, len(b)), PART): f = f'{name}.{i//PART}'; open(f'{BOX}/{f}', 'wb').write(b[i:i+PART]); parts.append(f)
    print(f'{name:16s} {len(b)/1e6:7.1f} MB  {time.time()-t0:4.0f}s', flush=True); return name, dict(m, parts=parts)
def fetch(ix, name): m = ix[name]; return DEC[m['k']](m, b''.join(open(f'{BOX}/{f}', 'rb').read() for f in m['parts']))

def rebuild(a):
    ix, src, f = a; F = np.float32
    if f.startswith('s2_') or f.startswith('lc_'): np.save(f'{src}/{f}.npy', fetch(ix, f))
    elif f.startswith('dem_'):
        p = f[4:]; d = fetch(ix, f); g = d-fetch(ix, 'cut_'+p); np.save(f'{src}/{f}.npy', (d/20).astype(F)[None]); np.save(f'{src}/dtm_{p}.npy', (g/20).astype(F)[None]); np.save(f'{src}/bh_{p}.npy', (np.clip(d-g, 0, None)/20).astype(F)[None])
    else: q = {n.split('.')[1]: fetch(ix, n) for n in ix if n.split('.')[0] == f}; q = {k: (v/100).astype(F) if f == 'hgrid' and k in 'HW' else v for k, v in q.items()}; np.savez(f'{src}/{f}.npz', **q)
    print(f, flush=True)
def differ(a):
    src, ix, j = a; name, k, p = j; x, y = grab(src, j), fetch(ix, name)
    if k == 's2': x = np.asarray(x[:, ::5, ::5], float); y = y[:, ::5, ::5].astype(float); e = np.abs(x-y)/(200+np.minimum(x, 1e4)); return name, f'mean {e.mean()*100:.2f} %'
    if k == 'dem': y = y/20
    elif k == 'cut': y = y/20; x = x[0].astype(float)-x[1]
    elif k == 'hgrid' and x.dtype.kind == 'f': y = y/100
    x = np.asarray(x); return name, f'max {np.nanmax(np.abs(x.astype(float)-y.astype(float))) if x.size else 0:.4f}' + ('' if x.shape == y.shape else ' SHAPE DIFFERS')

def load(work):
    os.makedirs(work+'/src', exist_ok=True); os.makedirs(work+'/out2', exist_ok=True); ix = json.load(open(BOX+'/index.json'))
    names = sorted({n.split('.')[0] for n in ix if not n.startswith('cut_')})
    with Pool(3) as P: P.map(rebuild, [(ix, work+'/src', n) for n in names], chunksize=1)
    np.load(work+'/src/hgrid.npz')['H'].tofile(work+'/hgrid.bin')  # for the tests that run without a browser
    for f in glob.glob(BOX+'/plain/*'): shutil.copy(f, work+('/out2/' if f.endswith('.idx') or os.path.basename(f).startswith('v_') else '/src/')+os.path.basename(f))
    for f in glob.glob(ORB+'/data/*')+glob.glob(ORB+'/assets/pictures/earth/*.webp'):
        n = os.path.basename(f); shutil.copy(f, f'{work}/out2/{n}')
        if re.match(r'c_\d+_\d+\.json$', n):  # the tools keep roads and buildings of a cell apart
            r, b = json.load(open(f))
            for k, t in (('r_', r), ('b_', b)):
                if t: open(f'{work}/out2/{k}{n[2:]}', 'w').write('"'+t+'"')
    for top, _, fs in os.walk(HERE+'/dev'):
        d = work+top[len(HERE+'/dev'):]; os.makedirs(d, exist_ok=True)
        for f in fs:
            if f.endswith('.pyc'): continue
            t = open(f'{top}/{f}', errors='surrogateescape').read(); t = re.sub(re.escape(OLD[:-2])+r'(/n\b)?', lambda m: work if m.group(1) else os.path.dirname(work), t); q = f'{d}/{f}'; open(q, 'w', errors='surrogateescape').write(t); os.chmod(q, 0o755)
    os.makedirs(work+'/sk', exist_ok=True); os.makedirs(work+'/gen_out', exist_ok=True)
    for a, b in ((ORB+'/assets/models', work+'/sk/m'), (ORB+'/assets/own', work+'/own')):  # vehicle.mjs reads the models here
        if not os.path.lexists(b): os.symlink(a, b)
    from PIL import Image
    for f in glob.glob(ORB+'/assets/pictures/*.webp'): Image.open(f).save(f'{work}/gen_out/{os.path.basename(f)[:-5]}.png', compress_level=1)  # for photo.py and leaves.py
    if os.path.isdir(ORB+'/assets/sound'): shutil.copytree(ORB+'/assets/sound', work+'/sfx', dirs_exist_ok=True)
    print('\nready:', work, '\nnow: export ORBIT_SRC='+work+'/src   (the map tools read it)   and export VSRC='+work+'   (the model converter)\nsee orbit/HANDOVER.md for the servers, the tests and the upload')

if __name__ == '__main__':
    mode, work = sys.argv[1], os.path.abspath(sys.argv[2]); src = work+'/src'; os.makedirs(BOX+'/plain', exist_ok=True)
    if mode == 'save':
        ix, J = {}, jobs(src)
        with Pool(4) as P:
            for n, m in P.imap_unordered(pack, [(src, j) for j in J], chunksize=1): ix[n] = m
        json.dump(dict(sorted(ix.items())), open(BOX+'/index.json', 'w'), separators=(',', ':')); used = {f for m in ix.values() for f in m['parts']}
        for f in os.listdir(BOX):
            if re.search(r'\.\d+$', f) and f not in used: os.remove(f'{BOX}/{f}')
        for f in glob.glob(src+'/*.json')+glob.glob(src+'/*.txt')+[src+'/seam_ends.npy']+glob.glob(work+'/out2/*.idx')+[f for f in glob.glob(work+'/out2/v_*.json') if not os.path.exists(ORB+'/data/'+os.path.basename(f))]: shutil.copy(f, BOX+'/plain/')
        print('all', round(sum(os.path.getsize(f) for f in glob.glob(BOX+'/**', recursive=True) if os.path.isfile(f))/1e6), 'MB')
    elif mode == 'check':
        ix = json.load(open(BOX+'/index.json'))
        with Pool(3) as P:
            for n, t in P.imap_unordered(differ, [(src, ix, j) for j in jobs(src)]): print(n, t, flush=True)
    else: load(work)
