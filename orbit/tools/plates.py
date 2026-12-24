"""Number plates and the interlaced RR monogram for the cars.
python3 plates.py PRETENDARD_WOFF2_DIR  -> art/plate_<name>.png (1024 x 217, 520 x 110 mm) and art/rr.json (outlines in units of the monogram's height)
The Korean plates use syllables that the authorities never give out (기 니 디 리 미 비 시 이 지), so none of them can belong to anybody."""
import sys, os, json, io
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import DecomposingRecordingPen
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from shapely.geometry import Polygon, MultiPolygon, box
from shapely.ops import unary_union
from shapely import affinity
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = HERE + '/art'
W, H = 1024, 217

def ttf(path):
    f = TTFont(path); f.flavor = None; b = io.BytesIO(); f.save(b); b.seek(0); return b

def korean(name, left, right, F):
    """white reflective plate with the blue band"""
    k = 3; im = Image.new('RGB', (W * k, H * k), (12, 13, 15)); d = ImageDraw.Draw(im); s = W * k / 520
    r = lambda a, c, rad: d.rounded_rectangle([a[0] * s, a[1] * s, a[2] * s, a[3] * s], rad * s, fill=c)
    r((0, 0, 520, 110), (196, 199, 202), 9); r((1.2, 1.2, 518.8, 108.8), (238, 240, 240), 8)
    # pressed rim
    d.rounded_rectangle([4.2 * s, 4.2 * s, 515.8 * s, 105.8 * s], 5.5 * s, outline=(30, 31, 34), width=int(1.5 * s))
    # blue band with the national mark and KOR
    d.rounded_rectangle([5.6 * s, 5.6 * s, 52 * s, 104.4 * s], 4 * s, fill=(28, 74, 158)); d.rectangle([40 * s, 5.6 * s, 52 * s, 104.4 * s], fill=(28, 74, 158))
    cx, cy, R = 28.8 * s, 38 * s, 12.5 * s; d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=(226, 232, 240)); d.pieslice([cx - R * .84, cy - R * .84, cx + R * .84, cy + R * .84], 180 + 28, 360 + 28, fill=(196, 44, 58)); d.pieslice([cx - R * .84, cy - R * .84, cx + R * .84, cy + R * .84], 28, 180 + 28, fill=(28, 74, 158))
    import math
    for sg, col in ((1, (196, 44, 58)), (-1, (28, 74, 158))):
        a = math.radians(28); ex, ey = cx - sg * math.cos(a) * R * .42, cy - sg * math.sin(a) * R * .42; q = R * .42; d.ellipse([ex - q, ey - q, ex + q, ey + q], fill=col)
    f = ImageFont.truetype(F['b'], int(17 * s)); d.text((28.8 * s, 80 * s), 'KOR', font=f, fill=(238, 242, 246), anchor='mm')
    # characters: tall and narrow, like the real lettering
    def word(t, x0, x1, font, size, sx=1.0):
        fo = ImageFont.truetype(font, int(size * s)); l, tp, rr, b = fo.getbbox(t); g = Image.new('L', (rr - l + 40, b - tp + 40), 0); ImageDraw.Draw(g).text((20 - l, 20 - tp), t, font=fo, fill=255); g = g.crop(g.getbbox()); return g
    items = [(c, 'd') for c in left[:-1]] + [(left[-1], 'h')] + [(' ', 's')] + [(c, 'd') for c in right]
    cw = {'d': 48.5, 'h': 56, 's': 8.5}; tot = sum(cw[k2] for _, k2 in items); x = 58 + (510 - 58 - tot) / 2
    for c, k2 in items:
        w = cw[k2]
        if k2 != 's':
            g = word(c, 0, 0, F['x'] if k2 == 'd' else F['b'], 90); th = 76 if k2 == 'd' else 66; tw = min(w - 7.5, g.width / g.height * th * (.98 if k2 == 'd' else 1.02))
            if c == '1': tw = min(tw, 23)
            g = g.resize((int(tw * s), int(th * s)), Image.LANCZOS); im.paste((22, 23, 26), (int((x + (w - tw) / 2) * s), int((55 - th / 2) * s)), g)
        x += w
    for bx in (112, 408): d.ellipse([bx * s - 3 * s, 12.5 * s - 3 * s, bx * s + 3 * s, 12.5 * s + 3 * s], fill=(168, 172, 176)) if False else None
    im = im.resize((W, H), Image.LANCZOS); im.save(f'{OUT}/plate_{name}.png'); return im

def kei(name, F, J):
    """the little truck carries the same number in front as on its tailboard"""
    k = 3; w, h = 330, 165; WW = 768; HH = WW * h // w; im = Image.new('RGB', (WW * k, HH * k), (12, 13, 15)); d = ImageDraw.Draw(im); s = WW * k / w
    d.rounded_rectangle([0, 0, w * s, h * s], 9 * s, fill=(188, 190, 188)); d.rounded_rectangle([1.2 * s, 1.2 * s, (w - 1.2) * s, (h - 1.2) * s], 8 * s, fill=(232, 233, 228)); g = (34, 52, 44)
    d.text((w * .5 * s, 34 * s), '東京', font=ImageFont.truetype(J, int(42 * s)), fill=g, anchor='mm'); d.text((36 * s, 106 * s), 'は', font=ImageFont.truetype(J, int(40 * s)), fill=g, anchor='mm')
    d.text((190 * s, 107 * s), '12-456', font=ImageFont.truetype(F['x'], int(68 * s)), fill=g, anchor='mm'); im = im.resize((WW, HH), Image.LANCZOS); im.save(f'{OUT}/plate_{name}.png'); return im

# ---- monogram
def glyph(font, ch):
    gs = font.getGlyphSet(); pen = DecomposingRecordingPen(gs); gs[font.getBestCmap()[ord(ch)]].draw(pen); rings, cur = [], []
    def lerp(a, b, t): return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
    for op, a in pen.value:
        if op == 'moveTo': cur = [a[0]]
        elif op == 'lineTo': cur.append(a[0])
        elif op == 'qCurveTo':
            pts = list(a); p0 = cur[-1]
            for i in range(len(pts) - 1):
                c = pts[i]; e = pts[i + 1] if i == len(pts) - 2 else ((pts[i][0] + pts[i + 1][0]) / 2, (pts[i][1] + pts[i + 1][1]) / 2)
                for k in range(1, 7): t = k / 6; cur.append(lerp(lerp(p0, c, t), lerp(c, e, t), t))
                p0 = e
        elif op == 'curveTo':
            p0 = cur[-1]; c1, c2, e = a
            for k in range(1, 9): t = k / 8; q = lerp(lerp(p0, c1, t), lerp(c1, c2, t), t); r = lerp(lerp(c1, c2, t), lerp(c2, e, t), t); cur.append(lerp(q, r, t))
        elif op in ('closePath', 'endPath'):
            if len(cur) > 2: rings.append(cur)
    P = [Polygon(r).buffer(0) for r in rings]; P.sort(key=lambda p: -p.area); out = Polygon()
    for p in P: out = out.difference(p) if out.contains(p.representative_point()) else out.union(p)
    return out

def monogram(serif):
    f = TTFont(serif); R = glyph(f, 'R'); a, b, c, d = R.bounds; R = affinity.translate(R, -a, -b); h = d - b; R = affinity.scale(R, 1 / h * .84, 1 / h, origin=(0, 0)).buffer(.011, join_style=2); w = R.bounds[2]
    A = affinity.translate(R, 0, .16); B = affinity.translate(R, w * .37, -.16); g = .022
    # woven: the first R lies above the second in the upper half, below it in the lower half
    hi, lo = box(-9, .60, 9, 9), box(-9, -9, 9, .60)
    A2 = unary_union([A.intersection(hi), A.difference(B.buffer(g)).intersection(lo)]); B2 = unary_union([B.difference(A.buffer(g)).intersection(hi), B.intersection(lo)])
    M = unary_union([A2.buffer(.002), B2.buffer(.002)]); x0, y0, x1, y1 = M.bounds; M = affinity.translate(M, -(x0 + x1) / 2, -(y0 + y1) / 2); s = 1 / (y1 - y0); return affinity.scale(M, s, s, origin=(0, 0))

def word(serif, t, gap):
    f = TTFont(serif); x = 0; L = []
    for ch in t:
        g = glyph(f, ch); a, b, c, d = g.bounds; L.append(affinity.translate(g, x - a, 0)); x += c - a + gap * f['head'].unitsPerEm
    U = unary_union(L); a, b, c, d = U.bounds; s = 1 / (d - b); return affinity.scale(affinity.translate(U, -(a + c) / 2, -(b + d) / 2), s, s, origin=(0, 0))

def rings(M, tol):
    M = M.simplify(tol); L = list(M.geoms) if isinstance(M, MultiPolygon) else [M]; r = lambda q: [[round(x, 4), round(y, 4)] for x, y in list(q.coords)[:-1]]
    return [[r(p.exterior), *[r(i) for i in p.interiors]] for p in L if p.area > 2e-5]

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); D = sys.argv[1]; F = {k: OUT + f'/_{k}.ttf' for k in 'xb'}
    open(F['x'], 'wb').write(ttf(D + '/Pretendard-ExtraBold.woff2').read()); open(F['b'], 'wb').write(ttf(D + '/Pretendard-Bold.woff2').read())
    for n, l, r in [('ghost', '190리', '1904'), ('gls', '160미', '1921'), ('turbo', '911시', '0992'), ('ray', '201디', '1711'), ('coupe', '472비', '0472'), ('ranger', '197지', '1970'), ('monster', '660기', '6666')]: korean(n, l, r, F)
    J = next((p for p in sys.argv[2:] if os.path.exists(p)), None)
    if J: kei('kei', F, J)
    S = '/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf'; json.dump({'rr': rings(monogram(S.replace('-Bold', '-Regular')), .003), 'rolls': rings(word(S, 'ROLLS', .07), .012), 'royce': rings(word(S, 'ROYCE', .07), .012)}, open(OUT + '/rr.json', 'w'), separators=(',', ':'))
    for k in F.values(): os.remove(k)
    q = json.load(open(OUT + '/rr.json')); print({k: (len(v), sum(len(r) for p in v for r in p)) for k, v in q.items()}, os.listdir(OUT))
