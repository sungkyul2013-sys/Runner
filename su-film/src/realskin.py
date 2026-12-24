"""Real skin for a modelled head. Two sources are laid over it through the head model's own landmarks:
  1. photographed faces of a public research set, ten of them averaged so that no single person remains (redness, sallowness, shadows of the lids, mottling);
  2. a published head scan with closed eyes (Lee Perry-Smith, Infinite-Realities, CC BY 3.0): its relief (creases, lids, folds, pores) and the zones of beard and lids.
The tone is then set for the character; the finest pores stay our own (skin_maps.py).
python realskin.py who out_dir size '{"tone":[.38,.215,.138], ...}'"""
import os, sys, json, time, numpy as np, cv2, importlib.util as iu
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import headmesh as hm, fields as F
R0 = os.environ.get('SU', '/tmp/claude-0/s/673020358756/scratchpad'); A = R0 + '/work/ava/'
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
YOUNG = 'DUA525 GTU803 HNU630 INQ807 OKX508 NJI020 SSF476 ZEL435 BJM420 ANX726'.split()
Y_, X_ = np.mgrid[0:1024, 0:1024].astype(np.float32); E = lambda cx, cy, rx, ry: ((X_ - cx) / rx) ** 2 + ((Y_ - cy) / ry) ** 2


def mod(name):
    sp = iu.spec_from_file_location(name, f'{R0}/scripts/{name}.py'); m = iu.module_from_spec(sp); sp.loader.exec_module(m); return m


def lin(x): x = np.asarray(x, np.float32) / 255.; return np.where(x <= .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4).astype(np.float32)


def srgb(x): x = np.clip(x, 0, 1); return np.where(x <= .0031308, x * 12.92, 1.055 * np.maximum(x, 1e-6) ** (1 / 2.4) - .055)


def blur(I, s): return cv2.GaussianBlur(I, (0, 0), s)


def fill(im, w, levels=9):
    """Pull and push: the holes (w = 0) take the soft colour of what surrounds them."""
    I, W = [im * w[..., None]], [w.astype(np.float32)]
    for _ in range(levels):
        a, b = I[-1], W[-1]
        if min(b.shape) < 4: break
        I.append(cv2.pyrDown(a).reshape(*((np.array(b.shape) + 1) // 2), 3)); W.append(cv2.pyrDown(b))
    o = I[-1] / np.maximum(W[-1], 1e-6)[..., None]
    for a, b in zip(I[-2::-1], W[-2::-1]): u = cv2.pyrUp(o, dstsize=(b.shape[1], b.shape[0])); k = np.clip(b, 0, 1)[..., None]; o = u * (1 - k) + (a / np.maximum(b, 1e-6)[..., None]) * k
    return o.astype(np.float32)


def tps(X, Y, lam=.004):
    s = X.std(); K = np.linalg.norm(X[:, None] - X[None], axis=2) / s; n = len(X); P = np.c_[np.ones(n), X / s]; M = np.zeros((n + 4, n + 4)); M[:n, :n] = K + lam * np.eye(n); M[:n, n:] = P; M[n:, :n] = P.T; c = np.linalg.solve(M, np.r_[Y, np.zeros((4, 3))])
    return lambda Q, step=20000: np.concatenate([np.linalg.norm(q[:, None] - X[None], axis=2) / s @ c[:n] + np.c_[np.ones(len(q)), q / s] @ c[n:] for q in np.array_split(Q, max(1, len(Q) // step))])


def surface(which):
    """A scan turned to face us (x right, y up, z out): vertices, faces, picture coordinates, and its picture with landmarks."""
    if which == 'ava': av = mod('avaface'); q = np.load(A + 'front_BJM420.npz'); L = np.load(A + 'lm.npz'); return av.Q @ q['R'], av.F, av.T, av.FT, q, np.median([L[k] for k in L.files], 0)
    l = mod('lps_front'); V, T, F_, _ = l.load(); q = np.load(A + 'front_LPS.npz'); return (V - q['off']) * float(q['k']), F_, T, F_, q, np.load(A + 'lm_LPS.npz')['LPS']


def match(P, V, idx, bad, which, log=print):
    """For points P on the head V: where they lie in the scan's picture (0..1) and how far the two surfaces are apart (mm)."""
    W, sF, sT, sFT, q, Y = surface(which); s = float(q['scale']); w, h = q['size']; c = q['centre']; zb = q['zb']; z = np.array([zb[max(0, int(y) - 3):int(y) + 4, max(0, int(x) - 3):int(x) + 4].max() if 0 <= x < w and 0 <= y < h else -1e9 for x, y in Y]); lm = np.c_[(Y[:, 0] - w / 2) / s + c[0], -(Y[:, 1] - h / 2) / s + c[1], z]; k = np.nonzero(~bad & (z > -900))[0]
    f = tps(V[idx][k], lm[k], .30); r = np.linalg.norm(f(V[idx][k]) - lm[k], axis=1); k = k[r < np.maximum(4., 2.6 * np.median(r))]; f = tps(V[idx][k], lm[k]); log(which, 'landmarks', len(k), 'rest mm', np.linalg.norm(f(V[idx][k]) - lm[k], axis=1).mean().round(2)); mp = mod('meshpic'); Q = f(P); S, _, tri, _b = mp.dense(W, sF, sT, sFT, np.zeros((4, 4, 3), np.float32), .7 * max(1., np.ptp(W[:, 1]) / 345.)); d, j = cKDTree(S).query(Q, workers=4); t = tri[j]; a = W[sF[t, 0]]; e1, e2 = W[sF[t, 1]] - a, W[sF[t, 2]] - a; g = Q - a
    d00, d01, d11, d20, d21 = (e1 * e1).sum(1), (e1 * e2).sum(1), (e2 * e2).sum(1), (g * e1).sum(1), (g * e2).sum(1); den = d00 * d11 - d01 * d01 + 1e-12; v = np.clip((d11 * d20 - d01 * d21) / den, 0, 1); w_ = np.clip((d00 * d21 - d01 * d20) / den, 0, 1); return sT[sFT[t, 0]] * (1 - v - w_)[:, None] + sT[sFT[t, 1]] * v[:, None] + sT[sFT[t, 2]] * w_[:, None], d


def faces(seed=5):
    """The averaged faces: soft log colour relative to the cheeks, and mottling put together from several people in patches."""
    core = np.maximum.reduce([ss(1.35, .75, E(505, 455, 225, 215)), ss(1.5, .7, E(392, 268, 96, 46)), ss(1.5, .7, E(612, 268, 96, 46))]).astype(np.float32); hole = np.minimum(E(376, 338, 62, 26), E(623, 338, 62, 26)); mouth = E(506, 632, 100, 92); ok = (ss(1., 1.7, hole) * ss(1., 1.3, mouth) * ss(800, 730, Y_) * ss(196, 232, Y_) * (1 - ss(1.5, 1., np.minimum(E(160, 455, 66, 118), E(866, 455, 66, 118))))).astype(np.float32); acc, wt, det = 0., 0., []
    for i in YOUNG:
        im = lin(cv2.imread(f'{A}mean/{i}.jpg')[..., ::-1]); ref = np.median(np.r_[im[430:520, 300:360].reshape(-1, 3), im[430:520, 660:720].reshape(-1, 3)], 0); r = np.maximum(im, 1e-4) / ref; lu = r @ np.float32([.3, .55, .15]); l8 = blur(lu, 5); w = cv2.morphologyEx(((l8 > .50) & (l8 < 1.9)).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)); w = blur(cv2.erode(w, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (25, 25))).astype(np.float32), 9); w = np.maximum(w, core); g = np.log(np.clip(r, .10, 2.5)).astype(np.float32); q = np.maximum(w * ok * (l8 > .5), 1e-3).astype(np.float32); bg = blur(g * q[..., None], 90) / blur(q, 90)[..., None]; g = g - .85 * (bg - bg[380:560, 300:720].mean((0, 1))); acc = acc + g * w[..., None]; wt = wt + w; det.append((g, w))
    w = wt * ok; L = fill(acc / np.maximum(wt, 1e-3)[..., None], ss(.6, 4.5, w).astype(np.float32)); L = L * ss(214, 262, Y_)[..., None].astype(np.float32) + blur(L, 24) * (1 - ss(214, 262, Y_))[..., None].astype(np.float32); rng = np.random.default_rng(seed); z = np.stack([blur(rng.normal(0, 1, (1024, 1024)).astype(np.float32), 46) for _ in det]); z = np.exp(9 * z / z.std()); D, W = 0., 0.
    for j, (g, v) in enumerate(det): q = v * ok; s = blur(g * q[..., None], 9) / np.maximum(blur(q, 9), 1e-3)[..., None]; f = z[j] * q ** 2; D = D + np.clip(g - s, -.30, .22) * f[..., None]; W = W + f
    return L.astype(np.float32), (D / np.maximum(W, 1e-3)[..., None] * (ss(.3, 2.5, w) * ok)[..., None]).astype(np.float32)


def scan_colour():
    """The scan's own colour as log ratio to its cheeks."""
    im = lin(cv2.imread(R0 + '/assets/lps/Map-COL.jpg')[..., ::-1]); ref = np.median(np.r_[im[330:380, 385:420].reshape(-1, 3), im[330:380, 605:640].reshape(-1, 3)], 0); return np.log(np.clip(im / ref, .05, 3)).astype(np.float32)


def scan_relief():
    """Height in millimetres from the scan's map of directions, integrated over the true size of every texel."""
    fn = A + 'lps_relief.npy'
    if os.path.exists(fn): return np.load(fn)
    from scipy.fft import dctn, idctn; n = cv2.imread(R0 + '/assets/lps/Infinite-Level_02_Tangent_SmoothUV.jpg').astype(np.float32) / 127.5 - 1; W, sF, sT, _, _, _ = surface('LPS'); a3 = np.linalg.norm(np.cross(W[sF[:, 1]] - W[sF[:, 0]], W[sF[:, 2]] - W[sF[:, 0]]), axis=1); t = sT[sF] * 1024; e, f = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]; a2 = np.abs(e[:, 0] * f[:, 1] - e[:, 1] * f[:, 0]); mm = np.sqrt(a3 / np.maximum(a2, 1e-6)); c = t.mean(1); m = cKDTree(c * [1, -1] + [0, 1024]).query(np.c_[X_.ravel(), Y_.ravel()], k=3)[1]; m = blur(np.clip(mm[m].mean(1), .1, 2.5).reshape(1024, 1024).astype(np.float32), 6)
    nz = np.maximum(n[..., 0], .25); gx, gy = -n[..., 2] / nz * m, n[..., 1] / nz * m; gx -= gx.mean(); gy -= gy.mean(); dv = np.zeros_like(gx); dv[:, 1:] += gx[:, 1:] / 2 + gx[:, :-1] / 2; dv[:, :-1] -= gx[:, 1:] / 2 + gx[:, :-1] / 2; dv[1:] += gy[1:] / 2 + gy[:-1] / 2; dv[:-1] -= gy[1:] / 2 + gy[:-1] / 2; k = np.pi * np.arange(1024) / 1024; q = (2 * np.cos(k)[None] - 2) + (2 * np.cos(k)[:, None] - 2); q[0, 0] = 1; h = dctn(-dv.astype(np.float64), norm='ortho') / q * -1 * -1; h[0, 0] = 0; h = idctn(h, norm='ortho').astype(np.float32); np.save(fn, h); return h


def bake(who, ident, out, size=4096, tone=(.385, .215, .138), chroma=1.25, ava=.85, scan=.55, detail=1.15, beard=.45, brow=.38, lipc=(.80, .60, .66), relief=1.15, seed=5, height=8192, log=print):
    """ident: the character's neutral head (vertices, metres). Writes albedo.png, height.png and rough_blood_lip.png into out."""
    t0 = time.time(); say = lambda *a: log(f'[{time.time() - t0:5.1f}s]', *a, flush=True); b = np.load(R0 + '/actors/son/base.npz', allow_pickle=True); on = b['tile'] == 1001; V = ident * 1000.; M, q1, u1, _ = hm.subdivide(b['quads'][on], len(V), b['uv'][on]); M2, q2, u2, _ = hm.subdivide(q1, M.shape[0], u1); P = M2 @ (M @ V); g = dict(zip(b['names'], b['groups'])); idx = np.array(json.load(open(R0 + '/assets/gnm/raw/glr/metadata.json'))['signatures'][0]['tasks'][0]['landmarks']['landmark_indices']); bad = (g['mouth_sock'] + g['left_eye'] + g['right_eye'] + g['eye_sockets'])[idx] > .4
    use = np.nonzero(P[:, 2] > np.percentile(P[:, 2], 6))[0]; uv = {}; ds = {}
    for w in ('ava', 'LPS'): a, d = match(P[use], V, idx, bad, w, say); U = np.zeros((len(P), 2)); U[use] = a; dd = np.full(len(P), 99.); dd[use] = d; uv[w], ds[w] = U, dd
    lipw = M2 @ (M @ (g['upper_lip'] + g['lower_lip'])); sock = M2 @ (M @ (g['mouth_sock'] + g['eye_sockets'])); eye = np.nonzero(g['eyelid_shrinkwrap'] > .5)[0]; de = cKDTree(V[eye]).query(P, distance_upper_bound=40.)[0]; de = np.where(np.isfinite(de), de, 40.); T = np.r_[q2[:, [0, 1, 2]], q2[:, [0, 2, 3]]]; tu = np.r_[u2[:, [0, 1, 2]], u2[:, [0, 2, 3]]].astype(np.float32); at = np.c_[uv['ava'], uv['LPS'], ds['ava'], ds['LPS'], lipw, de, P].astype(np.float32); im, cov = F.raster(tu, at[T], size); say('raster')
    px = lambda k: ((im[..., k] * 1024 - .5).astype(np.float32), ((1 - im[..., k + 1]) * 1024 - .5).astype(np.float32)); g_ = lambda I, k: cv2.remap(I, *px(k), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); hx, hy, hz = np.abs(im[..., 8]), im[..., 9], im[..., 10]; ey, mo = V[eye][:, 1].mean(), V[g['upper_lip'] > .5][:, 1].mean(); sa = (ss(74, 46, hx) * ss(ey + 58, ey + 16, hy) * ss(mo - 58, mo - 36, hy) * ss(30, 55, hz) * ss(16, 7, im[..., 4]))[..., None].astype(np.float32); sb = (ss(16, 6, im[..., 5]) * ss(mo - 95, mo - 60, hy))[..., None].astype(np.float32)
    Lm, Dm = faces(seed); C = scan_colour(); hair = ss(1.25, .75, np.minimum(E(405, 262, 66, 26), E(622, 262, 66, 26))) * ss(-.25, -.9, blur(C.mean(2), 1.2)); lo = blur(C, 7); dark = np.minimum(C - lo, 0); jaw = (np.maximum(ss(1.35, .85, E(512, 560, 225, 205)), 0) * ss(398, 446, Y_)).astype(np.float32); soft = blur(C, 4); jv = (jaw * (1 - beard))[..., None]; C2 = C * (1 - jv) + (soft * .22 + np.clip(C - soft, -.07, .10)) * jv; C2 = np.where(hair[..., None] > .02, C2 * (1 - (1 - brow) * hair[..., None]), C2).astype(np.float32); big = blur(C2, 150); C2 = C2 - .5 * (big - big[330:380, 385:640].mean((0, 1)))
    Lm = np.maximum(Lm, -1.15); L, D, S_ = g_(Lm, 0) * sa, g_(Dm, 0) * sa, g_(C2, 2) * sb; bz = max(0., 1 - beard / .45) * (ss(mo + 26, mo + 15, hy) * ss(56, 44, hx + .35 * np.maximum(hy - mo, 0)))[..., None].astype(np.float32); D = np.where(D < 0, D * (1 - .88 * bz), D * (1 - .5 * bz)); L = L * (1 - .55 * bz); S_ = S_ * (1 - .6 * bz); m_ = lambda c: c.mean(2, keepdims=True); L = m_(L) + chroma * (L - m_(L)); rb0 = cv2.imread(R0 + '/actors/son/maps/rough_blood_lip.png'); rb = cv2.resize(rb0, (size, size), interpolation=cv2.INTER_AREA)[..., ::-1] / 255.; lip = rb[..., 2:3].astype(np.float32); old = lin(cv2.resize(cv2.imread(R0 + '/actors/son/maps/albedo.png'), (size, size), interpolation=cv2.INTER_AREA)[..., ::-1]); of = np.log(np.maximum(old, 1e-3)); fine = of - blur(of, size / 400.)
    X = ava * L + scan * S_ + detail * D + .5 * fine; skin = np.array(tone, np.float32) * np.exp(X); lc = np.array(tone, np.float32) * np.array(lipc, np.float32) * np.exp(1.1 * fine + .30 * np.clip(S_ - blur(S_, size / 120.), -.4, .4) + .4 * D); o = np.clip(srgb(skin * (1 - lip) + lc * lip) * 255, 0, 255).astype(np.float32)
    def pad(o, c):
        for _ in range(8): bl = cv2.blur(np.where(c[..., None] > 0, o, 0), (5, 5)); cc = cv2.blur((c > 0).astype(np.float32), (5, 5)); h = (c == 0) & (cc > 0); o[h] = bl[h] / cc[h][:, None]; c = (c > 0) | h
        return o
    os.makedirs(out, exist_ok=True); [os.path.islink(f'{out}/{n}') and os.unlink(f'{out}/{n}') for n in ('height.png', 'rough_blood_lip.png', 'wrinkle.png')]; cv2.imwrite(out + '/albedo.png', pad(o, cov.copy()).astype(np.uint8)[..., ::-1]); say('colour')
    sp = lin(cv2.imread(R0 + '/assets/lps/Map-SPEC.jpg'))[..., 1]; sp = np.log(np.maximum(sp, .01) / np.median(sp[330:560, 380:640])); r = rb[..., 0] - .055 * np.clip(g_(blur(sp.astype(np.float32), .8), 2), -1.6, 1.6) * sb[..., 0]; o = np.dstack([np.clip(r, .22, .80), rb[..., 1], rb[..., 2]]).astype(np.float32) * 255; cv2.imwrite(out + '/rough_blood_lip.png', np.clip(pad(o, cov.copy()), 0, 255).astype(np.uint8)[..., ::-1])
    h = scan_relief(); h = h - blur(h, 13); R = g_(h, 2) * sb[..., 0] * (1 - .5 * lip[..., 0]); R = np.clip(R, -.9, .9); say('relief mm', np.percentile(R[cov > 0], [1, 50, 99]).round(3)); H = cv2.imread(R0 + '/actors/son/maps/height.png', -1); R8 = cv2.resize(R.astype(np.float32), (H.shape[1], H.shape[0]), interpolation=cv2.INTER_CUBIC); H = np.clip(H.astype(np.float32) + relief * R8 * 32767.5, 0, 65535).astype(np.uint16); cv2.imwrite(out + '/height.png', H, [cv2.IMWRITE_PNG_COMPRESSION, 1]); os.symlink(R0 + '/actors/son/maps/wrinkle.png', out + '/wrinkle.png'); say('height')
    # where dust stays: the floors of creases, wide and fine; pores hold a little too
    h2 = cv2.resize(H.astype(np.float32), (2048, 2048), interpolation=cv2.INTER_AREA) / 32767.5; c1, c2 = blur(h2, 9) - blur(h2, .8), blur(h2, 2.2) - h2; cav = np.clip(c1 / .055, 0, 1) * .75 + np.clip(c2 / .018, 0, 1) * .45; cv2.imwrite(out + '/cavity.png', (np.clip(cav, 0, 1) * 255).astype(np.uint8)); say('cavity', np.percentile(cav, [50, 90, 99]).round(2)); return o


if __name__ == '__main__':
    who, out, size = sys.argv[1], sys.argv[2], int(sys.argv[3]); kw = json.loads(sys.argv[4]) if len(sys.argv) > 4 else {}; import perf_fit; P = json.load(open(R0 + '/paths.json')); m = perf_fit.Model(P['gnm'], np.arange(17821)); idn = np.load(R0 + '/work/uni2/ids.npz')[who]; V = m.verts(idn, np.zeros(383), np.stack([np.eye(3)] * 4), np.zeros(3)); bake(who, V, out, size, **kw); print('done', out)
