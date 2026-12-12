# V6: B-side main terms of Appendix D (7), (7'): compare the density in the ORIGINAL variables
# (rho components, t, ...) with the report's alpha-coordinate formulas (Jacobian 1, 1/(abc) = a_I/(a1 a2 a3 s3)).
# Also: size of the cofactor-1 ("singular") mass that the 6-step / 4D loss formulas omit, which is excluded
# only if the cofactor restriction (D.4) is applied inside the reversed chain.
import numpy as np
rng = np.random.default_rng(12345)

# omega: closed form on [1,3]; beyond, integrate F=u*omega, F'(u)=omega(u-1) on a fine grid (Simpson on halves)
H = 2e-5; UMAX = 14.0
us = np.arange(1.0, UMAX + H/2, H)
om_tab = np.where(us <= 2, 1/us, (1 + np.log(np.maximum(us - 1, 1e-300)))/us)
i3 = int(round(2.0/H))
F = us*om_tab
lag = int(round(1.0/H))
for i in range(i3 + 1, len(us)):
    F[i] = F[i-1] + 0.5*H*(om_tab[i-1-lag] + om_tab[i-lag])
    om_tab[i] = F[i]/us[i]
def omega(u):
    u = np.asarray(u, float)
    return np.where(u < 1, 0.0, np.interp(u, us, om_tab))

def mc(fun, lo, hi, n, reps=8):
    lo = np.asarray(lo, float); hi = np.asarray(hi, float); vol = np.prod(hi - lo)
    vals = []
    for _ in range(reps):
        X = lo + (hi - lo)*rng.random((n, len(lo)))
        vals.append(vol*np.mean(fun(X)))
    vals = np.array(vals)
    return vals.mean(), vals.std(ddof=1)/np.sqrt(reps)

def G_of(aI, th, top, n=400):
    # G(aI) = int_th^top omega((aI-t)/t) dt/t^2  (vectorised Gauss-Legendre)
    x, w = np.polynomial.legendre.leggauss(n)
    t = 0.5*(top - th)*x + 0.5*(top + th); w = 0.5*(top - th)*w
    return np.sum(w[None, :]*omega((aI[:, None] - t[None, :])/t[None, :])/t[None, :]**2, axis=1)

def check_3d(al, be, I, th, n=400000):
    al = np.array(al); be = np.array(be); top = be[I]/2
    others = [i for i in range(3) if i != I]
    # ORIGINAL variables: (a, b) = exponents of the two non-reversed p's, c = exponent of q, t = p4
    s_lo = 1 - be.sum(); s_hi = 1 - al.sum()
    def f_orig(X):
        a, b, c, t = X.T
        ex = np.empty((len(a), 3)); ex[:, others[0]] = a; ex[:, others[1]] = b
        ex[:, I] = 1 - a - b - c                       # reversed variable k = n/rho
        ok = np.all((ex >= al) & (ex <= be), axis=1) & (ex[:, 2] < ex[:, 1]) & (ex[:, 1] < ex[:, 0])
        aI = ex[:, I]
        return np.where(ok, omega((aI - t)/t)/(a*b*c*t*t), 0.0)
    lo = [al[others[0]], al[others[1]], s_lo, th]; hi = [be[others[0]], be[others[1]], s_hi, top]
    vo, eo = mc(f_orig, lo, hi, n)
    # REPORT formula in alpha coordinates: int_{B3 ordered} aI/(a1 a2 a3 s3) * G(aI) da
    def f_rep(X):
        a1, a2, a3 = X.T; s3 = 1 - a1 - a2 - a3; aI = X[:, I]
        ok = (a3 < a2) & (a2 < a1)
        return np.where(ok, aI/(a1*a2*a3*s3)*G_of(aI, th, top, 200), 0.0)
    vr, er = mc(f_rep, al, be, n//4)
    return vo, eo, vr, er

print("(7) 3D role reversal: original-variable density vs report formula")
cases = [((0.40675, 0.14925, 0.14806), (0.408, 0.1505, 0.14928), 0, 0.048),
         ((0.40675, 0.14925, 0.14928), (0.408, 0.1505, 0.1505), 0, 0.048),
         ((0.33, 0.22, 0.16), (0.335, 0.225, 0.165), 1, 0.04),
         ((0.33, 0.22, 0.16), (0.335, 0.225, 0.165), 2, 0.04)]
for al, be, I, th in cases:
    s3u = 1 - sum(al); print(f"  slice al={al} be={be} I={I} theta={th} u3_max={s3u/al[2]:.3f}")
    vo, eo, vr, er = check_3d(al, be, I, th)
    print(f"    original={vo:.6e} +- {eo:.1e}   formula={vr:.6e} +- {er:.1e}   ratio={vo/vr:.4f}")

print("(7') RR3C composite part q1 q2: original variables (a, b, c1, c2, t) vs a_I*w2(u3)/(a1 a2 a3^2) * G")
al = np.array((0.30, 0.20, 0.13)); be = np.array((0.305, 0.205, 0.135)); I = 0; th = 0.048; top = be[I]/2
def f_orig_c(X):
    a, b, c1, c2, t = X.T            # a = p2, b = p3, c1 <= c2 the two cofactor primes
    a1 = 1 - a - b - c1 - c2
    ok = (a1 >= al[0]) & (a1 <= be[0]) & (b < a) & (a < a1) & (c1 >= b) & (c1 <= c2)
    return np.where(ok, omega((a1 - t)/t)/(a*b*c1*c2*t*t), 0.0)
s_lo = 1 - be.sum(); s_hi = 1 - al.sum()
vo, eo = mc(f_orig_c, [al[1], al[2], al[2], s_lo/2 - 0.01, th], [be[1], be[2], s_hi/2, s_hi - al[2], top], 600000)
def f_rep_c(X):
    a1, a2, a3 = X.T; s3 = 1 - a1 - a2 - a3; u3 = s3/a3
    w2 = np.where(u3 >= 2, np.log(np.maximum(u3 - 1, 1e-300))/u3, 0.0)
    ok = (a3 < a2) & (a2 < a1)
    return np.where(ok, a1*w2/(a1*a2*a3*a3)*G_of(a1, th, top, 200), 0.0)
vr, er = mc(f_rep_c, al, be, 100000)
print(f"    original={vo:.6e} +- {eo:.1e}   formula={vr:.6e} +- {er:.1e}   ratio={vo/vr:.4f}")

print("(7') 6-step W3: original (a,b,c,t,t5,t6) vs a_I/(a1a2a3s3) * iiint omega((aI-t-t5-t6)/t6) dt dt5 dt6/(t t5 t6^2)")
al = np.array((0.40675, 0.14925, 0.14806)); be = np.array((0.408, 0.1505, 0.14928)); I = 0
th, w4, w5 = 0.048, 0.04, 0.03; top = be[0]/2
def f_orig_6(X):
    a, b, c, t, t5, t6 = X.T
    a1 = 1 - a - b - c
    ok = (a1 >= al[0]) & (a1 <= be[0]) & (b < a) & (a < a1) & (t5 < t) & (t6 < t5)
    return np.where(ok, omega((a1 - t - t5 - t6)/t6)/(a*b*c*t*t5*t6*t6), 0.0)
vo, eo = mc(f_orig_6, [al[1], al[2], 1 - be.sum(), th, w4, w5], [be[1], be[2], 1 - al.sum(), top, top, top], 800000)
def f_rep_6(X):
    a1, a2, a3, t, t5, t6 = X.T; s3 = 1 - a1 - a2 - a3
    ok = (a3 < a2) & (a2 < a1) & (t5 < t) & (t6 < t5)
    return np.where(ok, a1/(a1*a2*a3*s3)*omega((a1 - t - t5 - t6)/t6)/(t*t5*t6*t6), 0.0)
vr, er = mc(f_rep_6, [al[0], al[1], al[2], th, w4, w5], [be[0], be[1], be[2], top, top, top], 800000)
print(f"    original={vo:.6e} +- {eo:.1e}   formula={vr:.6e} +- {er:.1e}   ratio={vo/vr:.4f}")
# singular (cofactor 1) mass: k = p4 p5 p6, t6 = aI - t - t5 in [w5, t5): density a_I/(a1a2a3s3) * dt dt5/(t t5 t6)
def f_sing_6(X):
    a1, a2, a3, t, t5 = X.T; s3 = 1 - a1 - a2 - a3; t6 = a1 - t - t5
    ok = (a3 < a2) & (a2 < a1) & (t5 < t) & (t6 < t5) & (t6 >= w5)
    return np.where(ok, a1/(a1*a2*a3*s3)/(t*t5*t6), 0.0)
vs, es = mc(f_sing_6, [al[0], al[1], al[2], th, w4], [be[0], be[1], be[2], top, top], 800000)
print(f"    singular cofactor-1 mass (no restriction) = {vs:.6e} +- {es:.1e}  = {vs/vr:.2f} x W3 formula value")
# with the stage-p5 restriction k/(p4 p5) >= p5  <=>  t + 2 t5 <= aI, the singular set is empty:
def f_sing_6r(X):
    a1, a2, a3, t, t5 = X.T; s3 = 1 - a1 - a2 - a3; t6 = a1 - t - t5
    ok = (a3 < a2) & (a2 < a1) & (t5 < t) & (t6 < t5) & (t6 >= w5) & (t + 2*t5 <= a1)
    return np.where(ok, a1/(a1*a2*a3*s3)/(t*t5*t6), 0.0)
vs2, _ = mc(f_sing_6r, [al[0], al[1], al[2], th, w4], [be[0], be[1], be[2], top, top], 200000)
print(f"    singular mass with restriction t+2t5<=aI: {vs2:.3e} (empty set, as expected)")

print("(7') 4D: singular mass k = p5 p6 in W (t5+t6=aI) relative to the W formula, sample 4-level slice")
al4 = np.array((0.30, 0.20, 0.14, 0.12)); be4 = np.array((0.305, 0.205, 0.145, 0.125)); I = 2; z4, z5 = 0.03, 0.02
top = be4[I]/2
def f_W(X):
    a1, a2, a3, a4, t5, t6 = X.T; s4 = 1 - a1 - a2 - a3 - a4; aI = X[:, I]
    ok = (a4 < a3) & (a3 < a2) & (a2 < a1) & (t6 < t5) & (s4 >= a4)
    return np.where(ok, aI/(a1*a2*a3*a4*s4)*omega((aI - t5 - t6)/t6)/(t5*t6*t6), 0.0)
vW, eW = mc(f_W, [*al4, z4, z5], [*be4, top, top], 800000)
def f_S(X):
    a1, a2, a3, a4, t5 = X.T; s4 = 1 - a1 - a2 - a3 - a4; aI = X[:, I]; t6 = aI - t5
    ok = (a4 < a3) & (a3 < a2) & (a2 < a1) & (t6 < t5) & (t6 >= z5) & (s4 >= a4)
    return np.where(ok, aI/(a1*a2*a3*a4*s4)/(t5*t6), 0.0)
vS, eS = mc(f_S, [*al4, z4], [*be4, top], 800000)
print(f"    W formula = {vW:.4e} +- {eW:.1e};  singular mass (no restriction) = {vS:.4e} +- {eS:.1e}  ratio {vS/vW:.3f}")
