"""Post pipeline for the render:  beauty EXR + depth EXR + camera.json  ->  fog / sun shafts / bloom / ACES / grade / grain -> 1080p scope.

    python film.py still <out_dir> <shot> <frame> <dest.png> [--set key=value ...]
    python film.py shot  <out_dir> <shot> <dest_dir>            (all rendered frames of a shot)

Atmosphere is done here (not in Cycles): depth-based exponential height fog with a forward-scattering sun phase function,
plus screen-space sun shafts.  This is ~5x cheaper than path-traced volumes and fully tweakable after rendering.
"""
import glob
import json
import math
import os
import sys

os.environ.setdefault('OPENCV_IO_ENABLE_OPENEXR', '1')
import cv2
import numpy as np
import OpenEXR

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shotlooks import LOOKS, K  # noqa: E402

cv2.setNumThreads(2)

OUT_W, OUT_H = 1920, 804
CANVAS_W, CANVAS_H = 1920, 1080

DEFAULT = dict(
    exp=1.0, sat=1.05, con=1.08, shadow=(0.0, 0.012, 0.02), hi=(1.03, 1.0, 0.95), bloom=0.9, vig=0.35, streak=0.5, ca=0.0016, grain=0.03, sharp=0.45,
    tb=0.0,        # teal & blue split-tone strength (OFF: the original colour is kept) (cool balance, teal shadows, a touch of warmth kept in the highlights)
    fog=None,      # dict(sigma, H, floor, amb, sun, g, tmax)
    rays=None,     # dict(k, decay, length)
)


# ------------------------------------------------------------------ io
def read_beauty(path):
    img = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if img is None:
        raise RuntimeError('cannot read ' + path)
    img = img[..., :3][..., ::-1].astype(np.float32)
    img = np.nan_to_num(img, nan=0.0, posinf=1e4, neginf=0.0)
    return np.clip(img, 0, 400.0)


def read_depth(path):
    f = OpenEXR.File(path)
    return list(f.channels().values())[0].pixels.astype(np.float32)


def _resolve(v, f):
    if isinstance(v, K):
        fr = [p[0] for p in v]
        vals = [np.array(p[1], np.float32) for p in v]
        out = np.zeros_like(vals[0])
        for c in range(vals[0].size):
            out.flat[c] = np.interp(f, fr, [x.flat[c] for x in vals])
        return float(out) if out.ndim == 0 else tuple(float(x) for x in out)
    if isinstance(v, dict):
        return {k: _resolve(x, f) for k, x in v.items()}
    return v


_N_ANIM = {1: 72, 2: 84, 3: 96, 4: 96, 5: 96, 6: 108, 7: 108}     # animation lengths of the retimed shots (src/retime.py)


def _anim_frame(shot, f):
    """Output frame -> animation frame, for the shots whose action was stretched in time (keyed look values are in animation frames)."""
    if shot not in _N_ANIM:
        return f
    import importlib.util
    sp = importlib.util.spec_from_file_location('retime', os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'src', 'retime.py'))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    pts, _ = m.knots(shot, _N_ANIM[shot])
    return float(np.interp(f, [p[1] for p in pts], [p[0] for p in pts]))


def look_for(shot, over=None, f=1):
    d = dict(DEFAULT)
    d.update(LOOKS.get(shot, {}))
    if over:
        d.update(over)
    fa = _anim_frame(shot, f)
    return {k: _resolve(v, fa) for k, v in d.items()}


def rain_overlay(img, f, amount, seed=3):
    """Falling rain streaks drawn at output resolution: three depth layers, advancing consistently frame to frame."""
    if amount <= 0.01:
        return img
    h, w = img.shape[:2]
    rng = np.random.default_rng(seed)
    lum = cv2.GaussianBlur(img.mean(-1), (0, 0), 6.0)
    layers = []
    for (n, lmin, lmax, spd, th, br, bl) in ((1100, 26, 46, 26.0, 1, 0.16, 0.5), (420, 55, 95, 46.0, 1, 0.22, 0.7), (70, 150, 250, 90.0, 2, 0.30, 1.6)):
        out = np.zeros((h, w), np.float32)
        x0 = rng.random(n) * (w + 400) - 200
        y0 = rng.random(n) * h
        L = rng.uniform(lmin, lmax, n)
        k = rng.uniform(0.7, 1.3, n)
        a = rng.uniform(0.5, 1.0, n)
        for i in range(n):
            y = (y0[i] + spd * k[i] * f) % (h + L[i]) - L[i]
            x = x0[i] + 0.16 * (y0[i] + spd * k[i] * f)
            x = (x + 200) % (w + 400) - 200
            cv2.line(out, (int(x), int(y)), (int(x + 0.16 * L[i]), int(y + L[i])), float(br * a[i]), th, cv2.LINE_AA)
        layers.append(cv2.GaussianBlur(out, (0, 0), bl))
    tot = layers[0] + layers[1] + layers[2]
    gain = 0.30 + 0.9 * np.clip(lum, 0, 1.0)
    return np.clip(img + (tot * gain * amount)[..., None] * np.array([0.82, 0.9, 1.0], np.float32), 0, 1)


# ------------------------------------------------------------------ geometry
def ray_dirs(cj, f, W, H):
    fr = cj['frames'][f - 1]
    R = np.array(fr['R'], np.float32)                 # columns: cam x (right), y (up), z (back)
    half = cj['sensor'] / 2.0
    fl = fr['lens']
    xs = (np.arange(W, dtype=np.float32) + 0.5) / W * 2 - 1
    ys = 1 - (np.arange(H, dtype=np.float32) + 0.5) / H * 2
    cx = xs[None, :] * half / fl
    cy = ys[:, None] * half / fl * (H / W)
    d_cam = np.stack([np.broadcast_to(cx, (H, W)), np.broadcast_to(cy, (H, W)), -np.ones((H, W), np.float32)], -1)
    d_cam /= np.linalg.norm(d_cam, axis=-1, keepdims=True)
    d = d_cam @ R.T
    fwd = -R[:, 2]
    return d, fwd, np.array(fr['pos'], np.float32)


def hg(cos_t, g):
    return (1 - g * g) / np.power(np.maximum(1 + g * g - 2 * g * cos_t, 1e-4), 1.5)   # 4*pi-normalised: isotropic = 1


# ------------------------------------------------------------------ atmosphere
def _norm_blur(img, mask, sigma):
    """Colour of the nearest pure region: Gaussian blur of the masked image normalised by the blurred mask."""
    m = mask.astype(np.float32)
    num = cv2.GaussianBlur(img * m[..., None], (0, 0), sigma)
    den = cv2.GaussianBlur(m, (0, 0), sigma)[..., None]
    return num / np.maximum(den, 1e-4), den[..., 0]


_LW = np.array([0.2126, 0.7152, 0.0722], np.float32)
_TEAL = np.array([0.56, 0.98, 1.34], np.float32)
_TEAL = _TEAL / float(_TEAL @ _LW)


def cool_vec(c, k):
    """Pull a colour (or an image) towards teal-blue, keeping its luminance."""
    c = np.asarray(c, np.float32)
    k = float(min(max(k, 0.0), 1.0))
    lum = (c @ _LW)[..., None] if c.ndim > 1 else np.float32(c @ _LW)
    return c * (1 - k) + lum * _TEAL * k


def cool_fog(A, tb):
    k = 0.9 * tb
    return dict(A, amb=tuple(float(x) for x in cool_vec(A['amb'], k)), sun=tuple(float(x) for x in cool_vec(A['sun'], k * 0.9)), cool=k)


def _sstep(x, a, b):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def sky_coverage(img, depth):
    """Soft sky coverage, estimated sky colour and an edge-cleaned beauty.

    The depth pass is point-sampled (binary: surface depth or ~1e10 for sky, with a pixel-level jagged boundary) while the beauty has an
    out-of-focus edge of anything from 1 to 12 px.  The edge position is known from the mask; the edge *width* is fitted from the beauty:
    the mask is blurred with a few candidate widths and the one that best reproduces the beauty (mix of the nearest pure sky and pure
    surface colours) wins.  Where the fitted edge is wide (a defocused horizon / building) the ramp carries no detail, so it is rebuilt as
    coverage*sky + (1-coverage)*extrapolated-surface: smooth, monotone, no jagged or pale rims.  Sharp (in-focus) edges keep the beauty."""
    sky = cv2.medianBlur((depth > 1e8).astype(np.uint8), 5) > 0      # grazing terrain rays near a horizon miss pixel by pixel: drop that flicker
    sk8 = sky.astype(np.uint8)
    skf = sky.astype(np.float32)
    band = cv2.dilate(sk8, np.ones((31, 31), np.uint8)) != cv2.erode(sk8, np.ones((31, 31), np.uint8))
    pure_s = cv2.erode(sk8, np.ones((29, 29), np.uint8)) > 0
    pure_b = cv2.dilate(sk8, np.ones((29, 29), np.uint8)) == 0
    sky_c, ds = _norm_blur(img, pure_s, 8.0)
    bld_c, db = _norm_blur(img, pure_b, 8.0)
    conf = _sstep(np.minimum(ds, db), 0.03, 0.12)
    ok = (ds > 2e-3) & (db > 2e-3)
    sigmas = (0.7, 1.6, 3.0, 4.6, 6.5)
    errs, alps = [], []
    for sg in sigmas:
        al = cv2.GaussianBlur(skf, (0, 0), sg)
        pred = al[..., None] * sky_c + (1 - al[..., None]) * bld_c
        e = ((img - pred) ** 2).sum(-1) / (1e-3 + (img ** 2).sum(-1) * 0.1 + 0.02)
        errs.append(cv2.GaussianBlur(e, (0, 0), 5.0))
        alps.append(al)
    errs = np.stack(errs, 0)
    alps = np.stack(alps, 0)
    idx = errs.argmin(0)
    a_fit = cv2.GaussianBlur(np.take_along_axis(alps, idx[None], 0)[0], (0, 0), 0.8)
    sg_map = cv2.GaussianBlur(np.array(sigmas, np.float32)[idx], (0, 0), 3.0)
    soft = cv2.GaussianBlur(skf, (0, 0), 1.6)
    alpha = np.where(band & ok, a_fit, np.where(band, soft, skf)).astype(np.float32)
    sky_col = np.where((band & ok)[..., None], sky_c, img)
    # defocused ramp (fitted width >= ~2 px): rebuilt in apply_fog as a clean mix of the two fogged sides
    w_ramp = (_sstep(sg_map, 1.9, 3.4) * _sstep(np.minimum(alpha, 1 - alpha), 0.0, 0.08) * (band & ok))[..., None].astype(np.float32)
    return alpha, sky_col, sky, img, bld_c, w_ramp


def apply_fog(img, depth, dirs, fwd, pos, sun, A):
    """Depth-based exponential height fog with a forward-scattering sun phase function (sky is fogged with the far transmittance)."""
    alpha, sky_col, sky, img, bld_c, w_ramp = sky_coverage(img, depth)
    sky_col0 = sky_col
    if A.get('cool'):
        sky_col = cool_vec(sky_col, A['cool'])
    rawsky = depth > 1e8
    real = np.where(rawsky, np.float32(3e4), depth).astype(np.float32)
    near = cv2.erode(real, np.ones((9, 9), np.uint8))            # nearest real surface depth within 4 px
    d_est = np.where(rawsky, np.minimum(near, 3e4), depth)
    cosang = np.maximum(dirs @ fwd, 0.05)
    H = A['H']
    k = dirs[..., 2] / H
    ks = np.where(np.abs(k) < 1e-6, 1e-6, k)
    h0 = max(float(pos[2]), 0.0)

    def trans(dd):
        t = np.minimum(dd / cosang, A.get('tmax', 20000.0))
        tau = A['sigma'] * math.exp(-h0 / H) * (1 - np.exp(-ks * t)) / ks + A.get('floor', 0.0) * t
        return np.exp(-tau)

    T_b = trans(d_est).astype(np.float32)[..., None]
    # out-of-focus silhouettes: the point-sampled depth flips pixel by pixel between the near and the far surface, which made the fog
    # sparkle along such edges.  In the depth-discontinuity zone use a smoothed transmittance instead.
    lg = np.log(np.maximum(np.minimum(d_est, 3e4), 1e-3)).astype(np.float32)
    k7 = np.ones((7, 7), np.uint8)
    zone = ((cv2.dilate(lg, k7) - cv2.erode(lg, k7)) > 0.30).astype(np.float32)
    zone = cv2.GaussianBlur(cv2.dilate(zone, np.ones((5, 5), np.uint8)), (0, 0), 2.0)[..., None]
    T_b = T_b * (1 - zone) + cv2.GaussianBlur(T_b[..., 0], (0, 0), 2.4)[..., None] * zone
    T_s = trans(np.full_like(d_est, A.get('tmax', 20000.0))).astype(np.float32)[..., None]
    a3 = alpha[..., None]
    sky_part = a3 * sky_col
    # the surface part is what is left after removing the ORIGINAL sky colour.  Where that over-subtracts (the sky near a horizon is darker
    # and of a different hue than the sky colour sampled further up, so some channels go negative: a purple/blue line) fall back to the
    # colour-consistent estimate (1-a) * extrapolated surface colour instead of clamping channel by channel.
    rem = img - a3 * sky_col0
    bad = _sstep(-rem.min(-1, keepdims=True) / (img.mean(-1, keepdims=True) + 1e-3), 0.0, 0.12)
    bld_part = np.maximum(rem, 0.0) * (1 - bad) + (1 - a3) * bld_c * bad
    T = (1 - a3) * T_b + a3 * T_s
    cs = dirs @ sun
    ph = hg(cs, A.get('g', 0.6))[..., None]
    amb = np.array(A['amb'], np.float32)
    sc_ = np.array(A['sun'], np.float32)
    fogc = amb + sc_ * ph
    out = bld_part * T_b + sky_part * T_s + fogc * (1 - T)
    if float(w_ramp.max()) > 0.0:
        m = (~sky).astype(np.float32)
        tb_ext = (cv2.GaussianBlur(T_b[..., 0] * m, (0, 0), 6.0) / np.maximum(cv2.GaussianBlur(m, (0, 0), 6.0), 1e-4))[..., None]
        tb_ext = np.where(cv2.GaussianBlur(m, (0, 0), 6.0)[..., None] > 1e-3, tb_ext, T_b)
        s_out = sky_col * T_s + fogc * (1 - T_s)
        b_out = bld_c * tb_ext + fogc * (1 - tb_ext)
        syn = a3 * s_out + (1 - a3) * b_out
        out = out * (1 - w_ramp) + syn * w_ramp
    sk8 = sky.astype(np.uint8)
    # The coverage estimate can still be off on wide out-of-focus ramps, and the sky part is much brighter than a backlit surface, so
    # a small error shows as a pale (or dark) rim.  Physically an edge pixel is a mix of the two sides: clamp it, per channel, to the
    # range spanned by the nearest pure sky pixels and pure surface pixels (both already fogged).
    pure_s = cv2.erode(sk8, np.ones((9, 9), np.uint8)) > 0
    pure_b = cv2.dilate(sk8, np.ones((9, 9), np.uint8)) == 0
    reach = np.ones((41, 41), np.uint8)
    o32 = out.astype(np.float32)
    big = np.float32(1e9)
    ms, mb = pure_s[..., None], pure_b[..., None]
    hi_s = cv2.dilate(np.where(ms, o32, 0.0).astype(np.float32), reach)
    hi_b = cv2.dilate(np.where(mb, o32, 0.0).astype(np.float32), reach)
    lo_s = cv2.erode(np.where(ms, o32, big).astype(np.float32), reach)
    lo_b = cv2.erode(np.where(mb, o32, big).astype(np.float32), reach)
    both = (hi_s.max(-1, keepdims=True) > 0.0) & (hi_b.max(-1, keepdims=True) > 0.0)       # thin limbs / slivers have no pure interior: not clamped here
    hi = np.maximum(hi_s, hi_b)
    lo = np.minimum(lo_s, lo_b)
    band = cv2.dilate(sk8, np.ones((35, 35), np.uint8)) != cv2.erode(sk8, np.ones((35, 35), np.uint8))
    out = np.where(band[..., None] & both, np.minimum(np.maximum(out, lo), hi), out)
    # always: the thin-edge fallback, an upper clamp to the local maximum of the pure pixels next to the edge (no lower one: it blackened slivers)
    nb7 = cv2.dilate(sk8, np.ones((7, 7), np.uint8)) != cv2.erode(sk8, np.ones((7, 7), np.uint8))
    lim = cv2.dilate(np.where((~nb7)[..., None], out, 0.0).astype(np.float32), np.ones((9, 9), np.uint8))
    okl = lim.max(-1, keepdims=True) > 0.0
    out = np.where(nb7[..., None] & okl, np.minimum(out, lim * 1.05), out)
    wide = cv2.dilate(sk8, np.ones((5, 5), np.uint8)) != cv2.erode(sk8, np.ones((5, 5), np.uint8))
    med = cv2.medianBlur(out.astype(np.float32), 3)       # point-sampled depth => isolated mis-classified edge pixels
    out = np.where(wide[..., None], med, out)
    return out, T[..., 0]


def sun_screen(cj, f, sun, W, H):
    fr = cj['frames'][f - 1]
    R = np.array(fr['R'], np.float32)
    dc = R.T @ sun
    if dc[2] >= -1e-3:
        return None
    half = cj['sensor'] / 2.0
    fl = fr['lens']
    x = dc[0] / -dc[2] * fl / half
    y = dc[1] / -dc[2] * fl / half * (W / H)
    return ((x + 1) * 0.5 * W, (1 - y) * 0.5 * H)


def god_rays(img, depth, sun_xy, A, T=None):
    """Screen-space sun shafts: radial accumulation of bright sky from the sun's screen position."""
    h, w = img.shape[:2]
    sc = 0.5
    sky = (depth > 1e8).astype(np.float32)[..., None]
    src = np.minimum(img * sky, 12.0)
    lum = src.max(-1, keepdims=True)
    src = src * np.clip(lum - 0.6, 0, None) / np.maximum(lum, 1e-4)
    src = cv2.resize(src, (int(w * sc), int(h * sc)), interpolation=cv2.INTER_AREA)
    cx, cy = sun_xy[0] * sc, sun_xy[1] * sc
    N = A.get('n', 36)
    length = A.get('length', 0.85)
    decay = A.get('decay', 0.955)
    acc = np.zeros_like(src)
    wsum = 0.0
    for i in range(1, N + 1):
        s = 1 - length * i / N
        M = np.array([[s, 0, cx * (1 - s)], [0, s, cy * (1 - s)]], np.float32)
        wgt = decay ** i
        acc += cv2.warpAffine(src, M, (src.shape[1], src.shape[0]), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT) * wgt
        wsum += wgt
    acc /= max(wsum, 1e-3)
    acc = cv2.GaussianBlur(acc, (0, 0), 2.0)
    acc = cv2.resize(acc, (w, h), interpolation=cv2.INTER_LINEAR)
    tint = np.array(A.get('tint', (1.0, 0.72, 0.42)), np.float32)
    # shafts fall off with distance from the sun on screen
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.sqrt((xx - sun_xy[0]) ** 2 + (yy - sun_xy[1]) ** 2) / w
    fall = np.exp(-r * A.get('fall', 2.2))[..., None]
    occ = (1 - sky) * 0.0 + 1.0
    return acc * tint * A['k'] * fall * occ


# ------------------------------------------------------------------ glow / tonemap / grade
def _blur(img, s):
    k = int(s * 3) * 2 + 1
    return cv2.GaussianBlur(img, (k, k), s, borderType=cv2.BORDER_REFLECT)


def bloom(img, amount=1.0, streak=0.5, tb=0.0):
    h, w = img.shape[:2]
    small = cv2.resize(img, (w // 2, h // 2), interpolation=cv2.INTER_AREA)
    hi = np.minimum(np.maximum(small - 0.9, 0), 40.0)
    g = (_blur(hi, 3) * 0.30 + _blur(hi, 10) * 0.30 + _blur(hi, 28) * 0.28 + _blur(hi, 70) * 0.22)
    hal = _blur(np.maximum(small - 1.6, 0), 14) * cool_vec(np.array([1.0, 0.38, 0.14], np.float32), 0.8 * tb)
    st = np.minimum(np.maximum(small - 3.0, 0), 40.0)
    k = max(3, int(w * 0.30) | 1)
    stk = cv2.blur(cv2.GaussianBlur(st, (0, 0), 2.0), (k, 1)) * np.array([0.55, 0.75, 1.0], np.float32)
    add = g * 0.55 * amount + hal * 0.35 * amount + stk * 3.0 * streak * 0.0
    return img + cv2.resize(add, (w, h), interpolation=cv2.INTER_LINEAR)


def aces(x):
    m_in = np.array([[0.59719, 0.35458, 0.04823], [0.07600, 0.90834, 0.01566], [0.02840, 0.13383, 0.83777]], np.float32)
    m_out = np.array([[1.60475, -0.53108, -0.07367], [-0.10208, 1.10813, -0.00605], [-0.00327, -0.07276, 1.07602]], np.float32)
    v = x @ m_in.T
    v = (v * (v + 0.0245786) - 0.000090537) / (v * (0.983729 * v + 0.4329510) + 0.238081)
    return np.clip(v @ m_out.T, 0, 1)


def srgb(x):
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(np.maximum(x, 1e-8), 1 / 2.4) - 0.055)


def teal_blue(y, s):
    """Teal-and-blue overall: the whole picture is pulled to a cool balance (orange skies go pale peach-grey / blue-teal), shadows sink
    into deep teal-blue, only the very brightest lights keep a trace of warmth so lamps and sun still read as light sources."""
    if s <= 1e-4:
        return y
    lum = np.clip((y * np.array([0.2126, 0.7152, 0.0722], np.float32)).sum(-1, keepdims=True), 0.0, 1.0)
    sh = (1.0 - lum) ** 2.0
    top = lum ** 6.0
    cool = np.array([0.88, 1.00, 1.11], np.float32) - 1.0
    shade = np.array([0.72, 1.05, 1.22], np.float32) - 1.0
    warm = np.array([1.06, 1.0, 0.94], np.float32) - 1.0
    m = 1.0 + s * (cool * (1.0 - 0.85 * top) + shade * sh * 0.6 + warm * top * 0.8)
    return np.clip(y * m, 0, 1)


def grade(x, L):
    h, w = x.shape[:2]
    ca = L.get('ca', 0.0)
    if ca > 0:
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        cx, cy = w / 2, h / 2
        for ch, s in ((0, 1 + ca), (2, 1 - ca)):
            x[..., ch] = cv2.remap(x[..., ch], (xx - cx) / s + cx, (yy - cy) / s + cy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    y = srgb(aces(x))
    y = (y - 0.5) * L['con'] + 0.5
    lum = (y * np.array([0.2126, 0.7152, 0.0722], np.float32)).sum(-1, keepdims=True)
    y = lum + (y - lum) * L['sat']
    sh = np.array(L['shadow'], np.float32)
    hi = np.array(L['hi'], np.float32)
    y = y + sh * (1 - lum) ** 2
    y = y * (1 + (hi - 1) * lum)
    y = teal_blue(y, L.get('tb', 0.0))
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
    y = y * (1 - L['vig'] * np.clip(r - 0.35, 0, 1) ** 1.6)[..., None]
    return np.clip(y, 0, 1)


def finish(y, seed=0, grain=0.03, rain=0.0, frame=1, sharp=0.45):
    img = cv2.resize(y, (OUT_W, OUT_H), interpolation=cv2.INTER_CUBIC)
    if sharp > 0:
        bl = cv2.GaussianBlur(img, (0, 0), 1.1)
        img = np.clip(img + (img - bl) * sharp, 0, 1)
    if rain > 0.01:
        img = rain_overlay(img, frame, rain)
    rng = np.random.default_rng(seed)
    n = cv2.GaussianBlur(rng.standard_normal((OUT_H, OUT_W)).astype(np.float32), (0, 0), 0.75)[..., None] * 1.9
    lum = img.mean(-1, keepdims=True)
    img = np.clip(img + n * grain * (1.25 - lum), 0, 1)
    canvas = np.zeros((CANVAS_H, CANVAS_W, 3), np.float32)
    y0 = (CANVAS_H - OUT_H) // 2
    canvas[y0:y0 + OUT_H] = img
    return (canvas * 255 + 0.5).astype(np.uint8)


# ------------------------------------------------------------------ frame pipeline
def process(out_dir, shot, f, over=None, seed=0, cj=None):
    L = look_for(shot, over, f)
    sd = os.path.join(out_dir, f's{shot:02d}')
    cj = cj or json.load(open(os.path.join(sd, 'camera.json')))
    p = os.path.join(sd, f'f_{f:04d}.exr')
    if not os.path.exists(p):
        p = os.path.join(sd, f'still_{f:04d}.exr')
    img = read_beauty(p)
    zp = os.path.join(sd, f'z_D{f:04d}.exr')
    depth = read_depth(zp) if os.path.exists(zp) else None
    h, w = img.shape[:2]
    fr = cj['frames'][f - 1] if 'frames' in cj and f - 1 < len(cj['frames']) else {}
    sun = np.array(fr.get('sun', cj.get('sun', [0, 1, 0.1])), np.float32)
    if L['fog'] and 'fog_amb' in fr:                      # time-lapse shots: fog colour follows the time of day
        L['fog'] = dict(L['fog'], amb=tuple(fr['fog_amb']), sun=tuple(fr['fog_sun']))
    if L['rays'] and 'rays' in fr:
        L['rays'] = dict(L['rays'], k=L['rays']['k'] * float(fr['rays']))
    if L['fog']:
        L['fog'] = cool_fog(L['fog'], L.get('tb', 0.0))
    if L['rays']:
        L['rays'] = dict(L['rays'], tint=tuple(float(x) for x in cool_vec(L['rays']['tint'], 0.55 * L.get('tb', 0.0))))
    if depth is not None and L['fog']:
        dirs, fwd, pos = ray_dirs(cj, f, w, h)
        img, T = apply_fog(img, depth, dirs, fwd, pos, sun, L['fog'])
    x = img * L['exp']
    if depth is not None and L['rays'] and L['rays']['k'] > 1e-3:
        sxy = sun_screen(cj, f, sun, w, h)
        if sxy is not None:
            x = x + god_rays(img * L['exp'], depth, sxy, L['rays'])
    x = bloom(x, L['bloom'], L['streak'], L.get('tb', 0.0))
    y = grade(x, L)
    return finish(y, seed + f * 7919, L['grain'], L.get('rain') or 0.0, f, L.get('sharp', 0.45))


def _cli():
    a = sys.argv[1:]
    cmd = a.pop(0)
    over = {}
    if '--set' in a:
        i = a.index('--set')
        for kv in a[i + 1:]:
            k, v = kv.split('=')
            over[k] = json.loads(v)
        a = a[:i]
    if cmd == 'still':
        out, shot, f, dest = a[0], int(a[1]), int(a[2]), a[3]
        img = process(out, shot, f, over)
        cv2.imwrite(dest, img[..., ::-1])
    elif cmd == 'shot':
        out, shot, dest = a[0], int(a[1]), a[2]
        os.makedirs(dest, exist_ok=True)
        fs = sorted(int(os.path.basename(p)[2:6]) for p in glob.glob(os.path.join(out, f's{shot:02d}', 'f_*.exr')))
        for f in fs:
            img = process(out, shot, f, over)
            cv2.imwrite(os.path.join(dest, f'p_{f:04d}.png'), img[..., ::-1])


if __name__ == '__main__':
    _cli()
