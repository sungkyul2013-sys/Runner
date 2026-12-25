"""net.npz -> r_ci_cj.json cell bundles + graph.json (main roads for GPS and the phone map). usage: roads_pack.py OUT"""
import sys, os, json, glob, time, struct, zlib, base64, numpy as np, numba as nb
from world import SRC
from roads import SPEC
HALF = 131072; T0 = time.time(); log = lambda *a: print(f'{time.time()-T0:5.0f}s', *a, flush=True)
@nb.njit(cache=True)
def dp(P, Y, tx, ty, keep):
    n = len(P); st = np.empty((n+2, 2), np.int64); sp = 0; keep[0] = True; keep[n-1] = True; st[0] = (0, n-1); sp = 1
    while sp > 0:
        sp -= 1; a, b = st[sp]
        if b-a < 2: continue
        dx = P[b, 0]-P[a, 0]; dz = P[b, 1]-P[a, 1]; L2 = dx*dx+dz*dz+1e-9; best = 0.; bi = -1
        for i in range(a+1, b):
            t = ((P[i, 0]-P[a, 0])*dx+(P[i, 1]-P[a, 1])*dz)/L2; t = min(max(t, 0.), 1.); ex = P[i, 0]-P[a, 0]-dx*t; ez = P[i, 1]-P[a, 1]-dz*t; e = max(np.sqrt(ex*ex+ez*ez)/tx, abs(Y[i]-Y[a]-(Y[b]-Y[a])*t)/ty)
            if e > best: best = e; bi = i
        if best > 1: keep[bi] = True; st[sp] = (a, bi); st[sp+1] = (bi, b); sp += 2
@nb.njit(cache=True)
def simplify(co, h, g, off, A, keep, hasy):
    for i in range(len(off)-1):
        a, b = off[i], off[i+1]; m = 0.
        for q in range(a, b): m = max(m, abs(h[q]-g[q]))
        hy = A[i, 0] <= 4 or A[i, 3] != 0 or m > .45; hasy[i] = hy; k = np.zeros(b-a, np.bool_)
        dp(co[a:b], h[a:b], .22 if A[i, 0] <= 4 else .5, .12 if hy else 1e9, k); keep[a:b] = k
PIECE = 480   # m, the longest piece of road a square owns
LSPEC = [(2, 1, 3.6, .95), (2, 1, 3.6, .8), (2, 1, 3.4, .65), (2, 1, 3.3, .6), (2, 1, 3.2, .5), None, None]   # ramps and slip roads: one lane each way
def half(c, one, link=False): a, b, w, s = (LSPEC[c] if link and c <= 4 else SPEC[c]); return (b if one else a)*w/2+s
def zz(a): a = np.asarray(a, np.int64); return ((a << 1) ^ (a >> 63)).astype(np.uint16)
def planes(a): a = np.asarray(a, np.uint16); return (a >> 8).astype(np.uint8).tobytes()+(a & 255).astype(np.uint8).tobytes()
def main(out):
    d = np.load(f'{SRC}/net.npz'); co, off, vid, h, g, A, nn = d['co'], d['off'], d['vid'], d['h'], d['g'], d['A'], int(d['nn']); fl = np.repeat(A[:, 3], np.diff(off)); h = np.where(fl == 0, np.clip(h, g-30, g+30), h)
    keep = np.zeros(len(co), bool); hasy = np.zeros(len(A), bool); simplify(co, h, g, off, A, keep, hasy)
    # a long straight road has two points only; without one to cut it at, a piece ran on for up to 2 km beyond the square it belongs to
    sg_ = np.hypot(*np.diff(co, axis=0).T); cs_ = np.concatenate([[0], np.cumsum(sg_)])
    for i in np.nonzero(cs_[off[1:]-1]-cs_[off[:-1]] > PIECE)[0]:
        s_ = cs_[off[i]:off[i+1]]-cs_[off[i]]; n_ = int(np.ceil(s_[-1]/PIECE)); keep[off[i]+np.argmin(np.abs(s_[:, None]-s_[-1]*np.arange(1, n_)/n_), axis=0)] = True
    log('kept', keep.sum(), 'of', len(co), 'with height', hasy.sum())
    ne = len(A); a, b = vid[off[:-1]], vid[off[1:]-1]; hw = np.array([half(c, o, l) for c, l, o in zip(A[:, 0], A[:, 1], A[:, 2])]); L = np.zeros(ne); seg = np.hypot(*np.diff(co, axis=0).T); cs = np.concatenate([[0], np.cumsum(seg)]); L = cs[off[1:]-1]-cs[off[:-1]]
    legs = np.zeros(nn, int); big = np.zeros(nn, int); mid = np.zeros(nn, int); mh = np.zeros(nn)
    for q in (a, b): np.add.at(legs, q, 1); np.add.at(big, q, (A[:, 0] <= 3) & (A[:, 0] > 0) & (A[:, 1] == 0)); np.add.at(mid, q, (A[:, 0] <= 4) & (A[:, 0] > 0) & (A[:, 1] == 0)); np.maximum.at(mh, q, hw)
    sig = (legs >= 3) & ((big >= 3) | ((big >= 2) & (mid >= 3))); zeb = sig | ((legs >= 3) & (mid >= 3))
    # widest *other* road at each end decides how much of the strip is junction
    top = np.zeros((nn, 2)); 
    for i in range(ne):
        for q in (a[i], b[i]):
            if hw[i] > top[q, 0]: top[q, 1] = top[q, 0]; top[q, 0] = hw[i]
            elif hw[i] > top[q, 1]: top[q, 1] = hw[i]
    log('nodes', nn, 'signals', sig.sum(), 'crossings', zeb.sum()); cells = {}
    P = np.round(co*4).astype(np.int64); Y = np.round(h*16).astype(np.int64); PC = []
    for i in range(ne):
        idx = np.nonzero(keep[off[i]:off[i+1]])[0]+off[i]
        if len(idx) < 2: continue
        s = cs[idx]-cs[off[i]]; nc = max(1, int(np.ceil(L[i]/PIECE))); cut = [0]
        for k in range(1, nc): j = int(np.argmin(np.abs(s-L[i]*k/nc))); cut.append(j) if cut[-1] < j < len(idx)-1 else None
        cut.append(len(idx)-1); c, li, on, f, lv, pc = A[i].tolist()
        def endinfo(q):
            r = (top[q, 1] if hw[i] >= top[q, 0]-1e-6 else top[q, 0]) if legs[q] >= 3 else 0; main_ = 0 < c <= 4 and not li and f == 0 and L[i] > 34
            return min(int(round(r*4)), 255), (1 if zeb[q] and main_ else 0) | (2 if legs[q] >= 3 and main_ else 0) | (4 if sig[q] and main_ else 0) | (8 if legs[q] == 1 else 0) | (32 if legs[q] >= 3 else 0)
        E0, E1 = endinfo(a[i]), endinfo(b[i])
        for k, (u, v) in enumerate(zip(cut[:-1], cut[1:])):
            w = idx[u:v+1]; q = P[w]; m = q[len(q)//2]; ce = (int((m[0]/4+HALF)//8192), int((m[1]/4+HALF)//8192)); e0 = E0 if k == 0 else (0, 16); e1 = E1 if k == len(cut)-2 else (0, 16)
            PC.append((ce, w, c | li << 3 | on << 4 | f << 5 | (128 if hasy[i] else 0), (lv+8) | (pc << 4), e0, e1, float(s[v]-s[u])))
    # a cell also gets the roads of its neighbours that touch it, marked as guests: they shape the crossings on the border but are drawn by their own cell
    NODE = {}; guests = {}
    for j, pc_ in enumerate(PC):
        w = pc_[1]
        for q in (w[0], w[-1]): NODE.setdefault((int(P[q, 0]), int(P[q, 1])), []).append(j)
    for l in NODE.values():
        ho = {PC[j][0] for j in l}
        if len(ho) < 2: continue
        for ce in ho:
            G_ = guests.setdefault(ce, set()); todo = [j for j in l if PC[j][0] != ce]
            for _ in range(3):
                nx = []
                for j in todo:
                    if j in G_: continue
                    G_.add(j)
                    if PC[j][6] < 110:
                        for q in (PC[j][1][0], PC[j][1][-1]): nx += [k for k in NODE[(int(P[q, 0]), int(P[q, 1]))] if PC[k][0] != ce and k not in G_]
                todo = nx
    B0 = np.array([P[w].min(0) for _, w, *_ in PC])/4+HALF-60; B1 = np.array([P[w].max(0) for _, w, *_ in PC])/4+HALF+60; I0 = np.floor(B0/8192).astype(int); I1 = np.floor(B1/8192).astype(int); have = {p_[0] for p_ in PC}
    for j in np.nonzero((I0 != I1).any(1))[0]:
        for a_ in range(I0[j, 0], I1[j, 0]+1):
            for b_ in range(I0[j, 1], I1[j, 1]+1):
                if (a_, b_) != PC[j][0] and (a_, b_) in have: guests.setdefault((a_, b_), set()).add(int(j))
    log('guests', sum(map(len, guests.values())))
    order = [(p_[0], j, 0) for j, p_ in enumerate(PC)]+[(ce, j, 128) for ce, l in guests.items() for j in sorted(l)]
    for ce, j, guest in order:
        _, w, a0, b0, e0, e1, _ = PC[j]; q = P[w]; x0 = (ce[0]*8192-HALF+4096)*4; z0 = (ce[1]*8192-HALF+4096)*4; C = cells.setdefault(ce, dict(a=[], n=[], x=[], z=[], y=[])); hi_ = 0
        if a0 & 128:                                               # heights are stored in 16 bits: above 2 km they start again
            yy = Y[w]
            if yy.max() > 32000: hi_ = 64; yy = yy-32768
            C['y'].append(np.r_[yy[0], np.diff(yy)])
        C['a'] += [a0, b0 | hi_ | guest, e0[0], e1[0], e0[1], e1[1]]; C['n'].append(len(w)); C['x'].append(np.r_[q[0, 0]-x0, np.diff(q[:, 0])]); C['z'].append(np.r_[q[0, 1]-z0, np.diff(q[:, 1])])
    log('cells', len(cells)); tot = 0
    for f in glob.glob(f'{out}/r_*_*.json'):
        if tuple(map(int, f.split('r_')[-1][:-5].split('_'))) not in cells: os.remove(f)
    for (ci, cj), C in cells.items():
        n = np.array(C['n'], np.uint16); at = np.array(C['a'], np.uint8).reshape(-1, 6).T; x = zz(np.concatenate(C['x'])); z = zz(np.concatenate(C['z'])); y = zz(np.concatenate(C['y'])) if C['y'] else np.zeros(0, np.uint16)
        body = at.tobytes()+planes(n)+planes(x)+planes(z)+planes(y); raw = struct.pack('<IIII', len(n), len(x), len(y), 1)+zlib.compress(body, 9)[2:-4]; tot += len(raw)
        open(f'{out}/r_{ci}_{cj}.json', 'w').write('"'+base64.b64encode(raw).decode()+'"')
    json.dump(sorted(cells), open(f'{out}/road.idx', 'w')); log('bundles', len(cells), f'{tot/1e6:.1f} MB')
    # main-road graph
    m = np.nonzero(A[:, 0] <= 3)[0]; ids = {}; N = []; ED = []; GX = []; GZ = []
    for i in m.tolist():
        r = []
        for q in (a[i], b[i]):
            if q not in ids: ids[q] = len(N); k = off[i] if q == a[i] else off[i+1]-1; N.append(np.round(co[k]).astype(int))
            r.append(ids[q])
        p = co[off[i]:off[i+1]]; k = np.zeros(len(p), np.bool_); dp(p.copy(), np.zeros(len(p)), 5., 1e9, k); p = np.round(p[k][1:-1]).astype(int); ED.append((r[0], r[1], A[i, 0] | A[i, 1] << 3 | A[i, 2] << 4, len(p))); GX.append(np.diff(np.r_[N[r[0]][0], p[:, 0]])); GZ.append(np.diff(np.r_[N[r[0]][1], p[:, 1]]))
    N = np.array(N); ED = np.array(ED); u32 = lambda v: np.asarray(v, np.uint32); dn = np.diff(np.r_[np.zeros((1, 2), int), N], axis=0); z32 = lambda v: ((v << 1) ^ (v >> 63)).astype(np.uint32); pl = lambda v: b''.join(((v >> s) & 255).astype(np.uint8).tobytes() for s in (16, 8, 0))
    e0 = np.diff(np.r_[0, ED[:, 0]]); e1 = ED[:, 1]-ED[:, 0]; body = pl(z32(dn[:, 0]))+pl(z32(dn[:, 1]))+pl(z32(e0))+pl(z32(e1))+ED[:, 2].astype(np.uint8).tobytes()+np.minimum(ED[:, 3], 255).astype(np.uint8).tobytes()+planes(zz(np.concatenate(GX)))+planes(zz(np.concatenate(GZ)))
    assert ED[:, 3].max() < 256, ED[:, 3].max(); raw = struct.pack('<IIII', len(N), len(ED), int(ED[:, 3].sum()), 1)+zlib.compress(body, 9)[2:-4]; open(f'{out}/graph.json', 'w').write('"'+base64.b64encode(raw).decode()+'"'); log('graph', len(N), 'nodes', len(ED), 'edges', len(raw)/1e6, 'MB')
if __name__ == "__main__": main(sys.argv[1])
