# V6: numerical sanity check of Lemma D.6 (a): #{n in (Y, Y(1+d)] : no prime factor < w} ~ d*Y*omega(u)/log w, w = Y^(1/u).
# This only illustrates the main term at a modest height; the lemma itself is asymptotic.
import numpy as np, math
def primes_upto(n):
    s = np.ones(n + 1, bool); s[:2] = False
    for p in range(2, int(n**0.5) + 1):
        if s[p]: s[p*p::p] = False
    return np.nonzero(s)[0]
def omega(u):
    if u < 1: return 0.0
    if u <= 2: return 1/u
    if u <= 3: return (1 + math.log(u - 1))/u
    # integrate F=u*omega beyond 3 with small steps
    h = 1e-4; uu = 3.0; F = 3*((1 + math.log(2))/3)
    tab = {}
    def om_lag(v):  # omega(v) for v<=u-1 (recursive, coarse ok for v<=4)
        return omega(v)
    while uu < u - 1e-12:
        st = min(h, u - uu)
        F += st*0.5*(om_lag(uu - 1) + om_lag(uu + st - 1)); uu += st
    return F/u
Y = 10**11; L = 2*10**7; d = L/Y
P = primes_upto(int(math.isqrt(Y + L)) + 1)
for u in [1.5, 2.2, 2.5, 3.0, 3.5, 4.0]:
    w = Y**(1/u)
    seg = np.ones(L, bool)            # represents n = Y+1 .. Y+L
    for p in P[P < w]:
        p = int(p); start = (-(Y + 1)) % p
        seg[start::p] = False
    if w > math.isqrt(Y + L):         # u < 2: only primes (and products of two primes >= w, none here) survive the small sieve,
        # sieve completely by primes up to sqrt and count primes >= w (all of them are >= Y > w)
        seg = np.ones(L, bool)
        for p in P:
            p = int(p); start = (-(Y + 1)) % p; seg[start::p] = False
    cnt = int(seg.sum()); pred = d*Y*omega(u)/math.log(w)
    print(f"u={u:4.2f} w={w:.3e}: count={cnt}  d*Y*omega(u)/log w={pred:.1f}  ratio={cnt/pred:.4f}")
