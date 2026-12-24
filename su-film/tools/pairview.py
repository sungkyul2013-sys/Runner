"""pairview.py out.jpg pose.npz [az,el[,span[,cx,cy,cz]]]...   quick shaded look at the two men without clothes (the boy green, the elder blue)"""
import sys, json, numpy as np, cv2; sys.path.insert(0, '/home/user/Runner/su-film/src'); sys.path.insert(0, '/tmp/claude-0/s/673020358756/scratchpad/scripts'); import body, clothview as cv
S = '/tmp/claude-0/s/673020358756/scratchpad/'; Q = json.load(open(S + 'paths.json')); p = body.Person(Q['body'], Q['h2b'], f"{Q['actors']}/son/base.npz"); q = p.quads; F = np.r_[q[:, [0, 1, 2]], q[:, [0, 2, 3]]]; hd = p.isHead[F].all(1)
def look(H, views, size=(430, 460)):
    V = np.r_[H['south_V'], H['north_V']].astype(float); T = np.r_[F, F + len(p.V)]; C = np.r_[np.where(hd[:, None], [.62, .50, .40], [.30, .50, .34]), np.where(hd[:, None], [.45, .52, .72], [.30, .42, .60])]; I = []
    for v in views:
        v = [float(x) for x in v.split(',')]; az, el = v[:2]; span = v[2] if len(v) > 2 else .72; c = v[3:6] if len(v) > 5 else (.12, .92, .04); im = (np.clip(cv.shade(V, T, C, az, el, W=size[0], H=size[1], c=c, span=span), 0, 1) ** (1 / 2.2) * 255).astype(np.uint8).copy(); cv2.putText(im, f'{az:.0f},{el:.0f}', (6, 18), 0, .5, (0, 0, 0), 1, cv2.LINE_AA); I.append(im)
    return I
if __name__ == '__main__':
    I = look(np.load(sys.argv[2], allow_pickle=True), sys.argv[3:] or ['0,5', '45,5', '90,5', '135,5', '180,5', '225,5', '270,5', '315,5']); n = 4 if len(I) > 3 else len(I); I += [np.full_like(I[0], 255)] * (-len(I) % n); cv2.imwrite(sys.argv[1], np.vstack([np.hstack(I[i:i + n]) for i in range(0, len(I), n)]), [1, 90])
