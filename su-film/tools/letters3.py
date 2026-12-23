"""The three wordings of the letter in the same hand, side by side (flat preview, no paper relief)."""
import sys, os, numpy as np, cv2
sys.path.insert(0, '/home/user/Runner/su-film/src'); import letter53 as L
from PIL import Image, ImageDraw, ImageFont
S = '/tmp/claude-0/s/673020358756/scratchpad'; F = S + '/assets/fonts_hand'; W, H, P = 148., 196., 9.
def sheet(rows, pitch, first, em, added=None, seed=5, fold=98.):
    rng = np.random.default_rng(seed); w, h = int(W * P), int(H * P); ink = np.zeros((h, w), np.float32); pen = np.zeros_like(ink); yy, xx = np.mgrid[0:h, 0:w].astype(np.float32) / P
    def put(dst, g):
        for c, m, X, Y in g: X, Y = int(round(X)), int(round(Y)); x0, y0, x1, y1 = max(X, 0), max(Y, 0), min(X + m.shape[1], w), min(Y + m.shape[0], h); dst[y0:y1, x0:x1] = np.maximum(dst[y0:y1, x0:x1], m[y0 - Y:y1 - Y, x0 - X:x1 - X])
    for i, t in enumerate(rows):
        f = ImageFont.truetype(f'{F}/{L.INK}', 200); q = t.rstrip('.'); n = sum(f.getlength(c) / 200 if c != ' ' else .46 for c in q) + .030 * (len(q) - 1); x0 = 19. + rng.normal(0, 1.2); y = first + pitch * i; x1 = min(x0 + n * em, 131.); put(ink, L.fit(t, f'{F}/{L.INK}', em, x0, x1, y, P, rng, 1.35, .030, slope=-.004 + rng.normal(0, .006)))
        if t.endswith('.'):
            r = np.nonzero(ink[int((y - .75 * em) * P):int((y + 2) * P)].max(0) > .3)[0].max() / P; cx, cy = r + 2.9, y - 1.9; a = np.arctan2(yy - cy, xx - cx); e = .95 * (1 + .05 * np.cos(2 * a + 1.1) + .035 * np.cos(3 * a)); ink = np.maximum(ink, np.clip((e - np.hypot(xx - cx, yy - cy)) * P + .5, 0, 1))
    if added:
        for v in np.linspace(0, 1, 200): px, py, rr = cx + .15 + 1.0 * np.sin(v * 1.5) - 2.6 * v ** 2.1, cy + .25 + 5.2 * v, .62 * (1 - v) ** .7 + .10; pen = np.maximum(pen, np.clip((rr - np.hypot(xx - px, yy - py)) * P + .5, 0, 1))
        put(pen, L.fit(added, f'{F}/{L.PEN}', em * .94, cx + 4.6, cx + 48.6, cy + 2.6, P, rng, 1.0, .10, slope=.006, tremor=1.))
    n = lambda s, k: cv2.resize(np.random.default_rng(k).normal(0, 1, (int(H / s) + 3, int(W / s) + 3)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC); base = np.array([.72, .82, .885]) * (1 + .020 * n(30, 1) + .012 * n(6, 2) + .012 * n(.5, 3))[..., None]; fx = np.exp(-((xx - 74) / .35) ** 2) + np.exp(-((yy - fold) / .35) ** 2); base = base * (1 - .16 * np.clip(fx, 0, 1))[..., None]
    base = base * (1 - ink[..., None] * .93) + np.array([.17, .115, .10]) * ink[..., None] * .93; g = np.clip(pen * (.80 + .22 * n(.35, 4)), 0, 1)[..., None]; return np.clip(base * (1 - g * .80) + np.array([.33, .32, .31]) * g * .80, 0, 1)
A = ['아우 보아라.', '가을에 마을이 탔다.', '어머니가 가셨다.', '순이도 갔다.', '나도 오래 못 간다.', '돌아오지 마라.', '이제 너를 기다리는', '사람은 아무도 없다.']
B = ['아우 보아라.', '가을에 마을이 탔다.', '어머니가 돌아가셨다.', '순이도 갔다.', '나도 간다.']
C = ['아우 보아라.', '가을에 마을이 불탔다.', '어머니가 돌아가셨다.', '순이도 갔다.', '돌아오지 마라.', '이제 너를 기다리는', '사람은 아무도 없다.', '나도 간다.']
im = [sheet(A, 19.6, 35.2, 12.4), sheet(B, 27.5, 39.6, 13.9, '천천히 와'), sheet(C, 19.6, 35.2, 12.4, '천천히 와')]
cv2.imwrite(S + '/work/letterC.png', (im[2] * 255).astype(np.uint8))
k = .48; im = [cv2.resize(i, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) for i in im]; h, w = im[0].shape[:2]; G = 26; can = np.full((h + 96 + G, w * 3 + G * 4, 3), .955, np.float32)
for i, a in enumerate(im): can[96:96 + h, G + i * (w + G):G + i * (w + G) + w] = a
I = Image.fromarray((can[..., ::-1] * 255).astype(np.uint8)); d = ImageDraw.Draw(I); ff = ImageFont.truetype(S + '/fonts/pretendard/package/dist/public/static/Pretendard-Bold.otf', 38)
for i, t in enumerate(('① 원래 편지', '② 지금 편지', '③ 되살린 편지 (제안)')): d.text((G + i * (w + G) + 4, 26), t, font=ff, fill=(40, 38, 36))
os.makedirs('/home/user/Runner/su-film/review2', exist_ok=True); I.save('/home/user/Runner/su-film/review2/letter_compare.jpg', quality=93); print(I.size)
