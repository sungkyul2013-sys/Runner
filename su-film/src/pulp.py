"""Real paper, built the way paper is made: tens of thousands of flat fibres settle on top of each other, sag over the ones below
and are pressed. Writes seamless tiles: height, colour, thickness and fibre direction.
python pulp.py <out_dir> [size_mm] [pixels_per_mm]"""
import os, sys, time, numpy as np, cv2
from numba import njit, prange


@njit(cache=True, fastmath=True)
def lay(H, C, T, D, I, px, py, wid, thk, tint, own, press, n0, n1, sink):
    """Stamp fibres n0..n1. H height (um), C tint, T mass, D direction. px, py: (n, m) centre lines in pixels; everything wraps."""
    N = H.shape[0]
    for i in range(n0, n1):
        m = px.shape[1]; W = wid[i]; R = int(W + 1.5); sup = 0.; cnt = 0
        for j in range(0, m, 3): a = int(px[i, j]) % N; b = int(py[i, j]) % N; sup += H[b, a]; cnt += 1
        sup /= cnt; hold = H[int(py[i, 0]) % N, int(px[i, 0]) % N]
        for j in range(m - 1):
            x0, y0, x1, y1 = px[i, j], py[i, j], px[i, j + 1], py[i, j + 1]; dx, dy = x1 - x0, y1 - y0; L = np.sqrt(dx * dx + dy * dy); 
            if L < 1e-6: continue
            dx /= L; dy /= L; k = max(1, int(L)); e = min(j, m - 2 - j) / (m * .5); tp = min(1., .35 + 3.2 * e)
            for q in range(k):
                cx, cy = x0 + dx * q * L / k, y0 + dy * q * L / k; here = H[int(cy) % N, int(cx) % N]; hold += (here - hold) * sink; base = max(hold, here * .55 + hold * .45); w = W * tp
                for s in range(-2 * R, 2 * R + 1):
                    o = s * .5
                    if abs(o) > w: continue
                    X, Y = int(cx - dy * o) % N, int(cy + dx * o) % N; u = o / w; r = np.sqrt(1 - u * u) ** .55; edge = .35 * np.exp(-((abs(u) - .80) / .16) ** 2); z = base + thk[i] * (r * .82 + edge) - press * thk[i]
                    if z > H[Y, X]: H[Y, X] = z; C[Y, X] = tint[i] * (1 - .10 * edge); D[Y, X] = np.arctan2(dy, dx); I[Y, X] = own[i]
                    T[Y, X] += thk[i] * .5 / k * .5


def fibres(rng, n, N, ppm, length, width, curl, m=44, flow=None):
    """Centre lines of n fibres: gently bent, some with a hook at the end."""
    L = np.clip(length[0] * np.exp(rng.normal(0, length[1], n)), .15, 14.) * ppm; a = rng.uniform(0, 2 * np.pi, n) if flow is None else rng.normal(flow[0], flow[1], n); u = np.linspace(0, 1, m); k1, k2, k3 = rng.normal(0, curl, (3, n)); ph = rng.uniform(0, 6.283, (2, n)); th = a[:, None] + k1[:, None] * (u - .5) + k2[:, None] * np.sin(2.2 * np.pi * u + ph[0][:, None]) * .55 + k3[:, None] * np.sin(5.1 * np.pi * u + ph[1][:, None]) * .28; hook = rng.random(n) < .22; th = th + hook[:, None] * rng.normal(0, 1.9, n)[:, None] * np.clip((u - .80) / .20, 0, 1) ** 1.5; st = (L / (m - 1))[:, None]; x = np.cumsum(np.cos(th) * st, 1); y = np.cumsum(np.sin(th) * st, 1); x += rng.uniform(0, N, n)[:, None]; y += rng.uniform(0, N, n)[:, None]; w = np.clip(width[0] * np.exp(rng.normal(0, width[1], n)), 4e-3, .075) * ppm / 2; return x + 64 * N, y + 64 * N, w


def wrapblur(I, s): p = int(4 * s) + 2; return cv2.GaussianBlur(cv2.copyMakeBorder(I, p, p, p, p, cv2.BORDER_WRAP), (0, 0), s)[p:-p, p:-p]


def clouds(rng, N, scale, octaves=4, gain=.55):
    """Seamless noise: filtered white noise at falling scales, unit variance."""
    o = np.zeros((N, N), np.float32); a = 1.
    for k in range(octaves): s = max(scale / 2 ** k, 1.); f = max(1, int(s / 3)); M = max(8, N // f); q = wrapblur(rng.normal(0, 1, (M, M)).astype(np.float32), s / f * N / f / M if f > 1 else s); q = cv2.resize(cv2.copyMakeBorder(q, 2, 2, 2, 2, cv2.BORDER_WRAP), None, fx=N / M, fy=N / M, interpolation=cv2.INTER_CUBIC); d = int(round(2 * N / M)); q = q[d:d + N, d:d + N]; o += a * (q - q.mean()) / (q.std() + 1e-9); a *= gain
    return o / o.std()


def make(size=20., ppm=200., seed=1, layers=9):
    rng = np.random.default_rng(seed); N = int(size * ppm); H = clouds(rng, N, .9 * ppm, 3) * 7.; C, T, D, I = np.full((N, N), .5, np.float32), np.zeros((N, N), np.float32), np.zeros((N, N), np.float32), np.full((N, N), .5, np.float32); A = size * size; own = lambda n: rng.random(n).astype(np.float32); t0 = time.time()
    for l in range(layers):
        top = l / (layers - 1); n = int(A * 17); x, y, w = fibres(rng, n, N, ppm, (1.35, .5), (.027, .32), .75); tk = np.clip(rng.normal(6.2, 1.6, n), 2.5, 11).astype(np.float32); ti = np.clip(rng.normal(.52, .13, n), .1, .95).astype(np.float32); lay(H, C, T, D, I, x, y, w, tk, ti, own(n), .40, 0, n, .07)
        n = int(A * 1.5); x, y, w = fibres(rng, n, N, ppm, (5.2, .45), (.021, .25), 1.5, m=130); tk = np.clip(rng.normal(8.0, 1.5, n), 4, 12).astype(np.float32); ti = np.clip(rng.normal(.74, .10, n), .4, 1.).astype(np.float32); lay(H, C, T, D, I, x, y, w, tk, ti, own(n), .32, 0, n, .05)      # long bast fibres, silky and pale
        n = int(A * 22); x, y, w = fibres(rng, n, N, ppm, (.30, .5), (.0085, .3), .9, m=16); tk = np.clip(rng.normal(2.6, .7, n), 1., 5).astype(np.float32); ti = np.clip(rng.normal(.60, .15, n), .1, 1.).astype(np.float32); lay(H, C, T, D, I, x, y, w, tk, ti, own(n), .30, 0, n, .16)      # fines
        if l < layers - 1: b = wrapblur(H, .012 * ppm); H = b + (H - b) * .62; q = wrapblur(H, .30 * ppm); H = q * .80 + (H - q)             # the press between layers
    fl = np.zeros((N, N), np.float32); n = int(A * .16); x, y, w = fibres(rng, n, N, ppm, (.55, .6), (.050, .45), .5, m=14); f0 = C.copy(); lay(H, fl, T, D, I, x, y, w, np.full(n, 6., np.float32), np.ones(n, np.float32), own(n), .55, 0, n, .2); fl = wrapblur(np.clip(fl, 0, 1), .8)                          # flecks of bark
    print('fibres', round(time.time() - t0, 1), 's', 'relief', H.std().round(1), 'um'); q = wrapblur(H, .45 * ppm); return dict(H=H - q * .35, C=C, T=T, D=D, I=I, fleck=fl, form=clouds(rng, N, 2.6 * ppm, 4))


def writing(size=8., ppm=500., seed=11, layers=8):
    """Cheap ruled writing paper of the fifties: ground wood and short straw, beaten hard, loaded with clay, pressed between steel rolls.
    No long silky fibres; most of what shows are flat broken ribbons half drowned in filler."""
    rng = np.random.default_rng(seed); N = int(size * ppm); H = clouds(rng, N, .9 * ppm, 3) * 4.; C, T, D, I = np.full((N, N), .5, np.float32), np.zeros((N, N), np.float32), np.zeros((N, N), np.float32), np.full((N, N), .5, np.float32); A = size * size; own = lambda n: rng.random(n).astype(np.float32); t0 = time.time()
    def put(n, le, wi, cu, th, ti, pr, si, m): n = max(int(n), 1); x, y, w = fibres(rng, n, N, ppm, le, wi, cu, m=m); lay(H, C, T, D, I, x, y, w, np.clip(rng.normal(th, th * .28, n), .6, 9).astype(np.float32), np.clip(rng.normal(ti[0], ti[1], n), .05, 1.).astype(np.float32), own(n), pr, 0, n, si)
    for l in range(layers):
        put(A * 13, (.62, .55), (.024, .42), .55, 4.6, (.50, .15), .52, .10, 30); put(A * .28, (2.1, .45), (.017, .30), 1.0, 4.4, (.62, .12), .50, .08, 90); put(A * 34, (.20, .55), (.0085, .40), .8, 2.0, (.55, .17), .42, .18, 12); put(A * 90, (.060, .5), (.0050, .40), .6, 1.1, (.58, .18), .35, .25, 6)
        if l < layers - 1: b = wrapblur(H, .012 * ppm); H = b + (H - b) * .55; q = wrapblur(H, .22 * ppm); H = q * .7 + (H - q)
    # clay and fines settle between the ribbons and level the sheet; the rolls flatten whatever stands out
    lev = wrapblur(H, .030 * ppm); fill = lev - .4 + .55 * clouds(rng, N, .020 * ppm, 3) + .8 * clouds(rng, N, .16 * ppm, 3); k = 1.1; low = fill + k * np.log1p(np.exp((H - fill) / k)); clay = np.clip((low - H) / 2.4, 0, 1); H = low; q = wrapblur(H, .25 * ppm); d = H - q; H = q + np.where(d > 2.2, 2.2 + (d - 2.2) * .35, d); C = C * (1 - .62 * clay) + .56 * .62 * clay
    fl = np.zeros((N, N), np.float32); n = int(A * .55); x, y, w = fibres(rng, n, N, ppm, (.30, .7), (.030, .55), .4, m=12); lay(H, fl, T, D, I, x, y, w, np.full(n, 3.5, np.float32), np.ones(n, np.float32), own(n), .60, 0, n, .2); fl = wrapblur(np.clip(fl, 0, 1), .8)          # shives: slivers of wood that never came apart
    print('writing paper', round(time.time() - t0, 1), 's', 'relief', H.std().round(2), 'um', 'clay', clay.mean().round(2)); q = wrapblur(H, .45 * ppm); return dict(H=H - q * .35, C=C, T=T, D=D, I=I, fleck=fl, form=clouds(rng, N, 2.6 * ppm, 4))


if __name__ == '__main__':
    out = sys.argv[1]; size = float(sys.argv[2]) if len(sys.argv) > 2 else 20.; ppm = float(sys.argv[3]) if len(sys.argv) > 3 else 200.; os.makedirs(out, exist_ok=True); r = (writing if len(sys.argv) > 4 and sys.argv[4] == 'writing' else make)(size, ppm); H = r['H'] - r['H'].mean(); np.savez_compressed(out + '/pulp.npz', size=size, ppm=ppm, std=H.std()); h = np.clip(H / 90. + .5, 0, 1); cv2.imwrite(out + '/pulp_h.png', (h * 65535).astype(np.uint16)); t = r['T']; t = np.clip(.5 + .16 * (t - t.mean()) / t.std() + .10 * r['form'], 0, 1); rgb = np.stack([np.clip(r['C'], 0, 1), t, np.clip(r['fleck'], 0, 1)], -1); cv2.imwrite(out + '/pulp_m.png', (rgb[..., ::-1] * 255).astype(np.uint8)); cv2.imwrite(out + '/pulp_i.png', (r['I'] * 65535).astype(np.uint16)); cv2.imwrite(out + '/pulp_d.png', ((np.mod(r['D'], np.pi) / np.pi) * 255).astype(np.uint8))
    # a quick look under raking light
    k = 3 * int(ppm); c = H[:k, :k]; gy, gx = np.gradient(c / 1000 * ppm); n = np.stack([-gx, -gy, np.ones_like(gx)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); L = np.array([.80, -.35, .42]); L /= np.linalg.norm(L); s = np.clip(n @ L, 0, 1); a = .62 + .30 * (np.clip(r['C'][:k, :k], 0, 1) - .5); im = (s * a * 1.7)[..., None] * np.array([.80, .91, 1.]); cv2.imwrite(out + '/look.jpg', (np.clip(im, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8))
