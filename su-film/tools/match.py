"""match.py A.jpg B.jpg out.jpg '{"p":0.5,"at":[0.52,0.28]}'   A turns into B from the point `at` outwards. The front is torn paper: fibres at its edge, a thin shadow on what still lies below.
p 0..1 how far the sheet has grown; light: compass angle of the light in the picture (degrees, 0 = from the right, 90 = from above)"""
import sys, json, numpy as np, cv2
A, B, out, c = cv2.imread(sys.argv[1]), cv2.imread(sys.argv[2]), sys.argv[3], json.loads(sys.argv[4]) if len(sys.argv) > 4 else {}
h, w = A.shape[:2]; B = cv2.resize(B, (w, h), interpolation=cv2.INTER_AREA) if B.shape != A.shape else B; a, b = ((x.astype(np.float32) / 255) ** 2.2 for x in (A, B)); r = np.random.default_rng(c.get('seed', 5)); k = w / 1920.
def noise(cell, ax=1., ang=0.):
    n = r.random((int(h / cell / 1.) + 6, int(w / cell / ax) + 6), dtype=np.float32); n = cv2.resize(n, (w, h), interpolation=cv2.INTER_CUBIC); return n - .5
# fibres: short strokes in every direction, laid over each other
fib = np.zeros((h, w), np.float32); m = int(c.get('fibres', 26000)); P = r.random((m, 2)) * [w, h]; th = r.uniform(0, np.pi, m); L = np.exp(r.normal(np.log(17 * k), .55, m)); bend = r.normal(0, .5, m)
for (x, y), t, l, q in zip(P, th, L, bend): s = np.linspace(-.5, .5, 7); g = t + q * s; p = np.stack([x + l * s * np.cos(g), y + l * s * np.sin(g)], 1); cv2.polylines(fib, [np.round(p * 8).astype(np.int32)], False, float(r.uniform(.35, 1.)), 1, cv2.LINE_AA, 3)
fib = cv2.GaussianBlur(fib, (0, 0), .5 * k + .25)
yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); cx, cy = c.get('at', [.5, .5]); d = np.hypot((xx - cx * w), (yy - cy * h)); far = max(np.hypot(x * w - cx * w, y * h - cy * h) for x in (0, 1) for y in (0, 1)); v = d + (150 * noise(330 * k) + 90 * noise(120 * k) + 34 * noise(38 * k) + 12 * noise(12 * k)) * k - 20 * k * fib
f = c.get('p', .5) * (far + 160 * k); M = np.clip((f - v) / (2.2 * k) + .5, 0, 1); M = M * M * (3 - 2 * M)
az = np.radians(c.get('light', 152.)); sx, sy = -np.cos(az), np.sin(az)                         # the way the shadow falls (picture y runs down)
def moved(q, n): return cv2.warpAffine(q, np.float32([[1, 0, sx * n], [0, 1, sy * n]]), (w, h), borderMode=cv2.BORDER_REPLICATE)
sh = np.maximum(cv2.GaussianBlur(moved(M, 9 * k), (0, 0), 5 * k), .8 * cv2.GaussianBlur(moved(M, 3 * k), (0, 0), 1.6 * k)); thick = np.clip(M - moved(M, 2.2 * k), 0, 1); lo = np.clip(moved(M, -1.6 * k) * -1 + M, 0, 1)
band = np.exp(-np.clip(f - v, 0, None) / (70 * k))                                              # the newest paper still lifts a little: brighter where it faces the light
img = a * (1 - .74 * sh)[..., None] * (1 - M)[..., None] + b * (1 + .22 * band)[..., None] * M[..., None]; img = img * (1 + .55 * thick[..., None]) * (1 - .35 * lo[..., None])
cv2.imwrite(out, np.clip(np.clip(img, 0, 1) ** (1 / 2.2) * 255 + .5, 0, 255).astype(np.uint8), [1, 95]); print(out, img.shape)
