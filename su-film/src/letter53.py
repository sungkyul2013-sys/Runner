"""The 1952 letter: five lines in dip-pen ink, and the tail and four letters a stranger adds in pencil.

One layout drives both the paper prop and the landscape of part one, so the trenches are the real handwriting.
python letter53.py <fonts_dir> <out_dir> [ppm]
"""
import os, sys, json, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(__file__))
from paper import stroke_order

W, H = 148., 196.                       # sheet, mm
FOLD_X, FOLD_Y = 74., 98.               # it was folded twice
LINES = ['아우 보아라.', '가을에 마을이 탔다.', '어머니가 돌아가셨다.', '순이도 갔다.', '나도 간다.']
ADDED = '천천히 와'
INK, PEN = 'NanumPenScript-Regular.ttf', 'Gaegu-Regular.ttf'


def glyphs(text, path, em, x, y, ppm, rng, jit, q=2, weight=0.):
    """Each glyph as its own small mask with the hand's own irregularity. x, y: pen position of the baseline in mm."""
    f = ImageFont.truetype(path, int(round(em * ppm * q))); out = []
    for ch in text:
        adv = f.getlength(ch) / (ppm * q)
        if ch != ' ' and ch != '.':
            b = f.getbbox(ch); pad = int(.12 * em * ppm * q); w, h = b[2] - b[0] + 2 * pad, b[3] - b[1] + 2 * pad; im = Image.new('L', (w, h), 0); ImageDraw.Draw(im).text((pad - b[0], pad - b[1]), ch, 255, font=f); m = np.asarray(im, np.float32) / 255.
            wx, wy = (cv2.resize(rng.normal(0, 1, (4, 4)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC) * em * ppm * q * .010 * jit for _ in range(2)); yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); a = np.radians(rng.normal(0, 1.6) * jit); s = 1 + rng.normal(0, .03) * jit; cx, cy = w / 2, h / 2; X, Y = xx - cx, yy - cy
            m = cv2.remap(m, ((np.cos(a) * X + np.sin(a) * Y) / s + cx + wx).astype(np.float32), ((-np.sin(a) * X + np.cos(a) * Y) / s + cy + wy).astype(np.float32), cv2.INTER_LINEAR)
            if weight: m = np.clip((cv2.GaussianBlur(m, (0, 0), abs(weight) * ppm * q) - (.5 - .35 * np.sign(weight))) * 5 + .5, 0, 1)
            m = cv2.resize(m, None, fx=1 / q, fy=1 / q, interpolation=cv2.INTER_AREA); asc = f.getmetrics()[0]; out.append((ch, m, x * ppm + (b[0] - pad) / q, y * ppm + (b[1] - pad - asc) / q + rng.normal(0, .010) * em * ppm * jit))
        elif ch == '.': out.append(('.', None, x, y))
        x += adv * (1 + rng.normal(0, .02) * jit)
    return out, x


def build(fonts, ppm=20., seed=5):
    rng = np.random.default_rng(seed); h, w = int(H * ppm), int(W * ppm); ink = np.zeros((h, w), np.float32); pen = np.zeros_like(ink); when = np.zeros_like(ink); dots = []; paths = []; n = 0; info = {}
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32) / ppm
    def stamp(dst, m, X, Y, k):
        X, Y = int(round(X)), int(round(Y)); x0, y0, x1, y1 = max(X, 0), max(Y, 0), min(X + m.shape[1], w), min(Y + m.shape[0], h); mm = m[y0 - Y:y1 - Y, x0 - X:x1 - X]; T, p = stroke_order(m); sl = (slice(y0, y1), slice(x0, x1)); dst[sl] = np.maximum(dst[sl], mm); when[sl] = np.where(mm > .04, k + T[y0 - Y:y1 - Y, x0 - X:x1 - X], when[sl])
        if len(p): paths.append(np.c_[(p[:, 0] + X) / ppm, (p[:, 1] + Y) / ppm, k + p[:, 2] / max(p[-1, 2], 1e-6)])
    def blot(cx, cy, r, k):
        """A full stop set down by a wet nib: nearly round, with a few feathered lobes."""
        a = np.arctan2(yy - cy, xx - cx); d = np.hypot(xx - cx, yy - cy); e = r * (1 + .05 * np.cos(2 * a + 1.1) + .035 * np.cos(3 * a + .4) + .02 * np.cos(7 * a + 2.)); m = np.clip((e - d) * ppm + .5, 0, 1); np.maximum(ink, m, out=ink); when[m > .04] = k; dots.append((cx, cy, r))
    x0, y0, dy, em = 17., 40., 27.5, 18.2
    for i, tx in enumerate(LINES):
        y = y0 + dy * i + rng.normal(0, .5); g, xe = glyphs(tx, f'{fonts}/{INK}', em, x0 + rng.normal(0, .8), y, ppm, rng, 1.); 
        for ch, m, X, Y in g:
            if ch == '.': blot(X + 1.5, Y - 2.3, .98 if i < 4 else 1.06, n)
            else: stamp(ink, m, X, Y, n); info.setdefault('glyph', []).append((i, ch, X / ppm, Y / ppm, m.shape[1] / ppm, m.shape[0] / ppm))
            n += 1
    cx, cy, r = dots[-1]; first_added = n
    # the pencil tail: pressed hard where it leaves the dot, lifted at the end
    t = np.linspace(0, 1, 400); P = np.c_[cx + .15 + 1.0 * np.sin(t * 1.5) - 2.6 * t ** 2.1, cy + .25 + 5.2 * t]; R = (.62 * (1 - t) ** .7 + .10) * (1 + .06 * np.sin(23 * t)); m = np.zeros_like(pen)
    for (px, py), rr in zip(P, R): a0, a1, b0, b1 = int((py - rr) * ppm) - 1, int((py + rr) * ppm) + 2, int((px - rr) * ppm) - 1, int((px + rr) * ppm) + 2; sl = (slice(a0, a1), slice(b0, b1)); m[sl] = np.maximum(m[sl], np.clip((rr - np.hypot(xx[sl] - px, yy[sl] - py)) * ppm + .5, 0, 1))
    pen = np.maximum(pen, m); when[m > .04] = n; paths.append(np.c_[P, n + t]); n += 1
    g, xe = glyphs(ADDED, f'{fonts}/{PEN}', 14.6, cx + 5.2, dots[-1][1] + 1.4, ppm, rng, .8, weight=.0)
    for ch, m, X, Y in g: stamp(pen, m, X, Y, n); info['glyph'].append((9, ch, X / ppm, Y / ppm, m.shape[1] / ppm, m.shape[0] / ppm)); n += 1
    return dict(ink=ink, pencil=pen, when=when / n, dots=np.array(dots), path=np.concatenate(paths), first_added=first_added, n=n, ppm=ppm, tail=np.c_[P, R], info=info)


if __name__ == '__main__':
    fonts, out = sys.argv[1:3]; ppm = float(sys.argv[3]) if len(sys.argv) > 3 else 20.; os.makedirs(out, exist_ok=True); L = build(fonts, ppm)
    for k in ('ink', 'pencil'): cv2.imwrite(f'{out}/l53_{k}.png', (L[k] * 255 + .5).astype(np.uint8))
    cv2.imwrite(f'{out}/l53_when.png', (np.clip(L['when'], 0, 1) * 65535).astype(np.uint16)); np.savez(f'{out}/l53.npz', dots=L['dots'], path=L['path'], tail=L['tail'], ppm=ppm, n=L['n'], first_added=L['first_added'], glyph=json.dumps(L['info']['glyph'], ensure_ascii=False)); print('dots', L['dots'].round(1).tolist())
