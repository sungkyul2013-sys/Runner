# Check the continuous Buchstab identity for a level-2 box decomposed to level 4:
# density S(B_{p1p2}, p2) = S(B_{p1p2}, z) - Sum_3 S(B_{p1p2p3}, z3) + Sum_4 S(B_{p1..p4}, p4)
# with cofactor exponent y = 1 - a1 - a2, z = x^th, z3 = x^th3 (constant here).
import numpy as np
from scipy.integrate import quad
# Buchstab omega on a fine grid via (u w(u))' = w(u-1), w=1/u on [1,2]
H = 1e-4; U = np.arange(1.0, 12.0 + H, H); W = np.zeros_like(U)
m2 = U <= 2.0; W[m2] = 1.0 / U[m2]
uw = U * W
for i in range(len(U)):
    if U[i] > 2.0:
        # trapezoid integration of w(u-1)
        j = int(round((U[i] - 1.0 - 1.0) / H))
        uw[i] = uw[i-1] + 0.5 * H * (W[j] + W[j-1]); W[i] = uw[i] / U[i]
def om(u):
    if u < 1.0: return 0.0
    if u > 12.0: return 0.5614594835668851
    return float(np.interp(u, U, W))
for (a1, a2, th, th3) in [(0.40, 0.30, 0.07, 0.07), (0.35, 0.30, 0.06, 0.05), (0.45, 0.28, 0.06, 0.06)]:
    y = 1 - a1 - a2
    lhs = om(y / a2) / a2
    s0 = om(y / th) / th
    s3 = quad(lambda a3: om((y - a3) / th3) / (th3 * a3), th, a2, limit=400, points=[y-th3])[0]
    s4c = quad(lambda a3: quad(lambda a4: om((y - a3 - a4) / a4) / a4**2, th3, a3, limit=200)[0] / a3, th, a2, limit=200)[0]
    # singular part: products p1 p2 p3 p4 = x exactly, a4 = y - a3 in [th3, a3)
    lo, hi = max(th, y / 2), min(a2, y - th3)
    s4s = quad(lambda a3: 1.0 / (a3 * (y - a3)), lo, hi)[0] if hi > lo else 0.0
    print(f"a=({a1},{a2}) y={y:.2f} th={th} th3={th3}: LHS={lhs:.4f}  RHS(no singular)={s0 - s3 + s4c:.4f}  "
          f"RHS(+singular)={s0 - s3 + s4c + s4s:.4f}  singular={s4s:.4f}  [cont. 4-fold={s4c:.4f}]")
