"""posezoom.py pose.npz out.jpg cx,cy,cz span az,el ...   the two bodies of a pose, close"""
import sys, json, numpy as np, cv2
sys.path.insert(0, '/home/user/Runner/su-film/src'); sys.path.insert(0, '/tmp/claude-0/s/673020358756/scratchpad/scripts'); import body, clothview as cv
a = sys.argv[1:]; Q = json.load(open('/tmp/claude-0/s/673020358756/scratchpad/paths.json')); p = body.Person(Q['body'], Q['h2b'], f"{Q['actors']}/son/base.npz"); d = np.load(a[0]); bf = cv.tri(p.quads); P = np.r_[d['south_V'], d['north_V']].astype(float); F = np.r_[bf, bf + len(p.V)]; C = np.r_[np.tile([.30, .52, .36], (len(bf), 1)), np.tile([.30, .46, .62], (len(bf), 1))]
c = tuple(map(float, a[2].split(','))); n = len(a) - 4; k = (n + 1) // 2 if n > 3 else n; L = [cv.shade(P, F, C, *map(float, v.split(',')), W=430, H=430, c=c, span=float(a[3])) for v in a[4:]]; I = np.vstack([np.hstack(L[i:i + k]) for i in range(0, n, k)]); cv2.imwrite(a[1], (np.clip(I, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8), [1, 90])
