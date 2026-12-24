"""Finishing: denoise, depth haze, bloom, film tone curve, vignette and grain. Input: multilayer EXR from Cycles; output: display image.
python finish.py in.exr out.jpg '{"exposure":0,"haze":[...]}'
"""
import sys, json, os, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def load(path):
    import OpenImageIO as oiio
    f = oiio.ImageInput.open(path); d = {}; k = 0
    while f.seek_subimage(k, 0):
        sp = f.spec(); px = f.read_image(k, 0, 0, sp.nchannels, 'float'); pre = sp.getattribute('name') or ''
        for i, n in enumerate(sp.channelnames): d[n if '.' in n else f'{pre}.{n}'] = px[..., i]
        k += 1
    f.close()
    def rgb(tag): s = {n.split('.')[-1]: n for n in d if tag in n}; return np.stack([d[s[q]] for q in (('R', 'G', 'B') if 'R' in s else ('X', 'Y', 'Z'))], -1).astype(np.float32)
    z = next(v for n, v in d.items() if 'Depth' in n and 'Denoising' not in n); return dict(rgb=rgb('Combined'), alb=rgb('Denoising Albedo'), nrm=rgb('Denoising Normal'), z=z.astype(np.float32))


def denoise(b):
    import oidn; return oidn.run(b['rgb'], b['alb'], b['nrm'])


AGX_IN = np.array([[.842479062253094, .0784335999999992, .0792237451477643], [.0423282422610123, .878468636469772, .0791661274605434], [.0423756549057051, .0784336, .879142973793104]], np.float32)
AGX_OUT = np.array([[1.19687900512017, -.0980208811401368, -.0990297440797205], [-.0528968517574562, 1.15190312990417, -.0989611768448433], [-.0529716355144438, -.0980434501171241, 1.15107367264116]], np.float32)


def agx(x, contrast=1., sat=1., punch=1.):
    x = np.maximum(x @ AGX_IN.T, 1e-10); x = np.clip((np.log2(x) + 12.47393) / (4.026069 + 12.47393), 0, 1); x2 = x * x; x4 = x2 * x2; x = 15.5 * x4 * x2 - 40.14 * x4 * x + 31.96 * x4 - 6.868 * x2 * x + .4298 * x2 + .1191 * x - .00232
    l = (x * np.array([.2126, .7152, .0722], np.float32)).sum(-1, keepdims=True); x = np.maximum(x, 0) ** contrast * punch; l = (x * np.array([.2126, .7152, .0722], np.float32)).sum(-1, keepdims=True); x = l + (x - l) * sat; return np.clip(x @ AGX_OUT.T, 0, 1)


def film(x, contrast=1., sat=1., white=5.5, toe=.012):
    """Print-film response: neutral mid grey, deep blacks, whites that roll off late; hues drift to white as they burn out."""
    x = np.maximum(x, 0); m = x.max(-1, keepdims=True) + 1e-6; r = x / m; g = .18; c = 1.18 * contrast; k = lambda v: v ** c / (v ** c + (g ** c) * (1 / .185 - 1) * 1.) ; y = k(m) / k(np.float32(white)); y = np.clip(y - toe * np.exp(-m / .02), 0, 1.6); d = np.clip((y - .72) / .55, 0, 1) ** 1.5; r = r ** (1.06 * sat); r = r * (1 - d) + d; o = np.clip(y * r, 0, 1); return np.where(o <= .0031308, 12.92 * o, 1.055 * o ** (1 / 2.4) - .055).astype(np.float32)


def blur(x, s):
    k = max(1, int(s / 6)); 
    if k > 1: h, w = x.shape[:2]; y = cv2.resize(x, (max(2, w // k), max(2, h // k)), interpolation=cv2.INTER_AREA); return cv2.resize(cv2.GaussianBlur(y, (0, 0), s / k), (w, h), interpolation=cv2.INTER_CUBIC)
    return cv2.GaussianBlur(x, (0, 0), s)


def calm(a, u):
    """Depth is a single sample per pixel, so it flickers where something is out of focus. There the haze is averaged; sharp edges stay."""
    m = cv2.medianBlur(cv2.medianBlur(a, 5), 5); q = cv2.GaussianBlur((np.abs(a - m) > .02).astype(np.float32), (0, 0), 2.5 * max(u, .7)); q = np.clip((q - .02) / .10, 0, 1); q = cv2.GaussianBlur(cv2.dilate(q, np.ones((3, 3), np.uint8)), (0, 0), 1.5 * max(u, .7)); return (m * (1 - q) + cv2.GaussianBlur(a, (0, 0), 4.5 * max(u, .7)) * q).astype(np.float32)


def finish(b, exposure=0., haze=None, bloom=.10, bloom_t=1.2, contrast=1.0, sat=1., punch=1., vignette=.28, grain=.009, tint=(1, 1, 1), shadow=(0, 0, 0), halation=.02, seed=0, dn=True, noise_haze=0., curve='film', white=5.5, air=None):
    x = denoise(b) if dn else b['rgb']; x = np.maximum(x, 0)
    if 0 < dn < 1: x = x * dn + np.clip(b['rgb'], x * .35, x * 2.4 + .02) * (1 - dn)      # a share of the unsmoothed picture keeps hair and pores crisp
    h, w = x.shape[:2]; u = w / 960.
    if air is not None: L, T = air; x = x * T[..., None] + L      # the light the air itself gathers and the light it takes away (air.py)
    if haze:       # [colour, start, distance to 63 %, max, share on the open sky]
        col, d0, d1, mx = haze[:4]; z = np.minimum(b['z'], 1e5); a = (1 - np.exp(-np.maximum(z - d0, 0) / d1)) * mx; a = np.where(z > 5e4, a * (haze[4] if len(haze) > 4 else 1.), a).astype(np.float32); a = calm(a, u)[..., None]; col = np.array(col, np.float32)
        if len(haze) > 5: cool, gx, gw = haze[5:8]; f = np.exp(-((np.arange(w) / w - gx) / gw) ** 2)[None, :, None].astype(np.float32); col = col * f + np.array(cool, np.float32) * (1 - f)          # warm where the sun stands, cool away from it
        x = x * (1 - a) + col * a
    x = x * 2. ** exposure * np.array(tint, np.float32); hot = np.minimum(np.maximum(x - bloom_t, 0), 60.); g = sum(blur(hot, s * u) * k for s, k in ((3, .30), (9, .28), (28, .22), (80, .20))); x = x + g * bloom * 4; x[..., 0] += blur(hot, 5 * u)[..., 0] * halation * 4
    yy, xx = np.mgrid[0:h, 0:w]; r2 = ((xx / w - .5) ** 2 + ((yy / h - .5) * h / w) ** 2) / .25; x = x * (1 - vignette * np.clip(r2, 0, 1.3) ** 1.3)[..., None].astype(np.float32); x = x + np.array(shadow, np.float32) * .01; y = film(x, contrast, sat, white) if curve == 'film' else agx(x, contrast, sat, punch)
    rng = np.random.default_rng(seed); n = cv2.GaussianBlur(rng.normal(0, 1, (h, w, 3)).astype(np.float32), (0, 0), .55 * max(u, .6)); n = n / n.std(); m = n.mean(-1, keepdims=True) * 1.2 + n * .35; l = y.mean(-1, keepdims=True); return np.clip(y + m * grain * (.35 + 1.1 * np.sqrt(np.clip(l * (1 - l), 0, 1))), 0, 1)


def save(y, path): cv2.imwrite(path, (y[..., ::-1] * 255 + .5).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 94])


if __name__ == '__main__': a = sys.argv; save(finish(load(a[1]), **(json.loads(a[3]) if len(a) > 3 else {})), a[2])
