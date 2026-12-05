"""Post pipeline: linear EXR -> bloom/halation/streaks -> ACES-style tonemap -> grade -> upscale -> grain -> 1080p scope.

Usage (single frame preview):  python grade.py in.exr out.png [--exposure 1.0] [--shot 3]
"""
import os
import sys

os.environ.setdefault('OPENCV_IO_ENABLE_OPENEXR', '1')
import cv2
import numpy as np

OUT_W, OUT_H = 1920, 804   # scope image
CANVAS_W, CANVAS_H = 1920, 1080

# per-shot look: exposure (stops mult), saturation, contrast, shadow tint (rgb add), highlight tint (rgb mult), bloom, vignette
LOOKS = {
    'default': dict(exp=1.0, sat=1.05, con=1.08, shadow=(0.00, 0.012, 0.020), hi=(1.03, 1.0, 0.95), bloom=0.9, vig=0.35, streak=0.5),
}


def look_for(shot):
    d = dict(LOOKS['default'])
    d.update(LOOKS.get(shot, {}))
    return d


def read_exr(path):
    img = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if img is None:
        raise RuntimeError('cannot read ' + path)
    img = img[..., :3][..., ::-1].astype(np.float32)   # BGR->RGB
    img = np.nan_to_num(img, nan=0.0, posinf=1e4, neginf=0.0)
    return np.clip(img, 0, 400.0)


def _blur(img, s):
    k = int(s * 3) * 2 + 1
    return cv2.GaussianBlur(img, (k, k), s, borderType=cv2.BORDER_REFLECT)


def bloom(img, amount=1.0, streak=0.5):
    h, w = img.shape[:2]
    small = cv2.resize(img, (w // 2, h // 2), interpolation=cv2.INTER_AREA)
    hi = np.maximum(small - 0.9, 0)
    hi = np.minimum(hi, 40.0)
    g = (_blur(hi, 3) * 0.30 + _blur(hi, 10) * 0.30 + _blur(hi, 28) * 0.28 + _blur(hi, 70) * 0.22)
    # warm halation
    hal = _blur(np.maximum(small - 1.6, 0), 14) * np.array([1.0, 0.38, 0.14], np.float32)
    # anamorphic horizontal streak (cool)
    st = np.maximum(small - 3.0, 0)
    st = np.minimum(st, 40.0)
    k = max(3, int(w * 0.30) | 1)
    stk = cv2.blur(cv2.GaussianBlur(st, (0, 0), 2.0), (k, 1)) * np.array([0.55, 0.75, 1.0], np.float32)
    add = g * 0.55 * amount + hal * 0.35 * amount + stk * 3.0 * streak * 0.35
    add = cv2.resize(add, (w, h), interpolation=cv2.INTER_LINEAR)
    return img + add


def aces(x):
    m_in = np.array([[0.59719, 0.35458, 0.04823], [0.07600, 0.90834, 0.01566], [0.02840, 0.13383, 0.83777]], np.float32)
    m_out = np.array([[1.60475, -0.53108, -0.07367], [-0.10208, 1.10813, -0.00605], [-0.00327, -0.07276, 1.07602]], np.float32)
    v = x @ m_in.T
    v = (v * (v + 0.0245786) - 0.000090537) / (v * (0.983729 * v + 0.4329510) + 0.238081)
    v = v @ m_out.T
    return np.clip(v, 0, 1)


def srgb(x):
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(np.maximum(x, 1e-8), 1 / 2.4) - 0.055)


def grade(lin, look, shot_t=None):
    h, w = lin.shape[:2]
    x = lin * look['exp']
    x = bloom(x, look['bloom'], look['streak'])
    # chromatic aberration (radial) before tonemap
    ca = look.get('ca', 0.0016)
    if ca > 0:
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        cx, cy = w / 2, h / 2
        for ch, s in ((0, 1 + ca), (2, 1 - ca)):
            mx = (xx - cx) / s + cx
            my = (yy - cy) / s + cy
            x[..., ch] = cv2.remap(x[..., ch], mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    y = aces(x)
    y = srgb(y)
    # contrast around mid grey + saturation
    y = (y - 0.5) * look['con'] + 0.5
    lum = (y * np.array([0.2126, 0.7152, 0.0722], np.float32)).sum(-1, keepdims=True)
    y = lum + (y - lum) * look['sat']
    # split tone
    sh = np.array(look['shadow'], np.float32)
    hi = np.array(look['hi'], np.float32)
    y = y + sh * (1 - lum) ** 2
    y = y * (1 + (hi - 1) * lum)
    # vignette
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
    vig = 1 - look['vig'] * np.clip(r - 0.35, 0, 1) ** 1.6
    y = y * vig[..., None]
    return np.clip(y, 0, 1)


def finish(y, frame_seed=0, grain=0.030):
    """upscale to scope size, add film grain, put into 1920x1080 letterbox -> uint8 RGB."""
    img = cv2.resize(y, (OUT_W, OUT_H), interpolation=cv2.INTER_LANCZOS4)
    # gentle unsharp
    bl = cv2.GaussianBlur(img, (0, 0), 1.1)
    img = np.clip(img + (img - bl) * 0.45, 0, 1)
    rng = np.random.default_rng(frame_seed)
    n = rng.standard_normal((OUT_H, OUT_W, 1)).astype(np.float32)
    n = cv2.GaussianBlur(n, (0, 0), 0.75)[..., None] if n.ndim == 3 else n
    lum = img.mean(-1, keepdims=True)
    img = np.clip(img + n * grain * (1.25 - lum), 0, 1)
    canvas = np.zeros((CANVAS_H, CANVAS_W, 3), np.float32)
    y0 = (CANVAS_H - OUT_H) // 2
    canvas[y0:y0 + OUT_H] = img
    return (canvas * 255 + 0.5).astype(np.uint8)


def process(exr_path, shot='default', frame_seed=0, **over):
    look = look_for(shot)
    look.update(over)
    lin = read_exr(exr_path)
    y = grade(lin, look)
    return finish(y, frame_seed)


if __name__ == '__main__':
    src, dst = sys.argv[1], sys.argv[2]
    shot = 'default'
    ov = {}
    a = sys.argv[3:]
    while a:
        k = a.pop(0)
        if k == '--exposure':
            ov['exp'] = float(a.pop(0))
        elif k == '--shot':
            s = a.pop(0)
            shot = int(s) if s.isdigit() else s
    img = process(src, shot, 0, **ov)
    cv2.imwrite(dst, img[..., ::-1])
