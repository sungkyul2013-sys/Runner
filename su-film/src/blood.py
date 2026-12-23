"""Blood as a liquid: drops that tear, fall, splash and soak. Units mm, ms, mg (so m/s for speed).
blood.py calib | fling <out> | impact <out> [ms] | crown <out>      (needs work/blood.so, see blood.cpp)"""
import os, sys, time, ctypes as C, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fields as F
W = os.environ.get('WORK', '/tmp/claude-0/s/673020358756/scratchpad/work'); L = C.CDLL(W + '/blood.so'); fp = lambda a: a.ctypes.data_as(C.c_void_p)
RHO, MU, SIG, GRAV = 1.06, .0048, .058, 9.81e-3
class Par(C.Structure): _fields_ = [(k, C.c_float) for k in 'd H rho0 c mu gam g wall fric adh zwall damp'.split()]


class Sim:
    """d: particle spacing. gam: cohesion strength, calibrated so that small drops ring at the right pitch."""
    def __init__(s, X, V, d, c=13., gam=None, wall=False, fric=None, adh=.0, mu=MU, seed=0):
        s.X, s.V = np.ascontiguousarray(X, np.float32).copy(), np.ascontiguousarray(V, np.float32).copy(); s.st = np.zeros(len(X), np.uint8); s.d = d; H = 2.05 * d; s.t = 0.; gam = GAM(d) if gam is None else gam; s.p = Par(d, H, RHO, c, mu, gam, GRAV, 400. / d * .045 if wall else 0., (2.2 * mu / RHO / d ** 2) if fric is None else fric, adh, 0., 0.); s.rough = None; s.c = c
        if wall: r = np.random.default_rng(seed); q = np.stack(np.meshgrid(np.arange(256), np.arange(256)), -1).reshape(-1, 2) / 256.; n = F.fbm(np.c_[np.cos(q * 6.283), np.sin(q * 6.283)][:, [0, 1, 2]].astype(np.float64) * 1.0, 9., 4, 3, .6); s.rough = np.exp(1.1 * n / n.std()).astype(np.float32); s.rstep = .11
    def run(s, ms):
        v = float(np.percentile(np.abs(s.V[::7]), 99.9)) * 1.3; dt = .25 * s.p.H / (s.c + v); k = max(1, int(round(ms / dt))); r = s.rough; L.advance(fp(s.X), fp(s.V), fp(s.st), len(s.X), k, C.c_float(ms / k), C.byref(s.p), fp(r) if r is not None else None, 256, C.c_float(getattr(s, 'rstep', 1.))); s.t += ms; return k


def GAM(d): return GAM0 * (.045 / d) ** 2      # mm/ms^2 per neighbour
GAM0 = float(os.environ.get('GAM', 7.))


def ball(R, d, jit=.12, seed=0, sq=(1, 1, 1)):
    n = int(R / d) + 2; g = np.arange(-n, n + 1) * d; P = np.stack(np.meshgrid(g, g, g, indexing='ij'), -1).reshape(-1, 3); r = np.random.default_rng(seed); P = P + r.uniform(-jit, jit, P.shape) * d; return P[np.linalg.norm(P, axis=1) < R] * np.array(sq)


def surface(X, d, s, lam=.92, kr=4., hs=2.3, pad=4, iso=.5, box=None):
    """Triangles of the liquid's skin (marching tetrahedra on a cubic grid) in mm."""
    X = np.ascontiguousarray(X, np.float32); lo, hi = (X.min(0) - pad * d, X.max(0) + pad * d) if box is None else box; n = np.ceil((hi - lo) / s).astype(int) + 1; G = np.zeros((n[2], n[1], n[0]), np.float32); L.splat(fp(X), len(X), C.c_float(d), fp(G), int(n[0]), int(n[1]), int(n[2]), C.c_float(s), fp(np.asarray(lo, np.float32)), C.c_float(lam), C.c_float(kr), C.c_float(hs * d)); return G, np.asarray(lo, np.float32), s


if __name__ == '__main__':
    what = sys.argv[1]; T0 = time.time()
    if what == 'calib':
        for d, gam in [(.045, float(a)) for a in sys.argv[2].split(',')]:
            R = .35; X = ball(R, d, sq=(1.12, .945, .945)); s = Sim(X, np.zeros_like(X), d, c=12., gam=gam); s.p.g = 0.; q = []; ts = []
            for i in range(100): s.run(.08); Y = s.X - s.X.mean(0); c = np.sqrt((Y ** 2).mean(0)); q.append(c[0] / np.sqrt((c[1] ** 2 + c[2] ** 2) / 2)); ts.append(s.t)
            q = np.array(q); z = q[12:] - q[12:].mean(); f = np.abs(np.fft.rfft(np.r_[z * np.hanning(len(z)), np.zeros(900)])); k = np.fft.rfftfreq(len(z) + 900, .08); w = 2 * np.pi * k[f.argmax()]; r = np.linalg.norm(s.X - s.X.mean(0), axis=1); print(f'd {d} gam {gam}: n {len(X)} omega {w:.3f}/ms -> sigma {w * w * RHO * R ** 3 / 8:.4f} (target {SIG})  amp {z.std():.4f} rmax {np.percentile(r, 99.5):.3f} vmax {np.abs(s.V).max():.3f} {time.time() - T0:.0f}s', flush=True); print(q[::8].round(3))
    def noise(P, f, seed, amp): return np.stack([F.fbm(np.ascontiguousarray(P * f + 17.3 * k, np.float64), 1., 3, seed + k, .5) for k in range(3)], -1) * amp
    def go(s, out, ms, every, th=''):
        os.makedirs(out, exist_ok=True); n = int(round(ms / every))
        for i in range(n + 1): np.savez(f'{out}/{i:03d}.npz', X=s.X, V=s.V.astype(np.float16), d=s.d, t=s.t); print(f'{i}/{n} t {s.t:.2f}ms vmax {np.abs(s.V).max():.2f} z {s.X[:, 2].min():.2f}..{s.X[:, 2].max():.2f} {time.time() - T0:.0f}s', flush=True); i < n and s.run(every)
    if what == 'fling':       # torn out by the blast: a lump, a stretching neck, a few rags
        out, d, seed = sys.argv[2], float(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else 1; g = np.arange(-5, 12.5, d); h = np.arange(-4.2, 4.2, d); P = np.stack(np.meshgrid(h, h, g, indexing='ij'), -1).reshape(-1, 3); rng = np.random.default_rng(seed); w = noise(P, .42, seed, 1.); q = P + w * .85 + noise(P, 1.3, seed + 9, .22); z = q[:, 2]
        bend = np.stack([.55 * np.sin(z * .42 + seed), .40 * np.sin(z * .55 + 2.1 * seed)], -1) * np.clip(z / 5, 0, 1.4)[:, None]; r = np.hypot(q[:, 0] - bend[:, 0], q[:, 1] - bend[:, 1]); body = (r / 1.62) ** 2 + (z / 2.05) ** 2 < 1; nr = .62 * np.exp(-np.maximum(z - 1.2, 0) / 3.2) + .13 + .16 * np.exp(-((z - 5.6) / .7) ** 2) + .20 * np.exp(-((z - 8.6) / .55) ** 2); neck = (z > 1.) & (z < 9.6) & (r < nr); arm = np.zeros(len(P), bool)
        for k in range(5): a, e = rng.uniform(0, 6.28), rng.uniform(-.5, .9); u = np.array([np.cos(a) * np.cos(e), np.sin(a) * np.cos(e), np.sin(e)]); l = q @ u; o = np.linalg.norm(q - np.outer(l, u), axis=1); arm |= (l > .8) & (l < rng.uniform(2.6, 4.0)) & (o < .34 * np.exp(-np.maximum(l - 1.4, 0) / 1.6) + .07)
        k = body | neck | arm; P = P[k] + rng.uniform(-.1, .1, (k.sum(), 3)) * d; V = np.c_[P[:, 0] * .16, P[:, 1] * .16, P[:, 2] * .20] + noise(P, .55, seed + 4, .55); s = Sim(P, V, d); s.p.g = 0.; print(len(P), 'particles', flush=True); go(s, out, 7., .5)
    if what == 'drip':        # a heavy drop that has just let go: bulb, long drawn-out neck, beads, and rags shaken loose beside it
        out, d, seed = sys.argv[2], float(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else 1; rng = np.random.default_rng(seed); g = np.arange(-3.2, 13.6, d); h = np.arange(-3.2, 3.2, d); P = np.stack(np.meshgrid(h, h, g, indexing='ij'), -1).reshape(-1, 3); z = P[:, 2]; ph = rng.uniform(0, 6.28, 4); on = np.clip((z - .5) / 4.5, 0, 1.6) ** 1.2; P0 = P.copy(); q = P + noise(P, .33, seed, .34) + noise(P, .95, seed + 9, .10); q[:, 0] -= on * (.75 * np.sin(z * .34 + ph[0]) + .22 * np.sin(z * .95 + ph[1])); q[:, 1] -= on * (.55 * np.sin(z * .41 + ph[2]) + .18 * np.sin(z * 1.2 + ph[3])); r = np.hypot(q[:, 0] / 1.06, q[:, 1] / .95); zz = q[:, 2]
        R = 1.95 * np.sqrt(np.clip(1 - ((zz + .1) / 2.35) ** 2, 0, 1)); neck = np.where(zz > -.4, 1.62 * np.exp(-np.maximum(zz - .5, 0) / 1.35) + .15, 0); neck = neck + .30 * np.exp(-((z - 5.7) / .75) ** 2) + .15 * np.exp(-((z - 8.0) / .5) ** 2) + .34 * np.exp(-((z - 10.6) / .8) ** 2); neck = np.where(z > 12.1, 0, neck); k = r < np.maximum(R, np.where(zz > .2, neck, 0)); P1 = P0[k]; V1 = np.c_[np.zeros((len(P1), 2)), .24 * np.clip(P1[:, 2], -1., 20.)] + noise(P1, .30, seed + 4, .85); B, W = [P1], [V1]
        for _ in range(17):
            a, e = rng.uniform(0, 6.28), rng.uniform(-.55, .95); u = np.array([np.cos(a) * np.cos(e), np.sin(a) * np.cos(e), np.sin(e)]); D = rng.uniform(3.0, 7.2); c = u * D + [0, 0, rng.uniform(-1., 4.5)]; ax = u + rng.normal(0, .45, 3); ax /= np.linalg.norm(ax); Ln = .45 * np.exp(rng.normal(.5, .5)); rr = np.clip(.17 * np.exp(rng.normal(0, .45)), .08, .42); m = Ln + 2.2 * rr + 2 * d; h = np.arange(-m, m, d); Q = np.stack(np.meshgrid(h, h, h, indexing='ij'), -1).reshape(-1, 3); l = Q @ ax; sd = np.cross(ax, [.3, .1, 1.]); sd /= np.linalg.norm(sd); o = Q - np.outer(l, ax) - np.outer(.35 * Ln * (np.cos(1.4 * l / Ln) - .7) * rng.choice([-1, 1]), sd); w = np.clip(l / Ln, -1, 1); f = rr * np.sqrt(np.clip(1 - np.clip(np.abs(l) - Ln, 0, None) ** 2 / (1.5 * rr) ** 2, 0, 1)) * (1.15 + .75 * w * rng.choice([-1, 1])) * (1 - .32 * np.cos(3.1 * w)); k = (np.linalg.norm(o, axis=1) < f) & (np.abs(l) < Ln + 1.5 * rr); Q = Q[k]
            if len(Q) < 6: continue
            B.append(Q + c); W.append(np.outer(Q @ ax, ax) * rng.uniform(.25, .6) + u * rng.uniform(.2, .8) + noise(Q + c, .8, seed + 30, .3))
        X = np.concatenate(B); V = np.concatenate(W); t = __import__('scipy.spatial', fromlist=['cKDTree']).cKDTree(B[0]); near = np.r_[np.zeros(len(B[0]), bool), t.query(X[len(B[0]):])[0] < 2 * d]; X, V = X[~near], V[~near]; X = X + rng.uniform(-.1, .1, X.shape) * d; s = Sim(X.astype(np.float32), V.astype(np.float32), d); s.p.g = 0.; print(len(X), 'particles', flush=True); go(s, out, float(os.environ.get('MS', 5.)), .4)
    if what in ('impact', 'crown'):
        out, src, v, ms = sys.argv[2], sys.argv[3], float(sys.argv[4]), float(sys.argv[5]); z = np.load(src); X, d = z['X'].copy(), float(z['d']); V = z['V'].astype(np.float32) * .6; X[:, :2] -= np.median(X[:, :2], axis=0); X[:, 2] -= X[:, 2].min() - .3; V[:, 2] -= v; V[:, 0] += v * .10; film = None
        if what == 'crown': h = np.arange(-9.5, 9.5, d); g = np.arange(.5 * d, .36, d); Q = np.stack(np.meshgrid(h, h, g, indexing='ij'), -1).reshape(-1, 3); Q = Q[np.hypot(Q[:, 0], Q[:, 1]) < 9.5]; Q = Q + np.random.default_rng(2).uniform(-.1, .1, Q.shape) * d; X[:, 2] += .36; X, V = np.r_[X, Q.astype(np.float32)], np.r_[V, np.zeros_like(Q, np.float32)]
        s = Sim(X, V, d, c=max(16., 6 * v), wall=True, adh=.6); print(len(X), 'particles', flush=True); go(s, out, ms, .25)
    if what == 'mesh':        # npz -> smooth triangles, mm
        from skimage.measure import marching_cubes; src, out, sg = sys.argv[2], sys.argv[3], float(sys.argv[4]); z = np.load(src); X, d = z['X'], float(z['d']); G, o, s = surface(X, d, sg * d); G = cv2.GaussianBlur(G.reshape(G.shape[0], -1), (1, 1), 0).reshape(G.shape) if 0 else G; v, f, _, _ = marching_cubes(G, .5 * RHO / RHO); v = v[:, ::-1] * s + o; np.savez(out, v=v.astype(np.float32), f=f[:, ::-1].astype(np.int32)); print(G.shape, len(v), len(f), v.min(0), v.max(0), round(time.time() - T0, 1), 's')
