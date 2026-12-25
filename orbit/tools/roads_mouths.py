"""Where a tunnel really begins. The map data call a road a tunnel wherever something passes over it, however flat it lies.
net.npz -> net.npz: a tunnel starts where there is room for its ceiling below the land or below the road that crosses it; the way down to it is an open cut.
Small underpasses that have no room at all cross the road above them on the level. usage: roads_mouths.py SRC"""
import sys, time, numpy as np, numba as nb, shapely
from collections import defaultdict
from roads_pack import half
SRC = sys.argv[1]; T0 = time.time(); log = lambda *a: print(f'{time.time()-T0:5.0f}s', *a, flush=True)
ROOM = [5.9, 5.9, 5.9, 5.7, 5.3, 4.9, 4.6]   # ceiling and slab over the carriageway, by class
LOW = 3.0                                     # the least a road above has to leave free
d = np.load(f'{SRC}/net.npz'); co, off, vid, h, g, A, deg, nn = d['co'], d['off'], d['vid'], d['h'].copy(), d['g'], d['A'], d['deg'], int(d['nn'])
if 'mouths' in d.files: sys.exit('already done')
ne = len(A); hw = np.array([half(c, o, l) for c, l, o in zip(A[:, 0], A[:, 1], A[:, 2])]); cs0 = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(co, axis=0).T))])
at = defaultdict(list)
for i in range(ne): at[vid[off[i]]].append(i); at[vid[off[i+1]-1]].append(i)
T = np.nonzero(A[:, 3] == 2)[0]; Gd = np.nonzero(A[:, 3] == 0)[0]
q = np.ones(len(co)-1, bool); q[off[1:-1]-1] = False; ix = np.repeat(np.arange(ne), np.diff(off)); sg = np.nonzero(q & (A[ix[:-1], 3] == 0))[0]; se = ix[sg]
tree = shapely.STRtree(shapely.linestrings(np.stack([co[sg], co[sg+1]], 1))); log('ground pieces', len(sg), 'tunnels', len(T))
def look(i):
    """samples every 3 m: land above, and the lowest road that passes over"""
    a, b = off[i], off[i+1]; cs = cs0[a:b]-cs0[a]; L = cs[-1]; n = max(2, int(np.ceil(L/3))+1); s = np.linspace(0, L, n); x, z, y, G = (np.interp(s, cs, v) for v in (co[a:b, 0], co[a:b, 1], h[a:b], g[a:b])); over = np.full(n, 1e9); same = np.zeros(n, bool); who = np.full(n, -1)
    p, k = tree.query(shapely.points(x, z), predicate='dwithin', distance=hw[i]+13.5)
    if len(p):
        j = se[k]; p0 = co[sg[k]]; dd = co[sg[k]+1]-p0; l2 = (dd**2).sum(1)+1e-9; t = np.clip(((x[p]-p0[:, 0])*dd[:, 0]+(z[p]-p0[:, 1])*dd[:, 1])/l2, 0, 1); dist = np.hypot(x[p]-p0[:, 0]-dd[:, 0]*t, z[p]-p0[:, 1]-dd[:, 1]*t); yy = h[sg[k]]+(h[sg[k]+1]-h[sg[k]])*t
        ends = {vid[a], vid[b-1]}; own = np.array([vid[off[m]] in ends or vid[off[m+1]-1] in ends for m in j]); ok = (dist < hw[i]+hw[j]+.8) & (yy > y[p]+1.2) & ~own
        for u, v, w in zip(p[ok], yy[ok], j[ok]):
            if v < over[u]: over[u] = v; who[u] = w
        ok = (dist < hw[i]+hw[j]-.6) & (np.abs(yy-y[p]) < 1.2) & ~own; same[p[ok]] = True
    return s, x, z, y, G, over, same, who
def runs(m):
    e = np.diff(np.concatenate([[0], m.astype(int), [0]])); return list(zip(np.nonzero(e == 1)[0], np.nonzero(e == -1)[0]))
# chains of tunnel pieces belong together
seen = {}; chains = []
for i in T:
    if i in seen: continue
    st = [i]; seen[i] = len(chains); c = [i]
    while st:
        j = st.pop()
        for v in (vid[off[j]], vid[off[j+1]-1]):
            for k in at[v]:
                if A[k, 3] == 2 and k not in seen: seen[k] = len(chains); st.append(k); c.append(k)
    chains.append(c)
log('chains', len(chains)); cuts = {}; lift = []; nl = nt = no = tight = 0; low = []
for c in chains:
    S = {i: look(i) for i in c}; clr = [(S[i][5]-S[i][3])[S[i][5] < 1e8] for i in c]; mn = min((float(v.min()) for v in clr if len(v)), default=99.); cl = int(min(A[i, 0] for i in c)); LL = sum(S[i][0][-1] for i in c)
    if mn < LOW and (cl >= 5 or LL < 60):   # no room: both roads cross on the level
        nl += 1
        for i in c:
            s, x, z, y, G, over, same, who = S[i]; cuts[i] = [(0., s[-1], 0)]
            for a, b in runs((over < 1e8) & (over-y < LOW)): m = (a+b-1)//2; lift.append((i, float(s[a]), float(s[b-1]), float(over[m])))
        continue
    if mn < LOW: tight += 1; low.append((round(mn, 1), cl, round(float(LL)), [round(float(v)) for v in co[off[c[0]]]]))
    for i in c:
        s, x, z, y, G, over, same, who = S[i]; need = ROOM[A[i, 0]]; must = over < 1e8
        for a, b in runs(must): must[max(0, a-1):b+1] = True
        cov = ((G-y >= need) | must) & ~(same & ~must)
        for a, b in runs(~cov):   # a short gap between two covered stretches stays covered when the land nearly reaches the ceiling
            if 0 < a and b < len(cov) and s[b]-s[a-1] < 26 and not same[a:b].any() and (G-y)[a:b].min() > need-1.6: cov[a:b] = True
        for a, b in runs(cov):
            if s[b-1]-s[a] < 11 and not must[a:b].any(): cov[a:b] = False
        E = [];
        for a, b, f in sorted([(a, b, 2) for a, b in runs(cov)]+[(a, b, 0) for a, b in runs(~cov)]): E.append([0. if a == 0 else float(s[a]+s[a-1])/2, float(s[-1]) if b == len(cov) else float(s[b]+s[b-1])/2, f])
        # nothing shorter than 5 m
        k = 0
        while k < len(E) and len(E) > 1:
            if E[k][1]-E[k][0] < 5:
                if k and (k == len(E)-1 or E[k-1][1]-E[k-1][0] >= E[k+1][1]-E[k+1][0]): E[k-1][1] = E[k][1]; E.pop(k)
                else: E[k+1][0] = E[k][0]; E.pop(k)
                k = 0; continue
            if k and E[k-1][2] == E[k][2]: E[k-1][1] = E[k][1]; E.pop(k); continue
            k += 1
        cuts[i] = [tuple(e) for e in E]; nt += sum(e[2] == 2 for e in E); no += sum(e[2] == 0 for e in E)
log('level crossings instead of underpasses', nl, '| tunnel pieces', nt, 'open pieces', no, '| tight', tight, sorted(low)[:12])
# ---------------------------------------------------------------- rebuild the edges
C, H_, G_, V, off2, A2 = [], [], [], [], [0], []; nodes = nn; inner = 10**8; lifted = []
def emit(P, Y, L, v0, v1, a):
    global inner
    C.append(P); H_.append(Y); G_.append(L); w = np.arange(inner, inner+len(P)); inner += len(P); w[0] = v0; w[-1] = v1; V.append(w); off2.append(off2[-1]+len(P)); A2.append(a)
for i in range(ne):
    a, b = off[i], off[i+1]
    if i not in cuts: emit(co[a:b], h[a:b], g[a:b], vid[a], vid[b-1], A[i]); continue
    cs = cs0[a:b]-cs0[a]; E = cuts[i]; extra = [e[0] for e in E[1:]]; up = [(p, r, y) for j, p, r, y in lift if j == i]
    for p, r, y in up: extra += [p, (p+r)/2, r]
    s = np.unique(np.round(np.concatenate([cs, extra]), 3)) if extra else cs; s = s[np.concatenate([[True], np.diff(s) > .05])]; s[-1] = cs[-1]; Pt = np.stack([np.interp(s, cs, co[a:b, 0]), np.interp(s, cs, co[a:b, 1])], 1); Yt = np.interp(s, cs, h[a:b]); Lt = np.interp(s, cs, g[a:b])
    node = vid[a]
    for k, (p, r, f) in enumerate(E):
        m = (s >= p-.03) & (s <= r+.03); end = vid[b-1] if k == len(E)-1 else nodes
        if k < len(E)-1: nodes += 1
        row = A[i].copy(); row[3] = f; row[4] = -1 if f else 0; emit(Pt[m], Yt[m], Lt[m], node, end, row); node = end
        for q0, q1, y in up: lifted.append((len(A2)-1, np.nonzero((s[m] >= q0-.03) & (s[m] <= q1+.03))[0], y))
co2 = np.concatenate(C); h2 = np.concatenate(H_); g2 = np.concatenate(G_); v2 = np.concatenate(V); off2 = np.array(off2); A2 = np.array(A2, dtype=A.dtype); sh = nodes-nn; w = v2 >= 10**8; v2[w] = nodes+np.arange(w.sum()); log('edges', ne, '->', len(A2), 'new ends', sh)
# the roads that now cross on the level climb to the one above, no steeper than 13 %
if lifted:
    NV = int(v2.max())+1; hv = np.full(NV, -1e9); hv[v2] = h2; ix = np.repeat(np.arange(len(A2)), np.diff(off2)); k = np.nonzero(ix[1:] == ix[:-1])[0]; u, v = v2[k], v2[k+1]; dl = np.maximum(np.hypot(*(co2[k+1]-co2[k]).T), .05); fl = A2[ix[k], 3]
    @nb.njit(cache=True)
    def climb(h, u, v, d, ok, it):
        for q in range(it):
            ch = 0
            for k in (range(len(u)) if q % 2 == 0 else range(len(u)-1, -1, -1)):
                if not ok[k]: continue
                a = h[u[k]]; b = h[v[k]]; m = .13*d[k]
                if a < b-m-1e-4 : h[u[k]] = b-m; ch += 1
                elif b < a-m-1e-4: h[v[k]] = a-m; ch += 1
            if ch == 0: return q
        return it
    # only what hangs together with a lifted piece, within 60 m
    D = np.full(NV, 1e9)
    for e, q, y in lifted:
        for p in q: hv[v2[off2[e]+p]] = max(hv[v2[off2[e]+p]], y); D[v2[off2[e]+p]] = 0
    @nb.njit(cache=True)
    def reach(D, u, v, d, ok, it):
        for q in range(it):
            ch = 0
            for k in (range(len(u)) if q % 2 == 0 else range(len(u)-1, -1, -1)):
                if not ok[k]: continue
                if D[u[k]] > D[v[k]]+d[k]: D[u[k]] = D[v[k]]+d[k]; ch += 1
                elif D[v[k]] > D[u[k]]+d[k]: D[v[k]] = D[u[k]]+d[k]; ch += 1
            if ch == 0: return
    gr = fl == 0; reach(D, u, v, dl, gr, 40); near = gr & (D[u] < 60) & (D[v] < 60); old = hv.copy(); climb(hv, u, v, dl, near, 200); h2 = hv[v2]; log('lifted points', int((hv > old+.05).sum()))
dg = np.zeros(nodes, int); np.add.at(dg, v2[off2[:-1]], 1); np.add.at(dg, v2[off2[1:]-1], 1)
np.savez(f'{SRC}/net.npz', co=co2, off=off2, vid=v2, h=h2, g=g2, A=A2, deg=dg, nn=nodes, mouths=1); L2 = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(co2, axis=0).T))]); ln = L2[off2[1:]-1]-L2[off2[:-1]]; log('saved; tunnels', int((A2[:, 3] == 2).sum()), 'km', round(float(ln[A2[:, 3] == 2].sum()/1000), 1))
