"""Buildings: Overture footprints -> oriented boxes / polygons with believable heights.
usage: buildings.py extract FILE PIECE PART NPARTS   (footprints -> npz)
       buildings.py solve                             (heights, styles, road clearance -> cells)"""
import sys, os, time, json, numpy as np, pyarrow.parquet as pq, pyarrow.compute as pc, pyarrow as pa, shapely, numba as nb
from world import SRC, BAY, FUJI, SEOUL, OSHIMA
from roads import dom_at
OV = os.path.join(os.path.dirname(SRC), 'ov'); LIM = (-73600, -32700, 73600, 57300)
BY = {p.name: p for p in (BAY, FUJI, SEOUL, OSHIMA)}
KIND = {'residential': 1, 'commercial': 2, 'industrial': 3, 'education': 4, 'civic': 5, 'medical': 5, 'transportation': 6, 'religious': 7, 'agricultural': 3, 'entertainment': 2, 'military': 3, 'outbuilding': 8, 'service': 8}
@nb.njit(cache=True)
def boxes(P, off):
    """minimum-area rectangle, polygon area, corner count"""
    n = len(off)-1; R = np.empty((n, 7))
    for k in range(n):
        a, b = off[k], off[k+1]-1                        # ring is closed
        m = b-a; ar = 0.; best = 1e30; ox, oz = P[a]
        for i in range(m):
            j = (i+1) % m; x0 = P[a+i, 0]-ox; z0 = P[a+i, 1]-oz; x1 = P[a+j, 0]-ox; z1 = P[a+j, 1]-oz; ar += x0*z1-x1*z0
            ex = x1-x0; ez = z1-z0; l = np.sqrt(ex*ex+ez*ez)
            if l < .6: continue
            ex /= l; ez /= l; mu = 1e30; Mu = -1e30; mv = 1e30; Mv = -1e30
            for q in range(m):
                px = P[a+q, 0]-ox; pz = P[a+q, 1]-oz; u = px*ex+pz*ez; v = -px*ez+pz*ex
                mu = min(mu, u); Mu = max(Mu, u); mv = min(mv, v); Mv = max(Mv, v)
            A = (Mu-mu)*(Mv-mv)
            if A < best: best = A; cu = (mu+Mu)/2; cv = (mv+Mv)/2; R[k, 0] = ox+cu*ex-cv*ez; R[k, 1] = oz+cu*ez+cv*ex; R[k, 2] = (Mu-mu)/2; R[k, 3] = (Mv-mv)/2; R[k, 4] = np.arctan2(ez, ex)
        if best > 1e29: R[k, :5] = (ox, oz, 0., 0., 0.)
        R[k, 5] = abs(ar)/2; R[k, 6] = m
    return R
def extract(fn, pn, part, nparts):
    p = BY[pn]; f = pq.ParquetFile(f'{OV}/{fn}.parquet'); t0 = time.time(); Rs, Ps, Os, Hs = [], [], [0], []; no = 0
    names = []
    for rg in range(part, f.metadata.num_row_groups, nparts):
        t = f.read_row_group(rg, columns=['geometry', 'bbox', 'height', 'num_floors', 'class', 'subtype', 'is_underground', 'roof_shape', 'names'])
        bb = t['bbox'].combine_chunks(); cx = (bb.field('xmin').to_numpy()+bb.field('xmax').to_numpy())/2; cy = (bb.field('ymin').to_numpy()+bb.field('ymax').to_numpy())/2
        x, z = p.xz(cx.astype(np.float64), cy.astype(np.float64)); k = (x > LIM[0]) & (x < LIM[2]) & (z > LIM[1]) & (z < LIM[3])
        if not k.any(): continue
        i = np.nonzero(k)[0]; d, u = dom_at(p, x[i], z[i]); k2 = (d > 0) & (u > 60)
        for q in (BAY, FUJI, SEOUL):
            if q is not p and p is not OSHIMA: k2 &= d >= dom_at(q, x[i], z[i])[0]
        i = i[k2]
        if not len(i): continue
        t = t.take(pa.array(i)); g = shapely.from_wkb(t['geometry'].to_numpy(zero_copy_only=False)); ty = shapely.get_type_id(g); mu = np.nonzero(ty == 6)[0]
        for m in mu: gs = shapely.get_parts(g[m]); g[m] = gs[np.argmax(shapely.area(gs))]
        r = shapely.get_exterior_ring(g); co, ix = shapely.get_coordinates(r, return_index=True); off = np.append(np.searchsorted(ix, np.arange(len(g))), len(ix)); P = np.stack(p.xz(co[:, 0], co[:, 1]), 1); R = boxes(P, off)
        h = t['height'].to_numpy(zero_copy_only=False).astype(np.float64); fl = t['num_floors'].to_numpy(zero_copy_only=False).astype(np.float64); st = np.array([KIND.get(s, 0) for s in t['subtype'].to_pylist()], np.float64)
        cl = t['class'].to_pylist(); roof = np.array([c in ('roof', 'carport', 'canopy', 'bridge_structure') for c in cl]); ug = np.array([bool(v) for v in t['is_underground'].to_pylist()])
        apt = np.array([c in ('apartments', 'dormitory') for c in cl]); st = np.where(apt, 9, st); ok = ~roof & ~ug & (R[:, 5] > 14) & (R[:, 5] < 4e5) & (np.minimum(R[:, 2], R[:, 3]) > 1.2)
        big = ok & (R[:, 6] > 4) & (R[:, 5] >= 170) & (R[:, 5]/(4*R[:, 2]*R[:, 3]+1e-9) < .93)          # these keep their real outline
        nm = t['names'].to_pylist(); hh = np.nan_to_num(h)
        for j in np.nonzero(ok & ((hh > 90) | (R[:, 5] > 12000)))[0]:
            if nm[j] and nm[j].get('primary'): names.append((float(R[j, 0]), float(R[j, 1]), nm[j]['primary'], float(hh[j])))
        kk = np.nonzero(ok)[0]; Rs.append(np.column_stack([R[kk], h[kk], fl[kk], st[kk], big[kk]]))
        for j in np.nonzero(big[kk])[0]: a, b = off[kk[j]], off[kk[j]+1]-1; Ps.append(P[a:b]); no += b-a; Os.append(no)
    R = np.concatenate(Rs) if Rs else np.zeros((0, 11)); np.savez(f'{SRC}/bx_{pn}_{part}.npz', R=R, P=np.concatenate(Ps) if Ps else np.zeros((0, 2)), O=np.array(Os)); json.dump(names, open(f'{SRC}/bn_{pn}_{part}.json', 'w'))
    print(pn, part, len(R), 'buildings', len(Os)-1, 'outlines', no, 'verts', f'{time.time()-t0:.0f}s', flush=True)
if __name__ == '__main__' and sys.argv[1] == 'extract': extract(sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]))
