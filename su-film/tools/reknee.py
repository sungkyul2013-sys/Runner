"""reknee.py in.npz out.npz south_left,south_right north_left,north_right   same embrace, knees planted elsewhere"""
import sys, json, numpy as np; sys.path.insert(0, '/home/user/Runner/su-film/src'); import body, hold, hug, headmesh as hm
Q = json.load(open('/tmp/claude-0/s/673020358756/scratchpad/paths.json')); p = body.Person(Q['body'], Q['h2b'], f"{Q['actors']}/son/base.npz"); H = np.load(sys.argv[1]); c = hold.cfg(); c['knees'] = dict(south=tuple(map(float, sys.argv[3].split(','))), north=tuple(map(float, sys.argv[4].split(',')))); out = {k: H[k] for k in H.files}
for k in ('south', 'north'):
    R = {n: r for n, r in zip(p.names, H[k + '_R'])}; root = H[k + '_root']; R = hold.legs(p, R, root, k, c); G, o = p.fk(R, root); V = p.verts(G, o)
    if k == 'north': V, o, G = V @ hold.TURN, o @ hold.TURN, np.einsum('ij,njk->nik', hold.TURN, G)
    out |= {k + '_R': np.array([R.get(n, np.eye(3)) for n in p.names]), k + '_V': V, k + '_G': G, k + '_o': o}
own = np.array(p.names)[p.w.argmax(0)]
for a, b in (('south', 'north'), ('north', 'south')):
    d = hug.Field.exact(out[b + '_V'].astype(float), hm.normals(out[b + '_V'].astype(float), p.quads), out[a + '_V'].astype(float)) * 1000; print(a, {g: round(float(d[np.array([g in n for n in own])].min()), 1) for g in ('hand', 'elbow', 'arm', 'leg', 'knee', 'foot', 'hips', 'spine', 'neck', 'head')})
print('lowest', [round(float(out[k + '_V'][:, 1].min()), 3) for k in ('south', 'north')]); np.savez(sys.argv[2], **out)
