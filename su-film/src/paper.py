"""Paper props: handwriting with pencil, pen and red ink on manuscript paper and sticky notes.

Every sheet is saved as albedo, height (dents and fibres) and 'when' (writing order 0..1 for write-on shots).
"""
import os, sys, json, math, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(__file__))
import fields as F

FONTS = {}
def font(path, size): return FONTS.setdefault((path, size), ImageFont.truetype(path, size))


def thin(m):
    """Zhang-Suen skeleton."""
    m = m.astype(np.uint8).copy()
    while True:
        ch = 0
        for st in (0, 1):
            p = np.pad(m, 1); P = [p[:-2, 1:-1], p[:-2, 2:], p[1:-1, 2:], p[2:, 2:], p[2:, 1:-1], p[2:, :-2], p[1:-1, :-2], p[:-2, :-2]]; B = sum(P); A = sum(((P[i] == 0) & (P[(i + 1) % 8] == 1)).astype(np.uint8) for i in range(8)); c = (P[0] * P[2] * P[4] == 0) & (P[2] * P[4] * P[6] == 0) if st == 0 else (P[0] * P[2] * P[6] == 0) & (P[0] * P[4] * P[6] == 0); d = (m == 1) & (B >= 2) & (B <= 6) & (A == 1) & c; m[d] = 0; ch += int(d.sum())
        if not ch: return m


def stroke_order(mask):
    """Approximate pen order for one glyph: skeleton split into strokes, drawn top-left first. Returns time 0..1 per pixel and the pen path."""
    s = 160 / max(mask.shape); sm = cv2.resize(mask, None, fx=s, fy=s, interpolation=cv2.INTER_AREA); sk = thin(sm > .45); ys, xs = np.nonzero(sk)
    if len(xs) < 2: return np.zeros_like(mask), np.zeros((0, 2))
    pts = {(y, x) for y, x in zip(ys, xs)}; nb = lambda p: [(p[0] + a, p[1] + b) for a in (-1, 0, 1) for b in (-1, 0, 1) if (a or b) and (p[0] + a, p[1] + b) in pts]; left = set(pts); paths = []
    n, lab = cv2.connectedComponents((sm > .35).astype(np.uint8), connectivity=8); order = {}
    for k in range(1, n): y, x = np.nonzero(lab == k); order[k] = x.min() * .9 + y.min() * 1.0
    while left:
        ends = [p for p in left if sum(q in left for q in nb(p)) <= 1] or list(left); p = min(ends, key=lambda q: (order.get(lab[q], 0) * 3 + q[0] + q[1] * .8)); path = [p]; left.discard(p); d = None
        while True:
            c = [q for q in nb(path[-1]) if q in left]
            if not c: break
            if len(path) > 4: d = np.subtract(path[-1], path[-5])
            q = min(c, key=lambda q: 0 if d is None else -np.dot(np.subtract(q, path[-1]), d) / (np.hypot(*np.subtract(q, path[-1])) * np.hypot(*d) + 1e-6)); path.append(q); left.discard(q)
        if len(path) > 3: paths.append(np.array(path, float))
    if not paths: return np.zeros_like(mask), np.zeros((0, 2))
    P = np.concatenate(paths); jump = np.r_[0, np.linalg.norm(np.diff(P, axis=0), axis=1)]; t = np.cumsum(np.where(jump > 2.5, 3 + jump * .35, jump)); t /= t[-1]; from scipy.spatial import cKDTree
    Y, X = np.nonzero(mask > .02); i = cKDTree(P).query(np.c_[Y, X] * s)[1]; T = np.zeros_like(mask); T[Y, X] = t[i]; return T, np.c_[P[:, 1], P[:, 0], t * s] / s


class Sheet:
    """w x h mm at `ppm` pixels per mm."""
    def __init__(s, w, h, ppm, col=(.90, .875, .81), seed=1, fibre=1.):
        s.w, s.h, s.ppm = w, h, ppm; H, W = int(round(h * ppm)), int(round(w * ppm)); s.rng = np.random.default_rng(seed); y, x = np.mgrid[0:H, 0:W].astype(np.float32) / ppm; s.x, s.y = x, y; P = np.stack([x, y, 0 * x], -1).reshape(-1, 3); fb = lambda f, o, k: F.fbm(P, f, o, k).reshape(H, W); a, b = fb(1 / .28, 3, seed + 5), fb(1 / 9., 3, seed + 6); s.grain = a; s.C = np.array(col, np.float32)[None, None] * (1 + fibre * (.020 * a + .025 * b))[..., None]; s.H = (fibre * (.006 * a + .010 * fb(1 / 1.1, 2, seed + 7))).astype(np.float32); s.T = np.zeros((H, W), np.float32); s.M = np.zeros((H, W), np.float32); s.n = 0; s.path = []
    def lines(s, segs, width, col, alpha=.85):
        """Printed rules. segs in mm."""
        q = 8; im = np.zeros(s.H.shape, np.float32)
        for x0, y0, x1, y1 in segs: d = np.zeros_like(im, dtype=np.uint8); cv2.line(d, (int(x0 * s.ppm * q), int(y0 * s.ppm * q)), (int(x1 * s.ppm * q), int(y1 * s.ppm * q)), 255, max(1, int(round(width * s.ppm))), cv2.LINE_AA, 3); im = np.maximum(im, d / 255.)
        im = im * np.clip(.92 + .25 * s.grain, 0, 1) * alpha; s.C = s.C * (1 - im[..., None]) + np.array(col, np.float32) * im[..., None]
    def write(s, chars, fpath, size, ink, col, jit=1., press=.02, weight=0., slant=0.):
        """chars: list of (char, x, y) = glyph centre in mm. ink: pencil | pen."""
        q = 3; px = int(size * s.ppm * q); f = font(fpath, px); box = int(px * 1.5); out = []
        for k, (ch, cx, cy) in enumerate(chars):
            if ch == ' ': continue
            im = Image.new('L', (box, box), 0); d = ImageDraw.Draw(im); b = d.textbbox((0, 0), ch, font=f); small = ch in ",.?'‘’“”!·"; ox, oy = ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2) if not small else (f.getlength(ch) / 2, (font(fpath, px).getbbox('가')[1] + font(fpath, px).getbbox('가')[3]) / 2); d.text((box / 2 - ox, box / 2 - oy), ch, 255, font=f); m = np.asarray(im, np.float32) / 255.
            if weight: m = np.clip((cv2.GaussianBlur(m, (0, 0), abs(weight) * q * s.ppm) - (.5 - .35 * np.sign(weight))) * 6 + .5, 0, 1)
            r = s.rng.normal(0, 1, 6) * jit; A = cv2.getRotationMatrix2D((box / 2, box / 2), r[0] * 1.9, 1 + r[1] * .035); A[0, 1] += slant + r[2] * .02; wx, wy = (cv2.resize(s.rng.normal(0, 1, (5, 5)).astype(np.float32), (box, box), interpolation=cv2.INTER_CUBIC) * px * .012 * jit for _ in range(2)); yy, xx = np.mgrid[0:box, 0:box].astype(np.float32); iA = cv2.invertAffineTransform(A); m = cv2.remap(m, (iA[0, 0] * xx + iA[0, 1] * yy + iA[0, 2] + wx).astype(np.float32), (iA[1, 0] * xx + iA[1, 1] * yy + iA[1, 2] + wy).astype(np.float32), cv2.INTER_LINEAR); m = cv2.resize(m, None, fx=1 / q, fy=1 / q, interpolation=cv2.INTER_AREA); T, path = stroke_order(m); X0, Y0 = int(round((cx + r[3] * .012 * size) * s.ppm - m.shape[1] / 2)), int(round((cy + r[4] * .016 * size) * s.ppm - m.shape[0] / 2)); out.append((m, T, path, X0, Y0))
        N = len(out); H, W = s.H.shape
        for k, (m, T, path, X0, Y0) in enumerate(out):
            x0, y0, x1, y1 = max(X0, 0), max(Y0, 0), min(X0 + m.shape[1], W), min(Y0 + m.shape[0], H); sl = (slice(y0, y1), slice(x0, x1)); m, T = m[y0 - Y0:y1 - Y0, x0 - X0:x1 - X0], T[y0 - Y0:y1 - Y0, x0 - X0:x1 - X0]; g = s.grain[sl]
            if ink == 'pencil': a = np.clip(m * 1.15 - .10, 0, 1); tooth = np.clip(.62 + 1.5 * g + .35 * (a - .5), .08, 1); a = a * tooth * np.clip(.90 + .05 * s.rng.normal(), .78, 1.); a = np.clip(a + .05 * cv2.GaussianBlur(m, (0, 0), .22 * s.ppm), 0, 1)
            else: e = cv2.GaussianBlur(m, (0, 0), .05 * s.ppm); a = np.clip(e * (.93 + .10 * g), 0, 1) * (.90 + .06 * np.clip(s.rng.normal(), -1, 1))
            s.C[sl] = s.C[sl] * (1 - a[..., None]) + np.array(col, np.float32) * a[..., None]; s.H[sl] -= press * cv2.GaussianBlur(m, (0, 0), .10 * s.ppm); new = m > .04; s.T[sl] = np.where(new, (s.n + k + T * .82) / 1., s.T[sl]); s.M[sl] = np.maximum(s.M[sl], m)
            if len(path): s.path.append(np.c_[(path[:, 0] + X0) / s.ppm, (path[:, 1] + Y0) / s.ppm, s.n + k + path[:, 2] * .82 / max(path[-1, 2], 1e-6)])
        s.n += N
    def save(s, out):
        c = np.clip(s.C, 0, 1); c = np.where(c <= .0031308, c * 12.92, 1.055 * np.clip(c, 1e-6, 1) ** (1 / 2.4) - .055); cv2.imwrite(out + '_albedo.png', (c[..., ::-1] * 255 + .5).astype(np.uint8)); cv2.imwrite(out + '_height.png', np.clip((s.H / .2 + .5) * 65535, 0, 65535).astype(np.uint16)); T = np.where(s.M > .04, s.T / max(s.n, 1), 1.); cv2.imwrite(out + '_when.png', np.clip(T * 65535, 0, 65535).astype(np.uint16)); cv2.imwrite(out + '_mask.png', (s.M * 255).astype(np.uint8)); np.savez(out + '_path.npz', path=np.concatenate(s.path) if s.path else np.zeros((0, 3)), n=s.n, size=(s.w, s.h))


GRAPHITE, BLUE, BLACK, RED = (.075, .073, .078), (.018, .032, .13), (.022, .022, .028), (.62, .030, .025)


def manuscript(ppm, seed=1, rule=(.70, .30, .23)):
    """200-cell Korean manuscript paper, 257 x 182 mm. Returns the sheet and cell centres."""
    s = Sheet(257, 182, ppm, (.905, .88, .80), seed); c, gx, gy = 11.1, 17.5, 17.; gap = 3.6; seg = []; X = [gx + i * c for i in range(21)]; cy = []
    for r in range(10): y0 = gy + r * (c + gap); y1 = y0 + c; cy.append((y0 + y1) / 2); seg += [(X[0], y0, X[-1], y0), (X[0], y1, X[-1], y1)] + [(x, y0, x, y1) for x in X]
    s.lines(seg, .14, rule, .78); s.lines([(X[0], gy - gap * .6, X[-1], gy - gap * .6), (X[0], cy[-1] + c / 2 + gap * .6, X[-1], cy[-1] + c / 2 + gap * .6), (X[0], gy - gap * .6, X[0], cy[-1] + c / 2 + gap * .6), (X[-1], gy - gap * .6, X[-1], cy[-1] + c / 2 + gap * .6)], .30, rule, .85); return s, lambda col, row: ((X[col] + X[col + 1]) / 2, cy[row]), c


def in_cells(cell, rows):
    """rows: {row: (first column, text)}; a space is an empty cell, as on real manuscript paper."""
    return [(ch, *cell(c0 + i, r)) for r, (c0, tx) in rows.items() for i, ch in enumerate(tx)]


def letter(fonts, out, ppm=16, seed=11):
    s, cell, c = manuscript(ppm, seed); rows = {1: (1, '엄마.'), 2: (1, '그냥이라고 쓴 날은'), 3: (1, '사실 엄마가'), 4: (1, '보고 싶은 날이었어.'), 6: (1, '엄마는,'), 7: (1, '오늘 어땠어?')}; ch = in_cells(cell, rows); s.write(ch, fonts + '/' + 'Gaegu-Bold.ttf', 14.2, 'pencil', GRAPHITE, 1.0, .030, .03); s.save(out); return rows


def question(fonts, out, ppm=16, seed=21):
    """The page he hands in with a single word, and the red-pen question that comes back."""
    s, cell, c = manuscript(ppm, seed); s.write(in_cells(cell, {1: (1, '그냥')}), fonts + '/Gaegu-Bold.ttf', 14.2, 'pencil', GRAPHITE, 1., .03, .03); s.n = 0; s.path = []; x0, y0 = cell(3, 1); f = fonts + '/NanumPenScript-Regular.ttf'; tx = ', 다음에 올 말은?'; ff = font(f, 1000); size = 15.; x = x0 - 3.; ch = []
    for k in tx: w = ff.getlength(k) / 1000 * size * .98; ch.append((k, x + w / 2, y0 + 1.2)); x += w
    s.write(ch, f, size, 'pen', RED, .7, .018, .03); s.save(out)


def note(fonts, out, lines, col=(.93, .80, .36), w=76, h=76, ppm=20, seed=1):
    """Sticky note. lines: (text, font, size mm, ink, colour, x, y, jitter)."""
    s = Sheet(w, h, ppm, col, seed, .6)
    for tx, fn, size, ink, ic, x, y, jit in lines:
        f = fonts + '/' + fn; ff = font(f, 1000); ch = []
        for k in tx: a = ff.getlength(k) / 1000 * size; ch.append((k, x + a / 2, y + s.rng.normal(0, .02 * jit) * size)); x += a * (1 + .03 * s.rng.normal() * jit)
        s.write(ch, f, size, ink, {'pencil': GRAPHITE, 'blue': BLUE, 'black': BLACK, 'red': RED}.get(ic, ic) if isinstance(ic, str) else ic, jit, .02)
    s.save(out)


if __name__ == '__main__':
    fonts, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True); which = sys.argv[3].split(',') if len(sys.argv) > 3 else ['letter', 'question']; ppm = float(sys.argv[4]) if len(sys.argv) > 4 else 16
    if 'letter' in which: letter(fonts, out + '/letter', ppm)
    if 'question' in which: question(fonts, out + '/question', ppm)
