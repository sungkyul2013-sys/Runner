"""Procedural 'news footage' for the prologue TV (no stock images, no real places, no real news brands).

    python post/prologue_tv.py [--out assets/gen/tv] [--frames 0-155]

t = 0..155 (24 fps), 800x600 (4:3 CRT):
    0-57   telephoto skyline at dusk, a distant mushroom cloud boils up; live-news chrome on top (LIVE, camera readout, headline plate, scrolling ticker)
   58-59   signal tears
   60-79   wide shot, the shock front and a dust wall sweep the city
   80-95   a rooftop siren tower against a blood-red sky
   96-131  air-raid alert: black picture, small warning mark, red title and white instructions only (no news chrome), countdown embedded in the last line
  132-135  00:00, colour-bars glitch, white-out
  136-155  static, collapse to a dot, dead glass
Everything is wrapped in a violent, bursty signal-glitch layer (line tearing, RGB split, vertical roll, macro-blocks, snow, tracking noise) that grows towards the end.
"""
import argparse
import math
import os

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

cv2.setNumThreads(2)
W, H = 800, 600
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KO = os.path.join(HERE, 'assets', 'fonts', 'BlackHanSans-ko.ttf')
NUM = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'
if not os.path.exists(NUM):
    NUM = '/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf'
SEED = 11
_C = {}


# ------------------------------------------------------------------------------------------------------------ helpers
def sm(a, b, x):
    t = np.clip((x - a) / (b - a + 1e-9), 0, 1)
    return t * t * (3 - 2 * t)


def blur(img, s):
    return cv2.GaussianBlur(img, (0, 0), s)


def sky_grad(h, w, stops):
    y = np.linspace(0, 1, h, dtype=np.float32)
    cols = np.array([c for _, c in stops], np.float32)
    pos = np.array([p for p, _ in stops], np.float32)
    img = np.stack([np.interp(y, pos, cols[:, i]) for i in range(3)], -1)
    return np.repeat(img[:, None, :], w, axis=1).astype(np.float32)


def fbm(h, w, scales, weights, seed, shift=(0.0, 0.0), res=2):
    """Cheap fractal noise: random grids warped (cubic) to a half-resolution field, then upscaled."""
    hh, ww = h // res, w // res
    out = np.zeros((hh, ww), np.float32)
    for k, (s, wt) in enumerate(zip(scales, weights)):
        rng = np.random.default_rng(seed * 131 + k)
        sh, sw = max(2, int(hh / s)), max(2, int(ww / s))
        base = rng.random((sh + 4, sw + 4)).astype(np.float32)
        M = np.float32([[ww / sw, 0, shift[1] / res - 2 * ww / sw], [0, hh / sh, shift[0] / res - 2 * hh / sh]])
        out += wt * cv2.warpAffine(base, M, (ww, hh), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REFLECT)
    out -= out.min()
    out /= out.max() + 1e-6
    return cv2.resize(out, (w, h), interpolation=cv2.INTER_CUBIC)


YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)


# ------------------------------------------------------------------------------------------------------------ the city (cached layers)
def _city():
    if 'city' in _C:
        return _C['city']
    rng = np.random.default_rng(5)
    layers = []
    for li, (hmin, hmax, wmin, wmax) in enumerate(((0.03, 0.10, 8, 26), (0.05, 0.14, 12, 34), (0.07, 0.22, 20, 54))):
        m = np.zeros((H, W), np.float32)
        win = np.zeros((H, W), np.float32)
        x = -20
        top_y = int(0.72 * H + (li - 0.4) * 6)
        while x < W + 40:
            w = rng.uniform(wmin, wmax)
            hh = rng.uniform(hmin, hmax)
            y0 = int(top_y - hh * H)
            cv2.rectangle(m, (int(x), y0), (int(x + w), H), 1.0, -1)
            if rng.random() < 0.4:                                                   # antenna / setback
                cv2.rectangle(m, (int(x + w * 0.4), y0 - int(rng.uniform(4, 16))), (int(x + w * 0.6), y0), 1.0, -1)
            if li >= 1:
                step_y, step_x = (6 if li == 1 else 8), (5 if li == 1 else 7)
                for wy in range(y0 + 5, top_y, step_y):
                    for wx in range(int(x) + 3, int(x + w) - 3, step_x):
                        if rng.random() < 0.34:
                            win[wy:wy + 2, wx:wx + 2] = rng.uniform(0.4, 1.0)
            x += w * rng.uniform(0.85, 1.05)
        layers.append((cv2.GaussianBlur(m, (0, 0), 0.6), win))
    _C['city'] = layers
    _C['sky'] = sky_grad(H, W, [(0.0, (0.04, 0.05, 0.14)), (0.28, (0.20, 0.12, 0.27)), (0.52, (0.62, 0.27, 0.20)), (0.70, (1.0, 0.58, 0.22)), (1.0, (0.30, 0.14, 0.09))])
    return layers


def scene_skyline(t, g=None, zoom=1.0, pan=0.0, shock=0.0, seed=SEED):
    layers = _city()
    if g is None:
        g = 0.55 + 0.45 * min(1.0, t / 58.0)
    hz = 0.72
    base_y = hz * H
    img = _C['sky'].copy()
    n1 = fbm(H, W, (64, 28, 13), (1.0, 0.6, 0.3), seed, shift=(-t * 0.8, t * 0.25))
    n2 = fbm(H, W, (96, 38, 16), (1.0, 0.6, 0.3), seed + 1, shift=(-t * 1.1, 0.0))
    cx = 0.60 * W
    stem_h = 0.46 * H * g
    cap_c = (cx, base_y - stem_h)
    cap_rx, cap_ry = 0.20 * W * g, 0.105 * H * g
    sy = (base_y - YY) / max(stem_h, 1)
    stem_w = (0.034 * W + 0.046 * W * np.clip(sy, 0, 1.2) ** 1.4) * g
    stem = sm(1.0, 0.55, np.abs(XX - cx + (n2 - 0.5) * 26) / (stem_w + 1e-3)) * sm(-0.02, 0.05, sy) * sm(1.15, 0.9, sy)
    dx = (XX - cap_c[0] + (n1 - 0.5) * 30) / cap_rx
    dy = (YY - cap_c[1] + (n2 - 0.5) * 18) / cap_ry
    r_cap = np.sqrt(dx * dx + dy * dy)
    cap = sm(1.0, 0.5, r_cap)
    ring = sm(0.45, 0.0, np.abs(r_cap - 0.82)) * 0.8 * sm(0.0, 0.6, g)                 # the rolling torus
    skirt = sm(1.0, 0.6, np.sqrt((dx * 1.3) ** 2 + ((dy - 0.95) * 2.2) ** 2)) * 0.8
    base_cloud = sm(1.0, 0.2, np.abs(XX - cx) / (0.11 * W * g)) * sm(0.0, 0.04, (base_y - YY) / H) * sm(0.11, 0.02, (base_y - YY) / H)
    dens = np.maximum.reduce([stem, cap, skirt * 0.6, base_cloud * 0.9, ring * 0.6])
    dens = np.clip(dens * (0.70 + 1.1 * n1) * 1.3, 0, 1) ** 0.8
    # lighting: the cloud is lit by the fire below (bump shading from the density gradient) and rim-lit by the sky
    ds = blur(dens, 4.0)
    gx, gy = cv2.Sobel(ds, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(ds, cv2.CV_32F, 0, 1, ksize=3)
    up_lit = np.clip(0.5 + gy * 2.2, 0, 1)
    rim = np.clip(-(gx * 0.6 * np.sign(XX - cx) + gy * 1.0) * 3.0, 0, 1)
    height_f = np.clip((base_y - YY) / (stem_h + cap_ry * 1.5), 0, 1)
    fire = np.clip(1.32 - height_f * 1.25 + 0.45 * (n2 - 0.5) + 0.35 * up_lit, 0, 1) ** 1.25
    smoke = np.array([0.07, 0.045, 0.05], np.float32)
    orange = np.array([1.0, 0.46, 0.12], np.float32)
    hot = np.array([1.0, 0.86, 0.55], np.float32)
    top = np.array([0.38, 0.24, 0.24], np.float32)
    col = smoke * (1 - height_f[..., None]) + top * height_f[..., None]
    col = col * (1 - fire[..., None]) + orange * fire[..., None] * (0.75 + 0.9 * n1[..., None])
    col = col + hot * (np.clip(fire - 0.78, 0, 1) * 2.0)[..., None] * (1 - height_f[..., None])
    col = col + np.array([0.9, 0.55, 0.35], np.float32) * rim[..., None] * 0.6
    glow = np.exp(-(((XX - cx) / (0.26 * W)) ** 2 + ((YY - (base_y - stem_h * 0.30)) / (0.22 * H)) ** 2))
    img = img + glow[..., None] * np.array([0.70, 0.30, 0.09], np.float32) * (0.45 + 0.55 * g)
    dens = blur(dens, 1.2)
    img = img * (1 - dens[..., None]) + col * dens[..., None]
    fb = np.exp(-(((XX - cx) / (0.07 * W * g + 4)) ** 2 + ((YY - (base_y - 6)) / (0.045 * H * g + 3)) ** 2))
    img = img + fb[..., None] * np.array([1.0, 0.82, 0.5], np.float32) * 1.4
    # city layers (hazed towards the horizon colour) with flickering lit windows
    horizon = np.array([1.0, 0.56, 0.20], np.float32)
    flick = 0.82 + 0.18 * np.sin(t * 0.9 + np.arange(W)[None, :] * 0.37)
    for li, (m, win) in enumerate(layers):
        haze = [0.62, 0.38, 0.16][li]
        sil = np.array([0.09, 0.065, 0.10], np.float32) * (0.6 + 0.5 * li) * (1 - haze) + horizon * haze * 0.30
        img = img * (1 - m[..., None]) + sil * m[..., None]
        img += (win * m * flick)[..., None] * np.array([1.0, 0.70, 0.32], np.float32) * (0.35 + 0.30 * li) * (1.0 - 0.55 * shock)
    # shock front: a bright arc racing across the ground, with a dust wall behind it
    if shock > 0:
        r = shock * W * 1.05
        dist = np.hypot(XX - cx, (YY - base_y) * 3.2)
        arc = np.exp(-((dist - r) / 5.0) ** 2)
        img = img + arc[..., None] * np.array([1.0, 0.85, 0.62], np.float32) * (1.0 - 0.5 * shock) * 1.1
        dust = sm(r + 6, r - 140, dist) * sm(base_y - 130, base_y + 20, YY) * (0.6 + 0.6 * n1)
        img = img * (1 - 0.65 * dust[..., None]) + np.array([0.34, 0.2, 0.12], np.float32) * dust[..., None] * 0.65
    # heat shimmer along the horizon
    band = np.exp(-((YY[:, :1] - base_y) / 38.0) ** 2).astype(np.float32)
    dxs = (np.sin(YY * 0.25 + t * 0.9) * 1.9 + np.sin(YY * 0.07 - t * 0.5) * 1.7) * band
    img = cv2.remap(img, (XX + dxs).astype(np.float32), YY, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    par = np.zeros((H, W), np.float32)
    cv2.rectangle(par, (0, int(H * 0.935)), (W, H), 1.0, -1)
    img = img * (1 - par[..., None]) + np.array([0.018, 0.018, 0.03], np.float32) * par[..., None]
    if zoom != 1.0 or pan != 0.0:
        M = np.float32([[zoom, 0, (1 - zoom) * cx + pan], [0, zoom, (1 - zoom) * base_y]])
        img = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    return img


# ------------------------------------------------------------------------------------------------------------ siren tower
def scene_siren(t, seed=SEED + 7):
    if 'siren' not in _C:
        img = sky_grad(H, W, [(0.0, (0.10, 0.02, 0.05)), (0.35, (0.55, 0.07, 0.07)), (0.62, (1.0, 0.30, 0.10)), (0.70, (0.55, 0.12, 0.06)), (1.0, (0.03, 0.02, 0.03))])
        sun = np.exp(-(((XX - 0.72 * W) / 90.0) ** 2 + ((YY - 0.60 * H) / 74.0) ** 2))
        img += sun[..., None] * np.array([1.0, 0.5, 0.15], np.float32) * 1.0
        sil = np.zeros((H, W), np.float32)
        rng = np.random.default_rng(seed)
        x = 0
        while x < W:
            w = int(rng.integers(30, 90))
            hh = int(rng.integers(int(H * 0.08), int(H * 0.22)))
            cv2.rectangle(sil, (x, int(H * 0.72 - hh)), (x + w, H), 1.0, -1)
            x += w
        img = img * (1 - sil[..., None]) + np.array([0.05, 0.02, 0.03], np.float32) * sil[..., None]
        tw = np.zeros((H, W), np.float32)
        bx, by, top_y = int(0.34 * W), int(H * 0.99), int(H * 0.15)
        for side in (-1, 1):
            cv2.line(tw, (bx + side * 56, by), (bx + side * 12, top_y + 130), 1.0, 5, cv2.LINE_AA)
        for yv in range(top_y + 130, by, 40):
            k = (yv - (top_y + 130)) / (by - top_y - 130)
            hw = 12 + 44 * k
            cv2.line(tw, (int(bx - hw), yv), (int(bx + hw), yv), 1.0, 3, cv2.LINE_AA)
            cv2.line(tw, (int(bx - hw), yv), (int(bx + 12 + hw * 0.4 + 6), yv + 40), 1.0, 2, cv2.LINE_AA)
        cv2.rectangle(tw, (bx - 16, top_y + 104), (bx + 16, top_y + 134), 1.0, -1)
        _C['siren'] = (img, tw, bx, top_y)
    img, tw, bx, top_y = _C['siren']
    img = img.copy()
    n = fbm(H, W, (48, 16), (1, 0.5), seed, shift=(0, t * 0.5))
    cl = sm(0.55, 0.9, n) * sm(0.70 * H, 0.2 * H, YY) * 0.35
    img = img * (1 - cl[..., None]) + np.array([0.25, 0.05, 0.05], np.float32) * cl[..., None]
    horns = np.zeros((H, W), np.float32)
    for ang in (0, 90, 180, 270):
        a = math.radians(ang + 24 * t * 0.15)
        hx, hy = bx + 34 * math.cos(a), top_y + 94 + 11 * math.sin(a)
        pts = np.array([[hx - 7, hy - 16], [hx + 7, hy - 16], [hx + 26 * math.cos(a) + 20, hy - 30], [hx + 26 * math.cos(a) - 20, hy - 30]], np.int32)
        cv2.fillConvexPoly(horns, pts, 1.0, cv2.LINE_AA)
    tw2 = np.maximum(tw, horns)
    img = img * (1 - tw2[..., None]) + np.array([0.03, 0.01, 0.02], np.float32) * tw2[..., None]
    pulse = 0.5 + 0.5 * math.sin(t * 0.7)
    beacon = np.exp(-(((XX - bx) / 30.0) ** 2 + ((YY - (top_y + 90)) / 30.0) ** 2)) * (0.3 + 0.9 * pulse)
    img += beacon[..., None] * np.array([1.0, 0.18, 0.12], np.float32) * 1.4
    dxv, dyv = XX - bx, YY - (top_y + 90)
    ang = np.arctan2(dyv, dxv)
    rr = np.hypot(dxv, dyv)
    beam = np.exp(-(((ang - t * 0.22 + math.pi) % (2 * math.pi) - math.pi) / 0.07) ** 2) * sm(0, 260, rr) * sm(520, 120, rr)
    img += beam[..., None] * np.array([1.0, 0.25, 0.15], np.float32) * 0.45
    return img


# ------------------------------------------------------------------------------------------------------------ alarm picture (no words)
def _supersample(draw_fn, scale=2):
    im = Image.new('RGBA', (W * scale, H * scale), (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(im), scale)
    return im.resize((W, H), Image.LANCZOS)


def scene_alarm(t, count):
    """Red alarm picture: pulsing sign, rings, hazard bands, big countdown digits.  t = frames since the alarm began."""
    pulse = 0.5 + 0.5 * math.sin(t * 0.55)
    base = np.array([0.20 + 0.40 * pulse, 0.008, 0.01], np.float32)
    r = np.hypot(XX - W / 2, (YY - H * 0.30) * 1.1)
    img = np.ones((H, W, 3), np.float32) * base
    img *= np.clip(1.15 - 0.85 * (r / (W * 0.75)) ** 1.5, 0.05, 2.0)[..., None]
    for k in range(4):                                                                   # ripples from the sign
        rr = ((t * 5.5 + k * 95) % 380) + 20
        a = np.exp(-((r - rr) / 7.0) ** 2) * (1 - rr / 400.0)
        img += a[..., None] * np.array([1.0, 0.18, 0.12], np.float32) * 0.55
    def sign(d, s):
        cx, cy = W // 2 * s, int(H * 0.30) * s
        R = 84 * s
        d.polygon([(cx, cy - R * 0.88), (cx + R * 0.98, cy + R * 0.66), (cx - R * 0.98, cy + R * 0.66)], fill=(255, 218, 32, 255))
        d.polygon([(cx, cy - R * 0.56), (cx + R * 0.66, cy + R * 0.50), (cx - R * 0.66, cy + R * 0.50)], fill=(140, 6, 8, 255))
        d.rounded_rectangle((cx - 9 * s, cy - R * 0.22, cx + 9 * s, cy + R * 0.20), radius=7 * s, fill=(255, 244, 150, 255))
        d.ellipse((cx - 10 * s, cy + R * 0.28, cx + 10 * s, cy + R * 0.28 + 20 * s), fill=(255, 244, 150, 255))
    ic = np.asarray(_supersample(sign), np.float32) / 255.0
    a = ic[..., 3:4]
    img = img + blur(a[..., 0], 14.0)[..., None] * np.array([1.0, 0.35, 0.1], np.float32) * (0.35 + 0.55 * pulse)
    img = img * (1 - a) + ic[..., :3] * a
    txt = f'00:0{count}'

    def digits(d, s):
        f = ImageFont.truetype(NUM, 112 * s)
        slots = [0.66 if c != ':' else 0.36 for c in txt]                                  # tabular spacing: the digits never jump when the count changes
        x = W * s / 2 - sum(slots) * 112 * s / 2
        for c, sl in zip(txt, slots):
            d.text((x + sl * 112 * s / 2, int(H * 0.66) * s), c, font=f, fill=(255, 255, 255, 255), anchor='mm', stroke_width=4 * s, stroke_fill=(70, 0, 0, 255))
            x += sl * 112 * s
    di = np.asarray(_supersample(digits), np.float32) / 255.0
    da = di[..., 3:4]
    img = img + blur(da[..., 0], 12.0)[..., None] * np.array([1.0, 0.25, 0.15], np.float32) * 1.2
    return img * (1 - da) + di[..., :3] * da


# ------------------------------------------------------------------------------------------------------------ broadcast UI
INTER = {w: f'/usr/share/fonts/opentype/inter/Inter-{w}.otf' for w in ('Medium', 'SemiBold', 'ExtraBold')}
ZEN = '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'
# the one-line crawl at the bottom: situation report, generated for this film (fictional)
BULLETIN = [
    ('핵 교환 개시 72시간, 주요 도시와의 연락 전면 두절', 0),
    ('지금 송출 중인 이 지역이 생존자가 확인된 마지막 거주지입니다', 1),
    ('다른 모든 지역에서 응답 없음, 이 방송이 마지막 신호일 수 있습니다', 1),
    ('방사성 낙진 대륙 전역 확산, 지상은 거주 불능 상태', 0),
    ('이 지역 상공으로 추가 발사체 접근 중, 요격 불가', 2),
    ('시민 여러분은 창문과 외벽에서 즉시 떨어지십시오', 2),
]
LINE_COL = {0: (255, 255, 255), 1: (255, 214, 72), 2: (255, 96, 84)}
INTER = {w: f'/usr/share/fonts/opentype/inter/Inter-{w}.otf' for w in ('Medium', 'SemiBold', 'ExtraBold')}
ZEN = '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'
_F = {}


def _font(path, size, index=0):
    k = (path, size)
    if k not in _F:
        try:
            _F[k] = ImageFont.truetype(path, size, index=index)
        except Exception:
            _F[k] = ImageFont.truetype(KO, size)
    return _F[k]


def _tw(f, txt):
    return f.getlength(txt)


def overlay_ui(img, t):
    """News chrome: square LIVE badge + camera readout + viewfinder (top) and a roll-up bulletin that fills the lower half (bottom)."""
    s = 3
    L, R, T = 40, W - 40, 30
    e_live = sm(0, 6, t)
    layer = Image.new('RGBA', (W * s, H * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    ca = int(150 * sm(0, 8, t))
    ins, ln = 16, 28
    for (cx, cy, sx, sy) in ((ins, ins, 1, 1), (W - ins, ins, -1, 1), (ins, H - ins, 1, -1), (W - ins, H - ins, -1, -1)):
        d.line([((cx + sx * ln) * s, cy * s), (cx * s, cy * s), (cx * s, (cy + sy * ln) * s)], fill=(255, 255, 255, ca), width=2 * s, joint='curve')
    lock = sm(10, 30, t)
    hunt = (1 - lock) * (10 * math.sin(t * 0.9) + 4 * math.sin(t * 2.3))
    rs = int(38 + 22 * (1 - lock) + hunt * 0.5)
    fx, fy = W // 2, int(H * 0.36)
    fc = (255, 255, 255, int(ca * (0.55 + 0.45 * lock))) if lock < 1 else (150, 255, 170, int(ca * 0.95))
    for (sx, sy) in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        px, py = fx + sx * rs, fy + sy * rs
        d.line([((px - sx * 12) * s, py * s), (px * s, py * s), (px * s, (py - sy * 12) * s)], fill=fc, width=int(1.6 * s))
    d.line([((fx - 5) * s, fy * s), ((fx + 5) * s, fy * s)], fill=fc, width=s)
    d.line([(fx * s, (fy - 5) * s), (fx * s, (fy + 5) * s)], fill=fc, width=s)

    xo = int((1 - e_live) * -90)
    bx0, by0, bx1, by1 = L + xo, T, L + xo + 78, T + 28
    d.rectangle((bx0 * s, by0 * s, bx1 * s, by1 * s), fill=(214, 20, 30, 255))                       # square, no rounding
    pdot = 0.5 + 0.5 * math.sin(t * 0.5)
    d.rectangle(((bx0 + 9) * s, (by0 + 9) * s, (bx0 + 19) * s, (by0 + 19) * s), fill=(255, 255, 255, int(150 + 105 * pdot)))
    d.text(((bx0 + 25) * s, (by0 + 14.5) * s), 'LIVE', font=_font(INTER['ExtraBold'], 15 * s), fill=(255, 255, 255, 255), anchor='lm')
    cx0 = bx1 + 6
    d.rectangle((cx0 * s, by0 * s, (cx0 + 62) * s, by1 * s), fill=(8, 12, 26, 185))
    d.text(((cx0 + 31) * s, (by0 + 14.5) * s), 'CAM 02', font=_font(INTER['SemiBold'], 13 * s), fill=(235, 240, 255, 235), anchor='mm')

    tc = f'00:00:{(t // 24) + 11:02d}:{t % 24:02d}'
    f_tc = _font(INTER['Medium'], 14 * s)
    f_rec = _font(INTER['ExtraBold'], 14 * s)
    d.text((R * s, (T + 8) * s), tc, font=f_tc, fill=(255, 255, 255, int(235 * e_live)), anchor='rm')
    wr = _tw(f_rec, 'REC') / s
    d.text((R * s, (T + 26) * s), 'REC', font=f_rec, fill=(255, 255, 255, int(235 * e_live)), anchor='rm')
    d.rectangle(((R - wr - 17) * s, (T + 21) * s, (R - wr - 8) * s, (T + 30) * s), fill=(235, 30, 36, int(255 * e_live) if (t // 12) % 2 == 0 else int(70 * e_live)))

    # one-line crawl in a square bar along the bottom
    e_bar = sm(6, 18, t)
    ty0, ty1 = H - 34 - 32, H - 34
    bx1 = int(L + (R - L) * e_bar)
    d.rectangle((L * s, ty0 * s, bx1 * s, ty1 * s), fill=(3, 7, 22, 232))
    d.rectangle((L * s, ty0 * s, (L + 6) * s, ty1 * s), fill=(214, 20, 30, 255))
    f_b = _font(ZEN, 20 * s)
    sep = '      \u25C6      '
    units = [txt + sep for txt, _ in BULLETIN]
    tick = Image.new('RGBA', layer.size, (0, 0, 0, 0))
    td = ImageDraw.Draw(tick)
    x = (L + 20) + 8.0 * (16 - t)
    for (txt, kind), u in zip(BULLETIN, units):
        wdt = _tw(f_b, u) / s
        if x + wdt > L + 14 and x < R:
            td.text((x * s, ((ty0 + ty1) / 2 + 0.5) * s), u, font=f_b, fill=(*LINE_COL[kind], 255), anchor='lm')
        x += wdt
    tm = Image.new('L', layer.size, 0)
    ImageDraw.Draw(tm).rectangle(((L + 14) * s, ty0 * s, max(L + 14, bx1 - 8) * s, ty1 * s), fill=255)
    tick.putalpha(Image.composite(tick.getchannel('A'), Image.new('L', layer.size, 0), tm))
    layer = Image.alpha_composite(layer, tick)

    ov = np.asarray(layer.resize((W, H), Image.LANCZOS), np.float32) / 255.0
    a = ov[..., 3:4]
    scrim = np.clip((np.arange(H)[:, None] - H * 0.78) / (H * 0.22), 0, 1) ** 1.2 * 0.40 * sm(6, 20, t)
    top = np.clip(1 - np.arange(H)[:, None] / 70.0, 0, 1) * 0.35 * e_live
    img = img * (1 - np.broadcast_to(scrim + top, (H, W))[..., None])
    return img * (1 - a) + ov[..., :3] * a


# ------------------------------------------------------------------------------------------------------------ air-raid alert (text only)
ALERT_LINES = [
    ('이 지역에 핵 공격이 임박했습니다.', (255, 255, 255)),
    ('주민 여러분은 지금 즉시 가장 가까운', (255, 255, 255)),
    ('지하 대피소로 이동하십시오.', (255, 255, 255)),
    ('창문과 외벽에서 떨어지십시오.', (255, 90, 80)),
]


def scene_alert(t, count):
    """Black picture, small warning mark, red title, white instructions - nothing else.  t = frames since the alert began."""
    rng = np.random.default_rng(900 + t)
    pulse = 0.5 + 0.5 * math.sin(t * 0.7)
    s = 2
    layer = Image.new('RGBA', (W * s, H * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    x0, y0 = 70, 150
    cx, cy, r = x0 + 18, y0 + 14, 17                                                                   # small warning triangle
    d.polygon([((cx) * s, (cy - r) * s), ((cx + r * 1.05) * s, (cy + r * 0.72) * s), ((cx - r * 1.05) * s, (cy + r * 0.72) * s)], outline=(255, 70, 60, 255), width=3 * s)
    d.rectangle(((cx - 1.6) * s, (cy - 7) * s, (cx + 1.6) * s, (cy + 3) * s), fill=(255, 70, 60, 255))
    d.rectangle(((cx - 1.6) * s, (cy + 6) * s, (cx + 1.6) * s, (cy + 9.4) * s), fill=(255, 70, 60, 255))
    d.text(((x0 + 52) * s, (y0 + 16) * s), '공습경보', font=_font(KO, 58 * s), fill=(255, 52, 44, 255), anchor='lm')
    d.rectangle((x0 * s, (y0 + 62) * s, (W - 70) * s, (y0 + 64) * s), fill=(255, 52, 44, int(160 + 90 * pulse)))
    f_t = _font(ZEN, 25 * s)
    for i, (txt, col) in enumerate(ALERT_LINES):
        d.text((x0 * s, (y0 + 100 + i * 42) * s), txt, font=f_t, fill=(*col, 255), anchor='lm')
    yb = y0 + 100 + len(ALERT_LINES) * 42 + 28
    d.text((x0 * s, yb * s), '충격파 도달까지', font=_font(ZEN, 22 * s), fill=(255, 255, 255, 235), anchor='lm')
    d.text(((x0 + 164) * s, yb * s), f'{count}', font=_font(INTER['ExtraBold'], 34 * s), fill=(255, 52, 44, 255), anchor='lm')
    img = np.asarray(layer.resize((W, H), Image.LANCZOS), np.float32) / 255.0
    a = img[..., 3]
    out = np.zeros((H, W, 3), np.float32)
    # jittery text: the text layer is cut into bands that slip sideways, and the red channel drifts away from the white one
    bands = np.zeros((H, W, 4), np.float32)
    y = 0
    while y < H:
        hh = int(rng.integers(6, 40))
        dx = int(rng.normal(0, 2.0)) if rng.random() > 0.15 else int(rng.normal(0, 14))
        bands[y:y + hh] = np.roll(img[y:y + hh], dx, axis=1)
        y += hh
    rgb, al = bands[..., :3], bands[..., 3:4]
    out = rgb * al
    r_sh = np.roll(out[..., 0], 2 + int(3 * pulse), axis=1)
    out[..., 0] = np.maximum(out[..., 0] * 0.8, r_sh * 0.9)
    out += blur(al[..., 0], 5.0)[..., None] * np.array([1.0, 0.18, 0.12], np.float32) * 0.32
    if t % 7 in (2, 3):                                                                               # a flicker
        out *= 0.55 + 0.4 * rng.random()
    out += (rng.random((H, W, 1)).astype(np.float32) * 0.045)
    return np.clip(out, 0, 1)


# ------------------------------------------------------------------------------------------------------------ video / signal look
def video_look(img, t, seed=0, gain=1.0, shake=1.0):
    rng = np.random.default_rng(seed * 7919 + t)
    sx = shake * (1.8 * math.sin(t * 0.37) + 1.0 * math.sin(t * 1.1 + 2))
    sy = shake * (1.3 * math.sin(t * 0.29 + 1) + 0.8 * math.sin(t * 0.93))
    z = 1.0 + 0.0008 * t
    M = np.float32([[z, 0, (1 - z) * W / 2 + sx], [0, z, (1 - z) * H / 2 + sy]])
    img = cv2.warpAffine(img.astype(np.float32), M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    img = blur(img, 0.8)
    b, g, r = cv2.split(img)
    img = cv2.merge([np.roll(b, -2, axis=1), g, np.roll(r, 2, axis=1)])
    img = img + 0.028 * rng.standard_normal(img.shape).astype(np.float32)
    rows = (np.arange(H) % 2 == (t % 2))
    img[rows] *= 0.86
    vg = 1.0 - 0.42 * (((XX - W / 2) / (W * 0.62)) ** 2 + ((YY - H / 2) / (H * 0.62)) ** 2)
    img = img * vg[..., None] * gain
    img = img + 0.55 * blur(np.clip(img - 0.75, 0, None), 7.0)
    return np.clip(img, 0, 1)


def glitch(img, t, amount, seed=1):
    """차지직: bursty analogue/digital damage.  amount 0..1.  Deterministic per frame."""
    rng = np.random.default_rng(seed * 104729 + t * 31)
    burst = rng.random() < (0.12 + 0.8 * amount) * (0.35 + 0.65 * amount)
    k = amount * (0.35 + 0.65 * rng.random()) if burst else amount * 0.12
    out = img.copy()
    for _ in range(int(2 + 14 * k) if burst else 1):                                      # horizontal tearing
        y0 = int(rng.integers(0, H - 8))
        hh = int(rng.integers(3, 6 + int(70 * k)))
        out[y0:y0 + hh] = np.roll(out[y0:y0 + hh], int(rng.normal(0, 8 + 60 * k)), axis=1)
    if burst:                                                                              # RGB split
        d = int(2 + 16 * k)
        out[..., 0] = np.roll(out[..., 0], d, axis=1)
        out[..., 2] = np.roll(out[..., 2], -d, axis=1)
        if rng.random() < k:
            out[..., 1] = np.roll(out[..., 1], int(rng.integers(-4, 5)), axis=0)
    if burst and rng.random() < 0.55 * amount:                                             # vertical roll (sync loss)
        out = np.roll(out, int(rng.integers(-H // 3, H // 3)), axis=0)
        out[: int(rng.integers(2, 10))] = 0.0
    if burst and rng.random() < 0.8:                                                       # compression macro-blocks
        for _ in range(int(3 + 14 * k)):
            bx, by = int(rng.integers(0, W - 32)), int(rng.integers(0, H - 32))
            bw, bh = int(rng.integers(16, 40 + int(120 * k))), int(rng.integers(8, 30 + int(60 * k)))
            blk = out[by:by + bh, bx:bx + bw]
            if blk.size:
                small = cv2.resize(blk, (max(1, bw // 8), max(1, bh // 8)), interpolation=cv2.INTER_AREA)
                out[by:by + bh, bx:bx + bw] = np.round(cv2.resize(small, (blk.shape[1], blk.shape[0]), interpolation=cv2.INTER_NEAREST) * 6) / 6
    if burst and rng.random() < 0.9:                                                       # snow / dropout bands
        for _ in range(int(1 + 6 * k)):
            y0 = int(rng.integers(0, H - 4))
            hh = int(rng.integers(2, 6 + int(40 * k)))
            out[y0:y0 + hh] = out[y0:y0 + hh] * (1 - 0.8 * k) + rng.random((hh, W, 1)).astype(np.float32) * (0.5 + 0.7 * k)
    sk = int(6 + 26 * amount * rng.random())                                               # tracking skew at the bottom
    for i in range(sk):
        y = H - sk + i
        out[y] = np.roll(out[y], int(((i / max(1, sk)) ** 2) * (6 + 40 * amount)), axis=0 if False else 0)
    out[H - 3:] = out[H - 3:] * 0.4 + rng.random((3, W, 1)).astype(np.float32) * 0.4
    if burst and rng.random() < 0.5:                                                       # brightness pumping
        out = out * (0.7 + 0.9 * rng.random())
    ybar = int((t * 7 + seed * 40) % (H + 120)) - 60                                       # rolling lighter bar
    out[max(0, ybar):max(0, ybar + 36)] *= 1.0 + 0.18 * (0.3 + amount)
    return np.clip(out, 0, 1)


def static(t, seed=3):
    rng = np.random.default_rng(seed + t)
    n = blur(np.repeat(rng.random((H, W, 1)).astype(np.float32), 3, axis=2), 0.7)
    bands = (0.6 + 0.4 * np.sin(np.arange(H)[:, None, None] * 0.5 + t * 3)).astype(np.float32)
    return np.clip(n * bands * 0.95, 0, 1)


def color_bars():
    cols = [(0.75, 0.75, 0.75), (0.75, 0.75, 0.0), (0.0, 0.75, 0.75), (0.0, 0.75, 0.0), (0.75, 0.0, 0.75), (0.75, 0.0, 0.0), (0.0, 0.0, 0.75)]
    img = np.zeros((H, W, 3), np.float32)
    bw = W // 7 + 1
    for i, c in enumerate(cols):
        img[:, i * bw:(i + 1) * bw] = c
    img[int(H * 0.78):] = 0.08
    return img


GLITCH_AT = {19, 20, 41, 42, 43, 56, 57}


def frame(t):
    if t < 58:
        img = overlay_ui(video_look(scene_skyline(t), t, 1), t)
        return glitch(img, t, 0.30 if t in GLITCH_AT else 0.10 + 0.0025 * t, 1)
    if t < 60:
        return glitch(overlay_ui(video_look(scene_skyline(t), t, 1), t), t, 1.0, 2)
    if t < 80:
        k = (t - 60) / 19.0
        img = scene_skyline(t, g=1.0, zoom=1.35 - 0.12 * k, pan=-40 + 30 * k, shock=k)
        return glitch(overlay_ui(video_look(img, t, 2, shake=1.6), t), t, 0.40 + 0.2 * k, 3)
    if t < 96:
        return glitch(overlay_ui(video_look(scene_siren(t - 80), t, 3, shake=1.2), t), t, 0.40, 4)
    if t < 132:
        tt = t - 96
        count = 3 - tt // 12 if tt // 12 < 3 else 0
        edge = 1.0 if tt % 12 < 2 else 0.0                                                # a signal hiccup every time the digit changes
        return glitch(video_look(scene_alert(tt, count), t, 4, gain=1.35, shake=0.4), t, 0.16 + 0.16 * (tt / 36.0) + 0.35 * edge, 5)
    if t < 134:
        return glitch(video_look(color_bars(), t, 5, gain=1.2, shake=3.0), t, 1.0, 6)
    if t < 136:
        return np.clip(0.35 + static(t) * 1.2, 0, 1)
    if t < 150:
        s = static(t)
        k = (t - 136) / 14.0
        yv = np.abs((np.arange(H)[:, None, None] - H / 2) / (H / 2))
        sq = np.clip(1.0 - np.maximum(0, (yv - (1 - k)) * 12), 0, 1)
        return s * sq * (1 - 0.7 * k)
    k = min(1.0, (t - 150) / 5.0)
    dot = np.exp(-(((XX - W / 2) / 7.0) ** 2 + ((YY - H / 2) / 3.5) ** 2)) * (1 - k)
    return np.zeros((H, W, 3), np.float32) + dot[..., None] * np.array([0.9, 0.95, 1.0], np.float32)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=os.path.join(HERE, 'assets', 'gen', 'tv'))
    ap.add_argument('--frames', default='0-155')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    f0, f1 = [int(x) for x in a.frames.split('-')]
    for t in range(f0, f1 + 1):
        img = frame(t)
        cv2.imwrite(os.path.join(a.out, f'tv_{t:04d}.png'), (np.clip(img, 0, 1)[..., ::-1] * 255 + 0.5).astype(np.uint8))
    print('wrote', f0, f1)


if __name__ == '__main__':
    main()
