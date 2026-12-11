# Independent check of (D.2): for a level-3 slice with u3 < 2 and reversed index I, compare
#   I_exact = int_{B3, a3<a2<a1} [a_I/(a1 a2 a3 s3)] * int_theta^{beI/2} omega((a_I - t)/t) dt/t^2 da
# with the code's pure-discard bound  sum_leaves mI*beI*(1/p4l-1/p4u)*om_sup(ul4,uu4)  (no certification).
# The code decides per p4-leaf (discard / certify / refine), so the property that matters is per leaf:
#   mI*beI*(1/l-1/u)*om_sup(ul4,uu4)  >=  int_{B3, ordered} [a_I/(a1 a2 a3 s3)] * int_l^u omega((a_I-t)/t) dt/t^2 da.
# Both the total and every leaf are checked.  Usage: python3 -I d2check.py "a1l,a1u,a2l,a2u,a3l,a3u,I,theta" ...
# (I is 0-based: 0 = p1, 1 = p2, 2 = p3.)
import math, sys
import numpy as np

# omega(u) on a fine grid from the delay equation (u w(u))' = w(u-1), w = 1/u on [1,2]
H = 1e-5
UMAX = 12.0
N = int(round((UMAX - 1.0) / H)) + 1
us = 1.0 + H * np.arange(N)
w = np.zeros(N)
m2 = int(round(1.0 / H))            # index of u = 2
w[:m2 + 1] = 1.0 / us[:m2 + 1]
F = np.zeros(N)                     # F(u) = u w(u)
F[:m2 + 1] = 1.0
for i in range(m2 + 1, N):
    # F(u_i) = F(u_{i-1}) + int_{u_{i-1}}^{u_i} w(s-1) ds, trapezoid with w(s-1) at indices i-1-m1, i-m1 (m1 = 1/H)
    j0, j1 = i - 1 - int(round(1.0 / H)), i - int(round(1.0 / H))
    F[i] = F[i - 1] + 0.5 * H * (w[j0] + w[j1])
    w[i] = F[i] / us[i]
def omega(u):
    u = np.asarray(u, dtype=float)
    out = np.zeros_like(u)
    msk = u >= 1.0
    out[msk] = np.interp(u[msk], us, w)
    return out
# sanity: closed form on [2,3]
uu = np.linspace(2, 3, 11)
err = np.max(np.abs(omega(uu) - (1 + np.log(uu - 1)) / uu))
print(f"# omega check on [2,3]: max err {err:.2e};  omega(3)={float(omega(np.array([3.0]))[0]):.7f}")

def om_u(u):
    if u < 1.0: return 0.0
    if u <= 2.0: return 1.0 / u
    if u <= 3.0: return (1.0 + math.log(u - 1.0)) / u
    return 0.565
def om_sup(ul, uu):
    if uu < 1.0: return 0.0
    ul = max(ul, 1.0)
    m = max(om_u(ul), om_u(uu))
    us_ = 2.7632228343518967
    if ul <= us_ <= uu: m = max(m, om_u(us_))
    if ul <= 2.0 <= uu: m = max(m, 0.5)
    if ul <= 3.0 <= uu: m = max(m, (1 + math.log(2)) / 3)
    if uu > 3.0: m = max(m, 0.565)
    return m * (1 + 1e-12)

def gl(a, b, n):
    x, wt = np.polynomial.legendre.leggauss(n)
    return 0.5 * (b - a) * x + 0.5 * (a + b), 0.5 * (b - a) * wt

def ordered_integral(al, be, f, n=48):
    # int over a1 in [al0,be0], a2 in [al1, min(be1,a1)], a3 in [al2, min(be2,a2)] of f(a1,a2,a3)
    tot = 0.0
    x1, w1 = gl(al[0], be[0], n)
    for a1, c1 in zip(x1, w1):
        hi2 = min(be[1], a1)
        if hi2 <= al[1]: continue
        x2, w2 = gl(al[1], hi2, n)
        for a2, c2 in zip(x2, w2):
            hi3 = min(be[2], a2)
            if hi3 <= al[2]: continue
            x3, w3 = gl(al[2], hi3, n)
            tot += c1 * c2 * np.sum(w3 * f(a1, a2, x3))
    return tot

def meas_ordered(al, be):
    return ordered_integral(al, be, lambda a1, a2, a3: 1.0 / (a1 * a2 * a3 * a3))

def rr_meas_kind0(al, be, I, K=2):
    tot = 0.0
    for c in range(K ** 3):
        t = c; sal = []; sbe = []
        for i in range(3):
            q = t % K; t //= K
            wd = (be[i] - al[i]) / K
            sal.append(al[i] + q * wd)
            sbe.append(be[i] if q == K - 1 else al[i] + (q + 1) * wd)
        s_l = 1 - sum(sbe); s_u = 1 - sum(sal)
        if s_u < sal[2] - 1e-15: continue
        wgt = min(1.0, sbe[2] / s_l) if s_l > 1e-12 else 1.0
        m = meas_ordered(sal, sbe)
        if m <= 0: continue
        tot += m * wgt * sbe[I]
    return tot * (1 + 1e-12)

def leaves(lo, hi, depth, maxd, h):
    if hi <= lo + 1e-15: return []
    if depth >= maxd or (hi - lo) <= h: return [(lo, hi)]
    mid = 0.5 * (lo + hi)
    return leaves(lo, mid, depth + 1, maxd, h) + leaves(mid, hi, depth + 1, maxd, h)

def run(al, be, I, theta, rrd=6, h=0.005, n=24, nleaf=40):
    s3l = 1 - sum(be)
    meas3 = meas_ordered(al, be)
    meas_p3 = (be[2] / s3l) * meas3
    mI = min(meas_p3, rr_meas_kind0(al, be, I) / be[I])
    alI, beI = al[I], be[I]
    hi = 0.5 * beI
    lv = []
    for (l, u) in leaves(theta, hi, 0, rrd, h):
        if 2 * l > beI: continue
        ul4 = (alI - u) / u; uu4 = (beI - l) / l
        if uu4 < 1: continue
        lv.append((l, u, mI * beI * (1 / l - 1 / u) * om_sup(ul4, uu4)))
    code = sum(c for _, _, c in lv)
    # per-leaf t-quadrature nodes; G_vec(aI) = vector of int_l^u omega((aI-t)/t) dt/t^2 over leaves
    nodes = [gl(l, u, nleaf) for (l, u, _) in lv]
    def G_vec(aI):
        return np.array([np.sum(tw * omega((aI - tg) / tg) / tg ** 2) for (tg, tw) in nodes])
    L = len(lv)
    exact_leaf = np.zeros(L)
    x1, w1 = gl(al[0], be[0], n)
    for a1, c1 in zip(x1, w1):
        hi2 = min(be[1], a1)
        if hi2 <= al[1]: continue
        x2, w2 = gl(al[1], hi2, n)
        for a2, c2 in zip(x2, w2):
            hi3 = min(be[2], a2)
            if hi3 <= al[2]: continue
            x3, w3 = gl(al[2], hi3, n)
            s3 = 1 - a1 - a2 - x3
            if I < 2:
                aI = a1 if I == 0 else a2
                base = np.sum(w3 * aI / (a1 * a2 * x3 * s3))
                exact_leaf += c1 * c2 * base * G_vec(aI)
            else:
                for a3, c3, s in zip(x3, w3, s3):
                    exact_leaf += c1 * c2 * c3 * (a3 / (a1 * a2 * a3 * s)) * G_vec(a3)
    exact = float(np.sum(exact_leaf))
    worst = min(((c / e) if e > 0 else float("inf"), l, u) for (l, u, c), e in zip(lv, exact_leaf))
    nbad = sum(1 for (l, u, c), e in zip(lv, exact_leaf) if c < e)
    return meas3, meas_p3, mI, code, exact, L, nbad, worst

if __name__ == "__main__":
    for spec in sys.argv[1:]:
        v = [float(t) for t in spec.split(",")]
        al = [v[0], v[2], v[4]]; be = [v[1], v[3], v[5]]; I = int(v[6]); theta = v[7]
        meas3, meas_p3, mI, code, exact, L, nbad, worst = run(al, be, I, theta)
        print(f"slice {al} {be} I={I} theta={theta}: meas3={meas3:.6e} meas_p3={meas_p3:.6e} mI={mI:.6e} "
              f"code_discard={code:.6e} exact={exact:.6e} ratio={code/exact:.4f} | leaves={L} "
              f"leaf_fail={nbad} min_leaf_ratio={worst[0]:.4f} at t=[{worst[1]:.5f},{worst[2]:.5f}]", flush=True)
