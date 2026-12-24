"""avaface.py yaw pitch id... : frontal pictures of the scan mesh with several averaged skins, for landmark detection"""
import sys; sys.path.insert(0, '/tmp/claude-0/s/673020358756/scratchpad/scripts'); import meshpic, numpy as np, cv2
A = '/tmp/claude-0/s/673020358756/scratchpad/work/ava/'; z = np.load(A + 'topo.npz'); V, T, F, FT = z['V'], z['T'], z['F'], z['FT']; Q = V * [-1, -1, 1]; Q = Q - Q.mean(0)
def rot(y, x=0.): cy, sy, cx, sx = np.cos(y), np.sin(y), np.cos(x), np.sin(x); return np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]).T @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]).T
if __name__ == '__main__':
    R = rot(np.radians(float(sys.argv[1])), np.radians(float(sys.argv[2]))); W = Q @ R; o = []
    for i in sys.argv[3:]:
        tex = cv2.imread(f'{A}mean/{i}.jpg').astype(np.float32) * [2.0, 1.45, 1.45]; P, c, f, r = meshpic.dense(W, F, T, FT, tex, .30); im, zb, ix = meshpic.splat(P, c, (900, 1100), 3.6, (0, 20)); im = cv2.medianBlur(np.clip(im, 0, 255).astype(np.uint8), 3); cv2.imwrite(f'{A}front_{i}.png', im); np.savez(f'{A}front_{i}.npz', zb=zb, R=R, scale=3.6, centre=[0, 20], size=[900, 1100]); o.append(cv2.resize(im, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA))
    cv2.imwrite('/tmp/claude-0/s/673020358756/scratchpad/renders/check/avafront.jpg', np.hstack(o[:4]), [1, 90])
