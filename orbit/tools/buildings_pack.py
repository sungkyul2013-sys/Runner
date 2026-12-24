"""Heights, styles, road clearance, then b_ci_cj.json bundles and tall.json. usage: buildings_pack.py OUT (after tools/lines.ts)"""
import sys, os, json, glob, time, struct, zlib, base64, numpy as np, cv2, numba as nb, multiprocessing as mp, shapely
from world import SRC, BAY, FUJI, SEOUL
from roads_pack import half, planes, zz
import hgrid as HG
HALF = 131072; T0 = time.time(); log = lambda *a: print(f'{time.time()-T0:5.0f}s', *a, flush=True); BY = {p.name: p for p in (BAY, FUJI, SEOUL)}
TOWERS = [('bay', 139.8107, 35.7101), ('bay', 139.7454, 35.6586), ('seoul', 126.9882, 37.5512)]
def load():
    R, P, O, pc = [], [], [0], []
    for f in sorted(glob.glob(f'{SRC}/bx_*_*.npz')):
        d = np.load(f); n = f.split('bx_')[1].split('_')[0]
        if not len(d['R']): continue
        R.append(d['R']); pc.append(np.full(len(d['R']), {'bay': 0, 'fuji': 1, 'seoul': 2}[n], np.int8)); O += (d['O'][1:]+O[-1]).tolist(); P.append(d['P'])
    return np.concatenate(R), np.concatenate(P), np.array(O), np.concatenate(pc)
def heights(R, pc):
    n = len(R); bh = np.zeros(n, np.float32)
    for i, p in enumerate((BAY, FUJI, SEOUL)):
        k = np.nonzero(pc == i)[0]; a, w, so, e, no, px = p.arr('bh', p.name); lon, lat = p.lonlat(R[k, 0], R[k, 1]); u = np.clip(((lon-w)*px).astype(int), 0, a.shape[-1]-1); v = np.clip(((no-lat)*px).astype(int), 0, a.shape[-2]-1); b = np.asarray(a).reshape(a.shape[-2], a.shape[-1]); bh[k] = b[v, u]
    bh = np.clip(np.nan_to_num(bh), 0, 120); h = R[:, 7]; fl = R[:, 8]; kn = np.where(np.isfinite(h) & (h > 2.4), h, np.where(np.isfinite(fl) & (fl > 0), fl*3.15+.8, np.nan)); known = np.isfinite(kn); la = np.log(np.maximum(R[:, 5], 15)); asp = np.log(np.maximum(R[:, 2], R[:, 3])/np.maximum(np.minimum(R[:, 2], R[:, 3]), 1))
    gx = ((R[:, 0]+HALF)//250).astype(int); gz = ((R[:, 1]+HALF)//250).astype(int); G = 1050; feats = []
    for m in (R[:, 5] < 160, R[:, 5] >= 160):
        s = np.zeros((G, G)); c = np.zeros((G, G)); q = known & m; np.add.at(s, (gz[q], gx[q]), np.log(kn[q])); np.add.at(c, (gz[q], gx[q]), 1); s = cv2.GaussianBlur(s, (0, 0), 1.6); c = cv2.GaussianBlur(c, (0, 0), 1.6); mean = np.log(kn[q]).mean(); f = ((s+mean*.15)/(c+.15))[gz, gx]; feats.append(f)
    small = R[:, 5] < 160; loc = np.where(small, feats[0], feats[1]); den = np.zeros((G, G)); np.add.at(den, (gz, gx), R[:, 5]); den = cv2.GaussianBlur(den, (0, 0), 1.2)[gz, gx]/62500
    k = [R[:, 9] == i for i in (1, 2, 3, 4, 5, 9)]; X = np.column_stack([np.ones(n), la, la**2, np.log1p(bh), np.log1p(bh)*la, loc, loc*la, asp, den, pc == 2, *k]).astype(np.float64)
    y = np.log(kn[known]); w, *_ = np.linalg.lstsq(X[known], y, rcond=None); pr = X@w; r = y-pr[known]; log('known', round(known.mean(), 3), 'height fit residual', round(r.std(), 3), 'spread', round(y.std(), 3))
    rng = np.random.default_rng(3); est = np.exp(pr+rng.normal(0, r.std()*.55, n)); ar = R[:, 5]; cap = np.where(ar < 45, 6.5, np.where(ar < 90, 11, np.where(ar < 200, 24, np.where(ar < 500, 48, 90)))); est = np.clip(est, np.where(ar < 30, 2.6, 3.2), cap)
    out = np.where(known, np.clip(kn, 2.4, 560), est); flo = np.round((out-.8)/3.15); out = np.where(known | (out < 5), out, np.maximum(flo, 1)*3.15+.8); return out, known
def styles(R, h, pc, near):
    """0 gable house 1 small flat house 2 brick villa 3 balcony mansion 4 apartment tower 5 shop building 6 concrete office 7 curtain wall 8 glass tower 9 hall/factory 10 school/public 11 shed"""
    ar = R[:, 5]; k = R[:, 9]; rng = np.random.default_rng(5); u = rng.random(len(R)); kr = pc == 2; rural = pc == 1; s = np.full(len(R), 1); rect = R[:, 5]/(4*R[:, 2]*R[:, 3]+1e-6)
    house = (ar < 210) & (h < 10.5); s = np.where(house, np.where(u < np.where(kr, .16, .74), 0, 1), s); s = np.where((ar < 330) & (h >= 7) & (h < 19) & kr & (u > .2), 2, s); s = np.where((ar >= 110) & (h >= 10.5) & (h < 48) & ~(kr & (h < 19) & (ar < 330)), np.where(u < .62, 3, 6), s); s = np.where((h >= 10.5) & (h < 34) & (near < 26) & (u < .72), 5, s)
    s = np.where((h >= 34) & (ar > 300), np.where(u < .5, 7, 6), s); s = np.where(kr & (h >= 30) & (((k == 1) | (k == 9)) | ((np.maximum(R[:, 2], R[:, 3]) > 14) & (u < .75) & (near > 30))), 4, s); s = np.where(~kr & (h >= 34) & ((k == 1) | (k == 9)), 3, s); s = np.where((h >= 95) & (s != 4), 8, s)
    s = np.where((ar > 650) & (h < 17), 9, s); s = np.where((ar > 1500) & (h < 30) & ((k == 3) | (k == 0)) & (u < .8), 9, s); s = np.where((k == 4) & (ar > 300), 10, s); s = np.where((k == 5) & (ar > 300), 10, s); s = np.where((ar < 34) & (h < 5) | (k == 8) & (ar < 60), 11, s); s = np.where((ar >= 210) & (ar <= 650) & (h < 10.5), np.where(u < np.where(rural, .7, .4), 0, np.where(u < .8, 6, 9)), s); return s.astype(np.uint8)
@nb.njit(cache=True)
def clear(R, ok, cut, M, D, hh, x0, z0, s):
    """no house stands on a street: small ones shrink or go, large ones are marked to be cut along it. Under a bridge they stay below the deck"""
    H, W = M.shape
    for i in range(len(R)):
        if not ok[i]: continue
        for t in range(4):
            c = np.cos(R[i, 4]); q = np.sin(R[i, 4]); a = R[i, 2]-.35; b = R[i, 3]-.35; ex = abs(a*c)+abs(b*q); ez = abs(a*q)+abs(b*c); n = 0; tot = 0; low = 255
            for Z in range(max(0, int((R[i, 1]-ez-z0)/s)), min(H-1, int((R[i, 1]+ez-z0)/s))+1):
                for X in range(max(0, int((R[i, 0]-ex-x0)/s)), min(W-1, int((R[i, 0]+ex-x0)/s))+1):
                    u = (X+.5)*s+x0-R[i, 0]; v = (Z+.5)*s+z0-R[i, 1]
                    if abs(u*c+v*q) > a or abs(-u*q+v*c) > b: continue
                    tot += 1; n += M[Z, X] > 0
                    if D[Z, X] and D[Z, X] < low: low = D[Z, X]
            if low < 255 and hh[i] > low-3.5:
                if low < 8.5: ok[i] = False; break
                hh[i] = low-4.
            if n*s*s < 3.5: break
            if R[i, 2]*R[i, 3]*4 > 230: cut[i] = True; break
            if n > tot*.42 or t == 3: ok[i] = False; break
            R[i, 2] *= .87; R[i, 3] *= .87
def whole(q):
    """plain outlines: a building round a yard with a street in it falls into parts, for an outline here has no holes"""
    out = []
    for p in (q.geoms if hasattr(q, 'geoms') else [q]):
        if p.geom_type != 'Polygon': continue
        if not len(p.interiors): out.append(p); continue
        x0, z0, x1, z1 = p.bounds; c = [shapely.Polygon(r).centroid for r in p.interiors]; t = p.difference(shapely.union_all([shapely.LineString([(a.x, z0-1), (a.x, z1+1)] if x1-x0 > z1-z0 else [(x0-1, a.y), (x1+1, a.y)]).buffer(.12) for a in c])); out += [a for a in (t.geoms if hasattr(t, 'geoms') else [t]) if a.geom_type == 'Polygon']
    return out
def outline(pg, ox, oz, i, H8, st, PV, PN, PH):
    raw = np.ascontiguousarray(pg-[ox, oz], np.float32)[:, None]
    for tol in (.45, .8, 1.4, 2.4, 4.): 
        pg = cv2.approxPolyDP(raw, tol, True)[:, 0].astype(np.float64)+[ox, oz]
        if len(pg) <= 120: break
    if len(pg) > 250: return 0
    if len(pg) < 3: pg = cv2.boxPoints(cv2.minAreaRect(raw[:, 0])).astype(np.float64)+[ox, oz]
    d = np.roll(pg, -1, 0); ar = (pg[:, 0].astype(float)-ox)@(d[:, 1]-oz)-(d[:, 0].astype(float)-ox)@(pg[:, 1]-oz)
    if ar < 0: pg = pg[::-1]
    v = np.round((pg-[ox, oz])*4).astype(int); PV.append(np.vstack([v[:1], np.diff(v, axis=0)])); PN.append(len(v)); PH.append((H8[i], st[i])); return 1
def cell(job):
    ci, cj = job; x0, z0 = -HALF+ci*8192, -HALF+cj*8192; s = 1.5; W = int((8192+400)/s); M = np.zeros((W, W), np.uint8); o = np.array([x0-200, z0-200]); k = np.nonzero((BB[:, 0] < x0+8392) & (BB[:, 1] > x0-200) & (BB[:, 2] < z0+8392) & (BB[:, 3] > z0-200))[0]
    for i in k: q = np.round((co[off[i]:off[i+1]]-o)/s*16).astype(np.int32); cv2.polylines(M, [q], False, 1, max(1, int(round((2*HW[i]+.6)/s))), 8, 4)
    D = np.zeros((W, W), np.uint8); kd = np.nonzero((A[:, 3] == 1) & (DB[:, 0] < x0+8392) & (DB[:, 1] > x0-200) & (DB[:, 2] < z0+8392) & (DB[:, 3] > z0-200))[0]; sg = []
    for i in kd:
        q = np.round((co[off[i]:off[i+1]]-o)/s*16).astype(np.int32); e = np.clip(hd[off[i]:off[i+1]]-hg[off[i]:off[i+1]], 1, 250); w_ = max(1, int(round((2*HW[i]+1.2)/s))); sg += [(min(e[j], e[j+1]), q[j], q[j+1], w_) for j in range(len(q)-1)]
    for e, a_, b_, w_ in sorted(sg, key=lambda v: -v[0]): cv2.line(D, tuple(a_.tolist()), tuple(b_.tolist()), int(e), w_, 8, 4)
    m = np.nonzero((R[:, 0] >= x0) & (R[:, 0] < x0+8192) & (R[:, 1] >= z0) & (R[:, 1] < z0+8192))[0]
    if not len(m): return None
    r = R[m, :5].copy(); ok = np.ones(len(m), bool); cut = np.zeros(len(m), bool); hh = h[m].astype(np.float64).copy(); clear(r, ok, cut, M, D, hh, *o, s); big = R[m, 10] > 0; st = sty[m]; ch = (((r[:, 1]-z0)//1024).astype(int)*8+((r[:, 0]-x0)//1024).astype(int)); sw = r[:, 2] < r[:, 3]; r[sw, 2], r[sw, 3] = r[sw, 3], r[sw, 2]; r[sw, 4] += np.pi/2
    big |= (r[:, 2] > 62) | cut; strips = None; ncut = nsplit = 0
    if cut.any(): ls = [shapely.LineString(co[off[i]:off[i+1]]) for i in k]; strips = shapely.STRtree(ls); lw = HW[k]+.5
    size = hh*r[:, 2]+r[:, 2]*r[:, 3]*.35; H8 = np.clip(np.round(np.log(np.maximum(hh, 2.2)/2.2)/.0212), 0, 255); head = []; B = []; PV = []; PN = []; PH = []
    for c in range(64):
        a = np.nonzero(ok & ~big & (ch == c))[0]; a = a[np.argsort(-size[a])]; b = np.nonzero(ok & big & (ch == c))[0]; b = b[np.argsort(-size[b])]; ox, oz = x0+(c % 8)*1024, z0+(c//8)*1024; q = r[a]; X = np.clip(np.floor((q[:, 0]-ox)*4), 0, 4095).astype(int); Z = np.clip(np.floor((q[:, 1]-oz)*4), 0, 4095).astype(int)
        B.append(np.column_stack([X & 255, Z & 255, (X >> 8) | ((Z >> 8) << 4), np.clip(np.round(q[:, 2]*4), 5, 255), np.clip(np.round(q[:, 3]*4), 5, 255), np.floor((q[:, 4] % np.pi)/np.pi*256).astype(int) & 255, H8[a], st[a]]).astype(np.uint8)); np_ = 0
        for i in b:
            j = m[i]
            if R[j, 10] > 0: z = OI[j]; pg = P[O[z]:O[z+1]]
            else: cs, sn = np.cos(r[i, 4]), np.sin(r[i, 4]); pg = np.array([[r[i, 0]+u*r[i, 2]*cs-v*r[i, 3]*sn, r[i, 1]+u*r[i, 2]*sn+v*r[i, 3]*cs] for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
            parts = [pg]
            if cut[i]:                                             # a street runs through it: what is left on either side stands
                try:
                    q_ = shapely.make_valid(shapely.Polygon(pg)); near_ = strips.query(q_); q_ = q_.difference(shapely.union_all([shapely.buffer(ls[j_], lw[j_], cap_style='flat') for j_ in near_])) if len(near_) else q_; q_ = shapely.simplify(q_, .4)
                    parts = [np.array(z_.exterior.coords)[:-1] for z_ in whole(q_) if z_.area > 55 and z_.buffer(-2.2).area > 4]; ncut += 1; nsplit += len(parts)
                except Exception as e_: print('cut', e_, flush=True); parts = []
            for pg in parts: np_ += outline(pg, ox, oz, i, H8, st, PV, PN, PH)
        head += [len(a), np_]
    B = np.concatenate(B); pv = np.concatenate(PV) if PV else np.zeros((0, 2), int); ph = np.array(PH, np.uint8).reshape(-1, 2)
    body = np.array(head, np.uint16).tobytes()+B.T.tobytes()+np.array(PN, np.uint8).tobytes()+ph.T.tobytes()+planes(zz(pv[:, 0]))+planes(zz(pv[:, 1])); raw = struct.pack('<IIII', len(B), len(PN), len(pv), 1)+zlib.compress(body, 9)[2:-4]
    open(f'{OUT}/b_{ci}_{cj}.json', 'w').write('"'+base64.b64encode(raw).decode()+'"'); t = np.nonzero(ok & ((hh >= 44) | ((r[:, 2]*r[:, 3]*4 > 5200) & (hh > 13))))[0]
    return ci, cj, len(raw), len(B), len(PN), np.column_stack([r[t], hh[t], st[t]]), int((~ok).sum()), ncut, nsplit
def lines():
    """the roads as the game draws them (tools/lines.ts), not as the map has them: rounded corners move a road by up to three metres"""
    u = np.fromfile(f'{SRC}/lines.bin', np.uint32, 2); n, t = int(u[0]), int(u[1]); q = np.fromfile(f'{SRC}/lines.bin', np.uint32, n*2, offset=8).reshape(-1, 2); p = np.fromfile(f'{SRC}/lines.bin', np.float32, t*4, offset=8+n*8).reshape(-1, 4).astype(np.float64); a = q[:, 0]
    A = np.column_stack([a & 7, (a >> 6) & 1, (a >> 3) & 1, (a >> 4) & 3]).astype(int); off = np.r_[0, np.cumsum(q[:, 1])].astype(int); log('drawn roads', n, 'points', t); return p[:, :2], off, A, p[:, 2], p[:, 3]
def airside(R):
    """footprints that the detectors saw in runway paint, taxi lines and parked aircraft"""
    from fields import masks
    bad = np.zeros(len(R), bool)
    for x0, z0, s, M in masks(f'{OUT}/air.json'):
        X = ((R[:, 0]-x0)/s).astype(int); Z = ((R[:, 1]-z0)/s).astype(int); k = np.nonzero((X >= 0) & (Z >= 0) & (X < M.shape[1]) & (Z < M.shape[0]))[0]; m = M[Z[k], X[k]]; bad[k] |= (m == 1) | ((m == 2) & (R[k, 5] < 1100))
    log('airside footprints dropped', int(bad.sum())); return bad
def afloat(R):
    """ships, pontoons and floating halls: a tower of flats must not rise out of the river"""
    W = np.load(f'{SRC}/hgrid.npz')['W']; i = np.clip(((R[:, 0]-HG.X0)/16-.5).round().astype(int), 0, HG.NX*2-1); j = np.clip(((R[:, 1]-HG.Z0)/16-.5).round().astype(int), 0, HG.NZ*2-1); bad = W[j, i] < -4
    log('standing in the water, dropped', int(bad.sum())); return bad
if __name__ == '__main__':
    OUT = sys.argv[1]; R, P, O, pc = load(); log('loaded', len(R), 'outlines', len(O)-1); OI = np.cumsum(R[:, 10] > 0)-1
    for pn, lo, la in TOWERS:
        x, z = BY[pn].xz(lo, la); q = np.hypot(R[:, 0]-x, R[:, 1]-z); R[(q < 60) | ((R[:, 7] > 200) & (q < 160)), 5] = 0
    R[airside(R), 5] = 0; R[afloat(R), 5] = 0; keep0 = R[:, 5] > 21; h, known = heights(R, pc); co, off, A, hd, hg = lines(); HW = np.array([half(c, o, l) for c, l, o in zip(A[:, 0], A[:, 1], A[:, 2])]); g = np.zeros((HG.NZ*2, HG.NX*2), np.uint8)
    for i in np.nonzero((A[:, 0] <= 4) & (A[:, 0] > 0))[0]: cv2.polylines(g, [np.round((co[off[i]:off[i+1]]-[HG.X0, HG.Z0])/16).astype(np.int32)], False, 1, 1)
    near = cv2.distanceTransform(1-g, cv2.DIST_L2, 3)*16; near = near[np.clip(((R[:, 1]-HG.Z0)/16).astype(int), 0, HG.NZ*2-1), np.clip(((R[:, 0]-HG.X0)/16).astype(int), 0, HG.NX*2-1)]; sty = styles(R, h, pc, near); log('styles', np.bincount(sty).tolist(), 'height pct', np.round(np.percentile(h, [5, 50, 95, 99, 99.9]), 1))
    R[~keep0, 0] = 1e9; BB = np.full((len(A), 4), np.nan); s_ = np.minimum.reduceat(co, off[:-1]); e_ = np.maximum.reduceat(co, off[:-1]); BB = np.column_stack([s_[:, 0], e_[:, 0], s_[:, 1], e_[:, 1]]); DB = BB.copy(); BB[A[:, 3] != 0] = 1e12; jobs = json.load(open(f'{OUT}/near.idx'))
    clear(R[:2, :5].copy(), np.ones(2, bool), np.zeros(2, bool), np.zeros((4, 4), np.uint8), np.zeros((4, 4), np.uint8), np.zeros(2), 0., 0., 1.)
    with mp.Pool(4) as pool: res = [r for r in pool.imap_unordered(cell, jobs, chunksize=2) if r]
    log('cells', len(res), 'MB', sum(r[2] for r in res)/1e6, 'boxes', sum(r[3] for r in res), 'outlines', sum(r[4] for r in res), 'taken away', sum(r[6] for r in res), 'cut along a street', sum(r[7] for r in res), 'into', sum(r[8] for r in res)); T = np.concatenate([r[5] for r in res]); T = T[np.lexsort((T[:, 1]//1024, T[:, 0]//1024))]; q = np.column_stack([np.round(T[:, 0]*2), np.round(T[:, 1]*2)]).astype(np.int64); dq = np.diff(np.vstack([[0, 0], q]), axis=0); z = ((dq << 1) ^ (dq >> 63)).astype(np.uint32)
    body = b''.join(((z[:, c] >> s) & 255).astype(np.uint8).tobytes() for c in (0, 1) for s in (16, 8, 0))+np.clip(T[:, 2]*2, 2, 255).astype(np.uint8).tobytes()+np.clip(T[:, 3]*2, 2, 255).astype(np.uint8).tobytes()+(np.floor((T[:, 4] % np.pi)/np.pi*256).astype(int) & 255).astype(np.uint8).tobytes()+np.clip(np.round(np.log(np.maximum(T[:, 5], 2.2)/2.2)/.0212), 0, 255).astype(np.uint8).tobytes()+T[:, 6].astype(np.uint8).tobytes()
    raw = struct.pack('<IIII', len(T), 0, 0, 1)+zlib.compress(body, 9)[2:-4]; open(f'{OUT}/tall.json', 'w').write('"'+base64.b64encode(raw).decode()+'"'); log('tall', len(T), len(raw)/1e6, 'MB')
