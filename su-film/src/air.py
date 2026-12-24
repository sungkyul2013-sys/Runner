"""The air itself: a low sun through smoke and dust. One picture taken from the sun says what stands in its light; every pixel is then
walked from the eye to whatever it sees, gathering light wherever the sun gets through and losing it where the smoke is thick.
In Blender: sunmap(...) after the picture. Outside: python air.py frame.exr sun.exr where.npz out.npz '{options}'"""
import sys, json, math, os, numpy as np, numba as nb
rad = math.radians


def basis(o): m = np.array(o.matrix_world); return m[:3, 3].copy(), m[:3, 0].copy(), m[:3, 1].copy(), -m[:3, 2].copy()


def sunmap(sc, az, el, path, centre=(0., 3.5, 1.2), half=8.5, res=2048, hide=('card', 'smoke', 'cloud')):
    """Depth as the sun sees it, and where both cameras stand."""
    import bpy; from mathutils import Vector
    a, h = rad(az), rad(el); d = np.array([math.cos(a) * math.cos(h), math.sin(a) * math.cos(h), math.sin(h)]); C = np.array(centre, float) + d * 60.; main = sc.camera; r = sc.render
    k = bpy.data.cameras.new('suncam'); k.type = 'ORTHO'; k.ortho_scale = 2 * half; k.clip_start, k.clip_end = .1, 160.; o = bpy.data.objects.new('suncam', k); o.location = C; o.rotation_euler = Vector(d).to_track_quat('Z', 'Y').to_euler(); sc.collection.objects.link(o)
    gone = [q for q in bpy.data.objects if any(t in q.name.lower() for t in hide) and not q.hide_render]; keep = (r.resolution_x, r.resolution_y, sc.cycles.samples, sc.cycles.max_bounces, r.use_border, sc.cycles.use_adaptive_sampling); E, R, U, F = basis(main); lens = main.data.lens; bd = (r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y) if r.use_border else (0., 1., 0., 1.); full = r.resolution_x, r.resolution_y
    for q in gone: q.hide_render = True
    sc.camera = o; r.resolution_x = r.resolution_y = res; sc.cycles.samples = 1; sc.cycles.max_bounces = 0; r.use_border = False; sc.cycles.use_adaptive_sampling = False; r.filepath = path + '_sun.exr'; bpy.ops.render.render(write_still=True); bpy.context.view_layer.update(); Cs, Rs, Us, Fs = basis(o)
    sc.camera = main; r.resolution_x, r.resolution_y, r.use_border = keep[0], keep[1], keep[4]; dof = main.data.dof; on = dof.use_dof; dof.use_dof = False; pf = sc.cycles.pixel_filter_type, sc.cycles.filter_width; sc.cycles.pixel_filter_type, sc.cycles.filter_width = 'BOX', .01; r.filepath = path + '_pin.exr'; bpy.ops.render.render(write_still=True); dof.use_dof = on; sc.cycles.pixel_filter_type, sc.cycles.filter_width = pf
    r.resolution_x, r.resolution_y, sc.cycles.samples, sc.cycles.max_bounces, r.use_border, sc.cycles.use_adaptive_sampling = keep; bpy.data.objects.remove(o)
    for q in gone: q.hide_render = False
    np.savez(path + '_where.npz', fstop=dof.aperture_fstop if on else 0., focus=dof.focus_distance, E=E, R=R, U=U, F=F, lens=lens, full=full, border=bd, C=Cs, Rs=Rs, Us=Us, Fs=Fs, half=half, sun=d)


def cloudtile(n=96, seed=3, power=1.75):
    """A block of turbulence that repeats: white noise with the spectrum smoke has, spread evenly over 0..1."""
    rng = np.random.default_rng(seed); w = np.fft.rfftn(rng.normal(size=(n, n, n))); f = np.fft.fftfreq(n) * n; g = np.fft.rfftfreq(n) * n; k = np.sqrt(f[:, None, None] ** 2 + f[None, :, None] ** 2 + g[None, None, :] ** 2); k[0, 0, 0] = 1; w = w * k ** -power * (k < n / 2.5); w[0, 0, 0] = 0; x = np.fft.irfftn(w, s=(n, n, n)); o = np.argsort(np.argsort(x.ravel())); return (o.reshape(x.shape) / (n ** 3 - 1.)).astype(np.float32)


@nb.njit(fastmath=True)
def tri(N, x, y, z):
    n = N.shape[0]; x = (x % 1.) * n; y = (y % 1.) * n; z = (z % 1.) * n; i, j, k = int(x), int(y), int(z); u, v, w = x - i, y - j, z - k; i %= n; j %= n; k %= n; a, b, c = (i + 1) % n, (j + 1) % n, (k + 1) % n
    return ((N[i, j, k] * (1 - u) + N[a, j, k] * u) * (1 - v) + (N[i, b, k] * (1 - u) + N[a, b, k] * u) * v) * (1 - w) + ((N[i, j, c] * (1 - u) + N[a, j, c] * u) * (1 - v) + (N[i, b, c] * (1 - u) + N[a, b, c] * u) * v) * w


@nb.njit(fastmath=True)
def thick(N, x, y, z, t, mist, layer, top, contrast, scale, plumes, wind, clear):
    """Extinction per metre. mist: near the ground, thinning upward from `top` over `layer` metres; plumes: x, y, base z, height, radius at the foot, spread per metre, lean x, lean y, strength."""
    qx, qy, qz = (x - wind[0] * t) / scale, (y - wind[1] * t) / scale, z / (scale * .7) - wind[2] * t / scale
    a = tri(N, qx, qy, qz); b = tri(N, qx * 2.7 + a * .22, qy * 2.7 + .37, qz * 2.7 + a * .3); n = .62 * a + .38 * b; e = min(1., math.exp(-(z - top) / layer)); v = min(1., max(0., (y - clear[0]) / (clear[1] - clear[0]))); d = mist * e * max(0., 1. + contrast * (n - .5) * 2.) * (clear[2] + (1. - clear[2]) * v * v * (3. - 2. * v))
    for i in range(plumes.shape[0]):
        p = plumes[i]; h = z - p[2]
        if h < 0 or h > p[3]: continue
        r = p[4] + p[5] * h; cx = p[0] + p[6] * h ** 1.25 + (a - .5) * r * 1.6; cy = p[1] + p[7] * h ** 1.25 + (b - .5) * r * 1.6; q = ((x - cx) ** 2 + (y - cy) ** 2) / (r * r)
        if q < 6.: d += p[8] * math.exp(-q) * max(0., 2.4 * (n - .30)) * min(1., h / .25) * min(1., (p[3] - h) / (p[3] * .35)) * p[4] / r
    return d


@nb.njit(parallel=True, fastmath=True)
def walk(Z, X0, Y0, W, H, E, R, U, F, lens, M, C, Rs, Us, Fs, half, sun, N, t, mist, layer, top, contrast, scale, plumes, wind, g, iso, near, far, far2, n1, n2, soft, alb, seed, clear):
    h, w = Z.shape; Lsun = np.zeros((h, w), np.float32); Lsky = np.zeros((h, w), np.float32); T = np.ones((h, w), np.float32); m = M.shape[0]; k = 36. / lens
    for y in nb.prange(h):
        np.random.seed(seed * 7919 + y)
        for x in range(w):
            a = ((x + X0 + .5) / W - .5) * k; b = (.5 * H - (y + Y0 + .5)) / W * k; dx = F[0] + a * R[0] + b * U[0]; dy = F[1] + a * R[1] + b * U[1]; dz = F[2] + a * R[2] + b * U[2]; ln = math.sqrt(dx * dx + dy * dy + dz * dz); mu = (dx * sun[0] + dy * sun[1] + dz * sun[2]) / ln
            ph = ((1 - iso) * (1 - g * g) / (1 + g * g - 2 * g * mu) ** 1.5 + iso) / (4 * math.pi); end = Z[y, x]; tr = 1.; ls = 0.; lk = 0.; j = np.random.random()
            for i in range(n1 + n2):
                if i < n1: st = (far - near) / n1; q = near + (i + j) * st
                else: u0 = (i - n1) / n2; u1 = (i + 1 - n1) / n2; r = far2 / far; z0 = far * r ** u0; st = far * r ** u1 - z0; q = z0 + j * st
                if q - st * j > end: break
                if q > end: st *= max(0., (end - (q - st * j)) / st); q = end - .5 * st
                px, py, pz = E[0] + dx * q, E[1] + dy * q, E[2] + dz * q; s = thick(N, px, py, pz, t, mist, layer, top, contrast, scale, plumes, wind, clear)
                if s <= 1e-6: continue
                rx, ry, rz = px - C[0], py - C[1], pz - C[2]; dep = rx * Fs[0] + ry * Fs[1] + rz * Fs[2]; vis = 0.
                for o in range(3):
                    an = 6.2832 * np.random.random(); rr = soft * math.sqrt(np.random.random()); uu = (rx * Rs[0] + ry * Rs[1] + rz * Rs[2] + rr * math.cos(an)) / (2 * half) + .5; vv = .5 - (rx * Us[0] + ry * Us[1] + rz * Us[2] + rr * math.sin(an)) / (2 * half); ii, jj = int(vv * m), int(uu * m)
                    if ii < 0 or jj < 0 or ii >= m or jj >= m or dep < M[ii, jj] + .02: vis += 1 / 3.
                o = s * st * ln; e = math.exp(-o); got = tr * (1 - e) * alb; ls += got * vis * ph; lk += got; tr *= e
            Lsun[y, x] = ls; Lsky[y, x] = lk; T[y, x] = tr
    return Lsun, Lsky, T


def motes(b, where, sunz, n=700, seed=4, box=((-1.5, 1.9), (-2.35, 4.2), (.55, 2.7)), size=(.00025, .0008), fstop=2.4, focus=2.6, sunE=(13., 9.4, 5.6), g=.75, gain=1., avoid=()):
    """Dust and ash in the air: points with the blur the lens gives them, shining only where the sun reaches. Returns light to add."""
    import cv2; d = np.load(where); M = sunz; m = M.shape[0]; W, H = [int(v) for v in d['full']]; x0, x1, y0, y1 = d['border']; h, w = b['z'].shape; rng = np.random.default_rng(seed); X = np.stack([rng.uniform(*q, n) for q in box], -1); r = size[0] * (size[1] / size[0]) ** (rng.random(n) ** 1.6); out = np.zeros((h, w, 3), np.float32); f = float(d['lens']) / 1000.; col = np.array(sunE, np.float32)
    q = X - d['E']; z = q @ d['F']; ok = z > .3; px = (.5 + q @ d['R'] / np.maximum(z, .1) * float(d['lens']) / 36.) * W - round(x0 * W); py = .5 * H - q @ d['U'] / np.maximum(z, .1) * float(d['lens']) / 36. * W - round((1 - y1) * H); k = float(d['lens']) / 36. * W
    c = X - d['C']; uu = ((c @ d['Rs']) / (2 * float(d['half'])) + .5) * m; vv = (.5 - (c @ d['Us']) / (2 * float(d['half']))) * m; dep = c @ d['Fs']; mu = q @ d['sun'] / np.linalg.norm(q, axis=1); ph = (1 - g * g) / (1 + g * g - 2 * g * mu) ** 1.5; shown = 0
    for i in np.nonzero(ok)[0]:
        if not (0 <= uu[i] < m and 0 <= vv[i] < m) or dep[i] > M[int(vv[i]), int(uu[i])] + .01: continue
        cx, cy = px[i], py[i]; coc = f * f / (fstop * (focus - f)) * abs(z[i] - focus) / z[i] / .036 * W * .5; rp = r[i] / z[i] * k; R_ = math.sqrt(rp * rp + coc * coc + .45); a = int(R_ + 3)
        if cx < -a or cy < -a or cx >= w + a or cy >= h + a: continue
        if any(q[0] * W < cx + round(x0 * W) < q[2] * W and q[1] * H < cy + round((1 - y1) * H) < q[3] * H and R_ > .0012 * W for q in avoid): continue      # never a disc of light across a face
        i0, i1, j0, j1 = max(0, int(cy) - a), min(h, int(cy) + a + 1), max(0, int(cx) - a), min(w, int(cx) + a + 1)
        if i0 >= i1 or j0 >= j1: continue
        yy, xx = np.mgrid[i0:i1, j0:j1]; e = np.clip(R_ + .5 - np.hypot(xx + .5 - cx, (yy + .5 - cy)), 0, 1) * (b['z'][i0:i1, j0:j1] > z[i]); out[i0:i1, j0:j1] += (e * (rp * rp) / (R_ * R_) * .16 * ph[i] * gain)[..., None].astype(np.float32) * col; shown += 1
    print('motes in the light', shown, 'of', n); return out


@nb.njit(parallel=True, fastmath=True)
def lensblur(A, C):
    """Spread every point over the disc the lens makes of it (C: radius in pixels), so that the air is blurred exactly as the picture is."""
    h, w, n = A.shape; o = np.empty_like(A); m = int(min(24., C.max()) + 1.5)
    for y in nb.prange(h):
        acc = np.zeros(n)
        for x in range(w):
            acc[:] = 0.; k = 0.
            for j in range(max(0, y - m), min(h, y + m + 1)):
                for i in range(max(0, x - m), min(w, x + m + 1)):
                    r = max(.55, C[j, i]); e = r + .5 - math.sqrt((j - y) ** 2 + (i - x) ** 2)
                    if e <= 0: continue
                    v = min(e, 1.) / (r * r); k += v
                    for c in range(n): acc[c] += v * A[j, i, c]
            for c in range(n): o[y, x, c] = acc[c] / k
    return o


def gather(exr, sunexr, where, out=None, sunE=(5., 3.7, 2.3), sky=(.5, .55, .62), mist=.03, layer=.9, top=1.6, contrast=.7, scale=2.6, plumes=(), wind=(.25, .1, .05), t=0., g=.72, iso=.25, near=.35, far=13., far2=140., n1=52, n2=18, soft=.03, alb=.96, seed=1, blur=1.2, tint=(1, 1, 1), clear=(-9., -8., 1.)):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import finish as F, cv2
    b = F.load(exr); d = np.load(where); M = F.load(sunexr)['z']; M = np.where(M > 1e4, 1e4, M).astype(np.float32); W, H = [int(v) for v in d['full']]; x0, x1, y0, y1 = d['border']; pin = exr[:-4] + '_pin.exr'; Z = np.minimum(F.load(pin)['z'] if os.path.exists(pin) else b['z'], 1e5).astype(np.float32); P = np.array(plumes, float).reshape(-1, 9); f = lambda k: np.ascontiguousarray(d[k], np.float64)
    Ls, Lk, T = walk(Z, round(x0 * W), round((1 - y1) * H), W, H, f('E'), f('R'), f('U'), f('F'), float(d['lens']), M, f('C'), f('Rs'), f('Us'), f('Fs'), float(d['half']), f('sun'), cloudtile(), t, mist, layer, top, contrast, scale, P, np.array(wind, float), g, iso, near, far, far2, n1, n2, soft, alb, seed, np.array(clear, float))
    u = max(.6, W / 1280.); lz = np.log(Z).astype(np.float32); sm = lambda q: cv2.ximgproc.jointBilateralFilter(lz, q, 0, .12, 2.2 * u) if hasattr(cv2, 'ximgproc') else calm(q, lz, blur * u); Ls, Lk, T = sm(Ls), sm(Lk), sm(T)
    L = (Ls[..., None] * np.array(sunE, np.float32) + Lk[..., None] * np.array(sky, np.float32) * np.array(tint, np.float32)).astype(np.float32)
    if 'fstop' in d.files and float(d['fstop']) > 0: f_ = float(d['lens']) / 1000.; fo = float(d['focus']); coc = f_ * f_ / (float(d['fstop']) * (fo - f_)) * np.abs(Z - fo) / Z / .036 * W * .5; q = lensblur(np.dstack([L, T]).astype(np.float32), coc.astype(np.float32)); L, T = q[..., :3], q[..., 3]
    if out: np.savez(out, L=L, T=T)
    return L, T


@nb.njit(parallel=True, fastmath=True)
def calm(q, lz, s):
    """Smooths along surfaces, never across an edge in depth."""
    h, w = q.shape; r = int(3 * s + 1); o = np.empty_like(q)
    for y in nb.prange(h):
        for x in range(w):
            a = 0.; k = 0.; z = lz[y, x]
            for j in range(max(0, y - r), min(h, y + r + 1)):
                for i in range(max(0, x - r), min(w, x + r + 1)): e = (lz[j, i] - z) / .10; v = math.exp(-((j - y) ** 2 + (i - x) ** 2) / (2 * s * s) - e * e); a += v * q[j, i]; k += v
            o[y, x] = a / k
    return o


if __name__ == '__main__': a = sys.argv; gather(a[1], a[2], a[3], a[4], **(json.loads(a[5]) if len(a) > 5 else {}))
