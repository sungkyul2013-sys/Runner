"""look.py out.jpg   Eyes open, looking down at the letter: the boy who cannot read it hopes, the teacher who can has stopped breathing. Saves work/uni2/look.npz"""
import sys; sys.path.insert(0, '/tmp/claude-0/s/673020358756/scratchpad/scripts')
_argv, sys.argv = sys.argv, ['x']
from grief2 import *
sys.argv = _argv
rx = lambda a: np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]]); ry = lambda a: np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
D2 = np.load(S + 'assets/gnm/design2.npz')['ids'].astype(float)
ID = dict(south=idm, north=D2[12] + .55 * (D2[12] - idm))
def turn(e, ident, down, side, verge=1.2):
    """Expression e on a face, gaze turned down and to the side (degrees); both eyes meet at reading distance."""
    R = np.stack([np.eye(3)] * 4); d, a = math.radians(down), math.radians(side); v = math.radians(verge)
    R[2] = ry(a - v) @ rx(d); R[3] = ry(a + v) @ rx(d); return M.verts(ident, e, R, np.zeros(3))
def lids_follow(e, down, wide=0., low=0., lam=.00032):
    """The upper lid rides on the eyeball: it comes down with the gaze; `wide` opens it again (m)."""
    drop = .0146 * math.sin(math.radians(down))
    for _ in range(3):
        V = fast(e)
        for sd in eyes: k, up, lo = Cl.RIM[sd]; e = solve(e, Cl.EC[sd], [(up, np.tile([0, -.56 * drop + wide, 0], (len(up), 1)), (.8, 5., 1.)), (lo, np.tile([0, -.22 * drop + low, 0], (len(lo), 1)), (.8, 4., 1.))], lam)
    return e
def brows(e, a, pinch, outer=0., lam=.0003):
    sg = np.sign(N0[:, 0]); t = lambda k, dy, dx, dz: np.stack([-sg[k] * dx, np.full(len(k), dy), np.full(len(k), dz)], 1); rows = [(inn, t(inn, a, pinch, .0005), (1.2, 1.2, .5)), (glab, t(glab, a * .4, 0, .0008), (1, .8, .6)), (mid, t(mid, a * .35 + outer * .4, pinch * .5, 0), (1., 1.1, .4)), (out, t(out, outer, 0, 0), (1., 1.1, .4))]
    for sd in eyes: side = np.sign(Cl.eyes[sd][0][0]); e = solve(e, Cl.EC[sd], [(k[np.sign(N0[k, 0]) == side], q[np.sign(N0[k, 0]) == side], w) for k, q, w in rows], lam)
    return e
def mouth(e, corner=(0., 0.), part=0., lam=.00025):
    """corner: (out, up) of the corners of the mouth; part: how far the lips open (m)."""
    V = fast(e); sg = np.sign(N0[:, 0]); cl, cr = N0[L, 0].argmin(), N0[L, 0].argmax(); C = np.r_[L[np.linalg.norm(N0[L] - N0[L[cl]], axis=1) < .0045], L[np.linalg.norm(N0[L] - N0[L[cr]], axis=1) < .0045]]; cu, cd = UL[np.abs(N0[UL, 0]) < .010], LL[np.abs(N0[LL, 0]) < .010]; ch = np.nonzero(g['chin_region'] > .5)[0]; ch = ch[np.isin(ch, sk) & (np.abs(N0[ch, 0]) < .014)]
    return solve(e, lowx, [(C, V[C] - N0[C] + np.stack([sg[C] * corner[0], np.full(len(C), corner[1]), np.zeros(len(C))], 1), (1, 1.2, .5)), (cu, (V - N0)[cu] + [0, part * .22, 0], (1, 1.2, 1)), (cd, (V - N0)[cd] + [0, -part * .78, -part * .12], (1, 1.2, 1)), (ch, (V - N0)[ch] + [0, -part * .72, -part * .20], (1, 1, 1))], lam)
i_ = lambda n: int(np.argmin(np.abs(np.array(fr) - n)))
FACES = {}
def make(name, who, e, down, side): FACES[name] = (who, turn(e, ID[who], down, side), down, side)
s0 = ex[i_(625)] * 1.35; s1 = brows(s0, .0017, .0003, .0010); s1 = mouth(s1, (.0012, .0016), .0030); make('south', 'south', lids_follow(s1, 11, .0012), 11, 2)
s2 = brows(ex[i_(601)] * 1.6, .0024, .0008, .0012); s2 = mouth(s2, (.0020, .0022), .0042); make('south_b', 'south', lids_follow(s2, 11, .0014, .0003), 11, 2)
n0 = ex[i_(409)] * 1.2; n1 = brows(n0, .0026, .0022, -.0004); n1 = mouth(n1, (-.0006, -.0014), .0026); make('north', 'north', lids_follow(n1, 13, .0010), 13, -3)
n2 = brows(ex[i_(433)] * 1.1, .0036, .0030, -.0010); n2 = mouth(n2, (.0004, -.0024), .0010); make('north_b', 'north', lids_follow(n2, 13, .0004, .0005), 13, -3)
if __name__ == '__main__':
    np.savez(S + 'work/uni2/look.npz', **{k: v[1] for k, v in FACES.items()}); q = b['quads'][(b['tile'] < 1006)]; F = np.r_[q[:, [0, 1, 2]], q[:, [0, 2, 3]]]; T = []
    for n, (who, V, down, side) in FACES.items():
        C = np.tile([.35, .48, .70], (len(F), 1)).astype(float); on = lambda k: (g[k] > .5)[F].all(1); C[on('upper_lip') | on('lower_lip')] = (.28, .30, .58)
        for sd in eyes:
            k = (g[sd + '_eye'] > .5) & (g['eye_exteriors'] > .5); p = V[k]; c = np.linalg.lstsq(np.c_[2 * p, np.ones(len(p))], (p ** 2).sum(1), rcond=None)[0][:3]; ir = V[(g[sd + '_eye'] > .5) & (g['irises'] > .5)].mean(0) - c; ir /= np.linalg.norm(ir); m = V[F].mean(1) - c; r = np.linalg.norm(m, axis=1); al = np.degrees(np.arccos(np.clip((m @ ir) / r, -1, 1))); e_ = k[F].all(1); C[e_] = (.82, .84, .86); C[e_ & (al < 24)] = (.02, .035, .07); C[e_ & (al < 9)] = (.004, .004, .004)
        print(n, 'gaps mm', np.round(gaps(V), 1))
        for av, el in ((0, 14), (-32, 8)): im = cv.shade(V, F, C, av, -el, W=430, H=500, c=tuple(V[sk].mean(0) + [0, .015, 0]), span=.165); im = (np.clip(im, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8).copy(); cv2.putText(im, n, (6, 22), 0, .6, (255, 255, 255), 1); T.append(im)
    cv2.imwrite(sys.argv[1], np.vstack([np.hstack(T[:4]), np.hstack(T[4:8])]), [1, 92])
