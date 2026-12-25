"""New clothes: how far does skin or cloth of one man lie inside the other? python penet2.py fine.npz"""
import sys, json, numpy as np; sys.path.insert(0, '/home/user/Runner/su-film/src')
import body, uniform, hug, headmesh as hm
S = '/tmp/claude-0/s/673020358756/scratchpad/'; P = json.load(open(S + 'paths.json')); p = body.Person(P['body'], P['h2b'], P['actors'] + '/son/base.npz'); d = np.load(sys.argv[1]); own = np.array(p.names)[p.w.argmax(0)]
part = {'hand': np.array(['hand' in n for n in own]) & ~p.isHead, 'forearm': np.array(['elbow' in n for n in own]) & ~p.isHead, 'head': p.isHead}
for a, b in (('south', 'north'), ('north', 'south')):
    A, B = d[a + '_V'], d[b + '_V']; N = hm.normals(B, p.quads); s = hug.Field.exact(B, N, A) * 1000; print(a, 'own skin deepest inside', b, 'body: %.1f mm' % max(0, -s.min()), '| hands %.1f mm' % max(0, -s[part['hand']].min()))
    for q in ('jacket', 'trousers'):
        X, T = d[f'{b}_{q}_X'].astype(float), d[f'{b}_{q}_T'].astype(int)
        for k in ('hand', 'forearm', 'head'): h = uniform.against(A[part[k]].astype(float), X, T); print(f'   {a} {k:8s} under {b} {q:9s}: {int((h > 1).sum()):5d} of {int(part[k].sum())} points, deepest {max(0, h.max()):.1f} mm')
    for q in ('jacket', 'trousers'): X = d[f'{a}_{q}_X'].astype(float); e = hug.Field.exact(A, hm.normals(A, p.quads), X) * 1000; print(f'   {a} {q} below own skin: {int((e < 0).sum())} of {len(X)}, deepest {max(0, -e.min()):.1f} mm')
