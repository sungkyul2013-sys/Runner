# V6 independent checks (Appendix D): Buchstab omega, composite weights (7'), monotonicity, Lemma D.6 identity.
# Independent of d2check.py: omega built with mpmath (closed forms on [1,3], delay-equation quadrature beyond).
import mpmath as mp
mp.mp.dps = 30

def om_closed(u):
    u = mp.mpf(u)
    if u < 1: return mp.mpf(0)
    if u <= 2: return 1/u
    if u <= 3: return (1 + mp.log(u - 1))/u
    raise ValueError
# omega on [3,5]: u w(u) = 3 w(3) + int_3^u w(v-1) dv  (w(v-1) closed on [2,4] only for v<=4; build [3,4] then [4,5])
def om(u):
    u = mp.mpf(u)
    if u <= 3: return om_closed(u)
    if u <= 4:
        return (3*om_closed(3) + mp.quad(lambda v: om_closed(v - 1), [3] + ([3.0] if False else []) + [u]))/u
    if u <= 5:
        F4 = 4*om(4)
        return (F4 + mp.quad(lambda v: om(v - 1), [4] + ([4.0] if False else []) + [u]))/u
    raise ValueError

w2 = lambda u: mp.log(u - 1)/u if u >= 2 else mp.mpf(0)          # two-prime part
def w3(u):                                                          # three-prime part: u w3(u) = int_2^{u-1} w2
    u = mp.mpf(u)
    if u <= 3: return mp.mpf(0)
    return mp.quad(w2, [2, u - 1])/u

print("1) omega = 1/u + w2 + w3 on [3,4] (should be ~0):")
print("   max |diff| =", mp.nstr(max(abs(om(u) - (1/u + w2(u) + w3(u))) for u in mp.linspace(3, 4, 41)), 5))
print("   omega(2.7632228343518967) =", mp.nstr(om('2.7632228343518967'), 10), " omega(3) =", mp.nstr(om(3), 10))

print("2) composite weights (7'): two primes  int_{a3}^{s/2} dc/(c(s-c)) vs log(u-1)/s")
for (a3, s) in [(0.10, 0.25), (0.148, 0.296), (0.12, 0.40), (0.09, 0.33)]:
    lhs = mp.quad(lambda c: 1/(c*(s - c)), [a3, s/2]); u = s/a3
    print(f"   a3={a3} s={s} u={u:.3f}: integral={mp.nstr(lhs,12)}  log(u-1)/s={mp.nstr(mp.log(u-1)/s,12)}")
print("   three primes  iint_{a3<=c1<=c2<=c3, c1+c2+c3=s} dc1 dc2/(c1 c2 c3) vs w3(u)/a3")
for (a3, s) in [(0.09, 0.33), (0.08, 0.30), (0.10, 0.39)]:
    def inner(c1):
        lo, hi = c1, (s - c1)/2
        if hi <= lo: return mp.mpf(0)
        return mp.quad(lambda c2: 1/(c1*c2*(s - c1 - c2)), [lo, hi])
    lhs = mp.quad(inner, [a3, s/3]); u = s/a3
    print(f"   a3={a3} s={s} u={u:.3f}: integral={mp.nstr(lhs,12)}  w3(u)/a3={mp.nstr(w3(u)/a3,12)}")

print("3) monotonicity used by the code (7.6, 8.4)")
d2 = [w2(u) for u in mp.linspace(2, 4.59, 260)]
print("   w2 increasing on [2,4.59]:", all(d2[i] < d2[i+1] for i in range(len(d2)-1)),
      "; argmax of w2 ~", mp.nstr(mp.findroot(lambda u: u/(u-1) - mp.log(u-1), 4.6), 8))
d3 = [w3(u) for u in mp.linspace(3, 4, 101)]
print("   w3 increasing on [3,4]:", all(d3[i] < d3[i+1] for i in range(len(d3)-1)))
# sup(omega(u)-1/u) on [ul,uu] <= sup omega - 1/uu (4D composite, kind 2)
ok = True
for ul, uu in [(2.2, 3.4), (3.0, 4.0), (2.9, 4.9), (2.5, 2.9)]:
    lhs = max(om(u) - 1/u for u in mp.linspace(ul, uu, 60))
    rhs = max(om(u) for u in mp.linspace(ul, uu, 60)) - 1/mp.mpf(uu)
    ok &= lhs <= rhs + mp.mpf('1e-20')
print("   sup(omega-1/u) <= sup omega - 1/uu on samples:", ok)

print("4) Lemma D.6 identity: int_w^{sqrt Y} omega(u_t) dt/(t log^2 t) = (1/log Y) int_2^u omega(v-1) dv, and 1+int_2^u omega(v-1)dv = u omega(u)")
LY = mp.mpf(100)  # log Y
for u in [2.5, 3.0, 3.7, 4.6]:
    lw = LY/u
    # substitute s = log t: int_{lw}^{LY/2} omega(LY/s - 1) ds / s^2
    bps = sorted(set([lw, LY/2] + [LY/k for k in (3, 4, 5) if lw < LY/k < LY/2]))
    lhs = mp.quad(lambda s: om(LY/s - 1)/s**2, bps)
    rhs = mp.quad(lambda v: om(v - 1), [2] + [b for b in (3, 4, 5) if b < u] + [u])/LY
    print(f"   u={u}: lhs*logY={mp.nstr(lhs*LY,12)} rhs*logY={mp.nstr(rhs*LY,12)}  1+int={mp.nstr(1+rhs*LY,12)} u*omega(u)={mp.nstr(u*om(u),12)}")
