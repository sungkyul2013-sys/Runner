"""airports.json -> air.json: runways with real designators, triangulated pavements, taxi centre lines, holding positions, stands.
usage: python3 airfield.py SRC/airports.json OUT/air.json"""
import base64, json, sys, zlib, numpy as np, shapely
from shapely.geometry import LineString, Polygon, MultiPolygon, Point
from shapely.ops import unary_union, linemerge
RW = {  # name at the first end, at the other end, width; in order of the merged centre lines (see key below)
 'haneda': {'A': ('34L', '16R', 60), 'B': ('04', '22', 60), 'C': ('34R', '16L', 60), 'D': ('05', '23', 60)},
 'gimpo': {'L': ('32R', '14L', 45), 'R': ('32L', '14R', 60)}, 'seoulab': {'1': ('19', '01', 46), '2': ('20', '02', 46)}, 'oshima': {'1': ('03', '21', 45)}}
def polys(g):
    if g.is_empty: return []
    return [p for p in (g.geoms if hasattr(g, 'geoms') else [g]) if p.geom_type == 'Polygon' and p.area > 4]
def main(src, out):
    A = json.load(open(src)); R = []
    for fid, f in A.items():
        L = [np.array(r['pts']) for r in f['runways']]; lines = []
        for p in L:                                                     # join the pieces of one strip
            d = p[-1]-p[0]; h = np.arctan2(d[0], -d[1]) % np.pi; c = p.mean(0); n = np.array([np.cos(h), np.sin(h)]); o = c @ n
            for l in lines:
                if min(abs(l['h']-h), np.pi-abs(l['h']-h)) < .03 and abs(l['o']-(c @ l['n'])) < 25: l['p'].append(p); break
            else: lines.append(dict(h=h, n=n, o=o, p=[p]))
        rw = []
        for l in lines:
            P = np.concatenate(l['p']); u = np.array([np.sin(l['h']), -np.cos(l['h'])]); s = P @ u; c = P.mean(0); a = c+u*(s.min()-c @ u); b = c+u*(s.max()-c @ u); rw.append([a, b, l['h'], float(s.max()-s.min())])
        def key(r):
            c = (r[0]+r[1])/2; hd = np.degrees(r[2])
            if fid == 'haneda': return 'A' if abs(hd-150) < 5 and c[0] < 0 and c[1] < 400 and c[0] < -500 else 'C' if abs(hd-150) < 5 else 'B' if hd < 38 else 'D'
            if fid == 'gimpo': return 'L' if r[3] > 3400 else 'R'
            if fid == 'seoulab': return '1' if r[3] > 3000 else '2'
            return '1'
        runs = []
        for a, b, h, ln in rw:
            k = key((a, b, h, ln)); n0, n1, w = RW[fid][k]; hd = lambda p, q: np.degrees(np.arctan2(q[0]-p[0], -(q[1]-p[1]))) % 360
            if abs((hd(a, b)-int(n0[:2])*10+180) % 360-180) > 40: a, b = b, a      # first end carries the first name
            runs.append(dict(a=[round(float(x), 2) for x in a], b=[round(float(x), 2) for x in b], w=w, n=[n0, n1])); print(fid, k, n0, n1, w, round(ln), 'heading', round(float(hd(a, b)), 1))
        rect = lambda r, e, x: LineString([np.array(r['a'])-(np.array(r['b'])-r['a'])/np.hypot(*(np.array(r['b'])-r['a']))*x, np.array(r['b'])+(np.array(r['b'])-r['a'])/np.hypot(*(np.array(r['b'])-r['a']))*x]).buffer(r['w']/2+e, cap_style='flat')
        run = unary_union([rect(r, 0, 0) for r in runs]); rsh = unary_union([rect(r, 7.5, 60) for r in runs])
        T = [LineString(t['pts']) for t in f['taxi'] if len(t['pts']) > 1]; ap = unary_union([Polygon(x).buffer(0) for x in f['apron']]) if f['apron'] else Polygon()
        hw = 11.5 if fid != 'oshima' else 9
        tx = unary_union([t.buffer(hw, join_style='round') for t in T]).buffer(6).buffer(-6); sh = unary_union([t.buffer(hw+7.5) for t in T]).buffer(8).buffer(-8)
        ap = ap.buffer(2).buffer(-2).simplify(.3); tx = tx.difference(run).difference(ap).simplify(.25); sh = unary_union([sh, rsh, ap.buffer(7.5)]).difference(unary_union([run, tx, ap])).simplify(.3)
        ox, oz = [round(float(x)) for x in np.array(unary_union([sh, ap, tx, run]).envelope.centroid.coords[0])]
        V, I, K = [], [], []
        for kind, g in ((1, tx), (2, ap), (3, sh)):
            for p in polys(g):
                tri = shapely.constrained_delaunay_triangles(p)
                for t in tri.geoms:
                    c = np.array(t.exterior.coords)[:3]; cr = (c[1, 0]-c[0, 0])*(c[2, 1]-c[0, 1])-(c[1, 1]-c[0, 1])*(c[2, 0]-c[0, 0])
                    if abs(cr) < .02: continue
                    if cr > 0: c = c[::-1]
                    V.append(c); K += [kind]
        V = np.concatenate(V)-[ox, oz]; q = np.round(V*10).astype(np.int32); assert abs(q).max() < 32767, (fid, abs(q).max())
        kk = np.repeat(np.array(K), 3); u, inv = np.unique(np.concatenate([q, kk[:, None]], 1), axis=0, return_inverse=True); inv = inv.ravel()
        # taxi centre lines outside the runway strips, holding positions where they enter one
        M = linemerge(unary_union(T)) if len(T) > 1 else T[0]; M = [m for m in (M.geoms if hasattr(M, 'geoms') else [M])]; keep = []; hold = []
        near = unary_union([rect(r, 45 if r['w'] > 46 else 40, 0) for r in runs])
        for m in M:
            m = m.simplify(.12)
            if m.length < 6: continue
            keep.append(np.round((np.array(m.coords)-[ox, oz])*10).astype(int))
            x = m.intersection(near.boundary)
            for p in ([x] if x.geom_type == 'Point' else list(getattr(x, 'geoms', []))):
                if p.geom_type != 'Point': continue
                s = m.project(p); a = np.array(m.interpolate(max(0, s-2)).coords[0]); b = np.array(m.interpolate(min(m.length, s+2)).coords[0]); d = (b-a)/max(1e-6, np.hypot(*(b-a)))
                c = np.array(p.coords[0]); r = min(runs, key=lambda r: LineString([r['a'], r['b']]).distance(p)); rd = np.array(LineString([r['a'], r['b']]).interpolate(LineString([r['a'], r['b']]).project(p)).coords[0])-c
                if d @ rd < 0: d = -d
                if d @ (rd/max(1, np.hypot(*rd))) < .35: continue
                if any(np.hypot(*(c-np.array(h[:2]))) < 12 for h in hold): continue
                k = runs.index(r); near_a = np.hypot(*(c-r['a'])) < np.hypot(*(c-r['b'])); hold.append([round(float(c[0]), 1), round(float(c[1]), 1), round(float(np.degrees(np.arctan2(d[0], -d[1]))), 1), k, 0 if near_a else 1])
        # edges of the manoeuvring area: double yellow line one metre inside
        E = []; area = unary_union([tx, ap]).buffer(.6).buffer(-1.6)
        for p in polys(area):
            for ring in [p.exterior, *p.interiors]:
                l = LineString(ring.coords).difference(unary_union([run.buffer(9), tx.intersection(ap.buffer(1)).buffer(1)]))
                for m in (l.geoms if hasattr(l, 'geoms') else [l]):
                    if m.length > 25: E.append(np.round((np.array(m.simplify(.15).coords)-[ox, oz])*10).astype(int))
        pk = lambda a, t: base64.b64encode(zlib.compress(np.asarray(a, t).tobytes(), 9)[2:-4]).decode()
        def lines_(X): return dict(n=[len(x) for x in X], p=pk(np.concatenate([np.concatenate([x[:1], np.diff(x, axis=0)]) for x in X]), '<i2')) if X else dict(n=[], p='')
        R.append(dict(id=fid, elev=f['elev'], o=[ox, oz], run=runs, nv=len(u), ni=len(inv), v=pk(u[:, :2].T, '<i2'), k=pk(u[:, 2], 'u1'), i=pk(inv, '<u2' if len(u) < 65536 else '<u4'), taxi=lines_(keep), edge=lines_(E), hold=hold, pad=[np.round(np.array(Polygon(p).simplify(6).exterior.coords)).astype(int).tolist() for p in f['pad']], apron=[np.round(np.array(p.simplify(2).exterior.coords)).astype(int).tolist() for p in polys(ap)]))
        print(fid, 'verts', len(u), 'tris', len(inv)//3, 'lines', len(keep), 'pts', sum(map(len, keep)), 'edges', sum(map(len, E)), 'holds', len(hold), 'ha', round(tx.area/1e4), round(ap.area/1e4), round(sh.area/1e4))
    json.dump(R, open(out, 'w'), separators=(',', ':')); import os; print(os.path.getsize(out)//1024, 'KB')
main(*sys.argv[1:3])
