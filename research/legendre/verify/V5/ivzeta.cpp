// Interval-arithmetic version of src/zeta_tablegen_flags.cpp (zeta table) with ZT1=1, for verification task V5.
// Same principles as ivtg.cpp:
//  - cell bounds, sigma split points (sigma = m/640), constants (r = 6/125, 18/5, 12/5, 9/2, 4/3, 18/19, 72/19, 112/19,
//    k/(k+1), 2/(4k+3), 4k/(4k+3), 4-2/jk, 7/4, 11/4, 5/2, 3/2, gammas, convex weights) and every candidate exponent are
//    outward-rounded intervals; maxdiff() gives a rigorous upper bound, and a test passes only if it is <= the tolerance;
//  - applicability conditions are decided exactly with integers (128-bit where needed):
//      Watt  M <= T                : m_max <= 1/2           (the double code's +1e-12 slack removed)
//      BCR   M <= T_1^{17/33}, ZT1=1: m_max <= (17/33) min(alpha_0, 1/2) - 10^-9   (program's margin kept)
//      DI    N >= K                : exact (the double code's -1e-12 slack removed)
//      Prop 12.1 / (12.1) q-ranges, gamma q <= tau, sigma >= 0.7, w-ranges: exact
//      Bourgain cut (a pass)       : alpha_0 (sigma_0 - 1/2) > 13/168 + 10^-9 exactly
//      fast pass (a pass)          : au1 < 1/2 - 10^-9 and au2 < 1/4 + 6/125 - 10^-9 (or symmetric), exactly
//      fast reject (9^3 grid)      : grid points sigma = i/10 exactly, cell midpoint as an interval
#include <cstdlib>
#include <iostream>
#include <fstream>
#include <vector>
#include <cmath>
#include <algorithm>
#include <thread>
#include <atomic>
#include <chrono>
#include <cstdint>
#include <string>
#include "iv.h"

typedef __int128 i128;
struct TI { I c0; I A[3]; I B[3]; };
struct CI { std::vector<TI> terms; int prop12_mask = 0; };

static int N;
static I TAUI, RI;
static I SIG[513];
static const double T1TOL = -1e-9, T2TOL = -1e-12, T57TOL = -1e-9;
static int TG_DEPTH = 7, TG_SPLIT58 = 0;
static const long long E9 = 1000000000LL;

static TI T(I c0, I a, I b, const int ws[3]) {
    TI t; t.c0 = c0;
    for (int k = 0; k < 3; ++k) { t.A[k] = a * ival(ws[k]); t.B[k] = -(b * ival(ws[k])); }
    return t;
}
static TI TD(I c0, I A0, I A1, I A2, I B0, I B1, I B2) { TI t; t.c0 = c0; t.A[0] = A0; t.A[1] = A1; t.A[2] = A2; t.B[0] = B0; t.B[1] = B1; t.B[2] = B2; return t; }

static void add_gm12_1(std::vector<CI>& out, const int ws[3], int ga, int gb, int k) {
    I gam = (ga > 0) ? rat(ga, gb) : ival(0);
    auto make_term = [&](I c_T, I a_N, I b_N) -> TI {
        I c0, a;
        if (ga <= 0) { c0 = c_T * TAUI; a = a_N; }
        else { c0 = TAUI; a = a_N + (c_T - ival(1)) * gam; }
        return T(c0, a, b_N, ws);
    };
    I c1 = rat(k, k + 1), c2 = rat(2, 4 * k + 3), d2 = rat(4 * k, 4 * k + 3);
    CI c;
    c.terms.push_back(make_term(ival(0), ival(2), ival(2)));
    c.terms.push_back(make_term(ival(0), ival(5), ival(6)));
    c.terms.push_back(make_term(c1, ival(4) * c1, ival(6) * c1));
    c.terms.push_back(make_term(c2, ival(5) * d2, ival(6) * d2));
    c.terms.push_back(make_term(rat(4, 3), ival(2), ival(4)));
    c.terms.push_back(make_term(rat(1, 2), ival(3), ival(4)));
    c.terms.push_back(make_term(ival(1), rat(9, 2), ival(7)));
    c.terms.push_back(make_term(rat(18, 19), rat(72, 19), rat(112, 19)));
    out.push_back(std::move(c));
}
static CI cand_mvt(const int ws[3]) { CI c; c.terms.push_back(T(ival(0), ival(2), ival(2), ws)); c.terms.push_back(T(TAUI, ival(1), ival(2), ws)); return c; }
static CI cand_hux(const int ws[3]) { CI c; c.terms.push_back(T(ival(0), ival(2), ival(2), ws)); c.terms.push_back(T(TAUI, ival(4), ival(6), ws)); return c; }
static CI cand_hb(const int ws[3]) { CI c; c.terms.push_back(T(ival(0), ival(2), ival(2), ws)); c.terms.push_back(T(TAUI, ival(10), ival(13), ws)); return c; }
static CI cand_jut(const int ws[3], int jk) {
    I a1 = ival(4) - rat(2, jk), b1 = ival(6) - rat(2, jk);
    I a2 = ival(6 * jk), b2 = ival(8 * jk);
    CI c; c.terms.push_back(T(ival(0), ival(2), ival(2), ws)); c.terms.push_back(T(TAUI, a1, b1, ws)); c.terms.push_back(T(TAUI, a2, b2, ws)); return c;
}
static CI cand_gm11(const int ws[3]) {
    CI c; c.terms.push_back(T(ival(0), ival(2), ival(2), ws)); c.terms.push_back(T(ival(0), rat(18, 5), ival(4), ws));
    c.terms.push_back(T(TAUI, rat(12, 5), ival(4), ws)); return c;
}
static CI cand_p121(const int ws[3], int mask, int k) {
    I c1 = rat(k, k + 1), c2 = rat(2, 4 * k + 3), d2 = rat(4 * k, 4 * k + 3);
    CI c; c.prop12_mask = mask;
    c.terms.push_back(T(ival(0), ival(2), ival(2), ws));
    c.terms.push_back(T(rat(1, 2) * TAUI, ival(3), ival(4), ws));
    c.terms.push_back(T(c1 * TAUI, ival(4) * c1, ival(6) * c1, ws));
    c.terms.push_back(T(c2 * TAUI, ival(5) * d2, ival(6) * d2, ws));
    return c;
}
static CI combine(const CI& ca, const CI& cb, I th, I om) {
    CI comb; comb.prop12_mask = ca.prop12_mask | cb.prop12_mask;
    for (const auto& ta : ca.terms)
        for (const auto& tb : cb.terms) {
            TI t; t.c0 = th * ta.c0 + om * tb.c0;
            for (int k = 0; k < 3; ++k) { t.A[k] = th * ta.A[k] + om * tb.A[k]; t.B[k] = th * ta.B[k] + om * tb.B[k]; }
            comb.terms.push_back(t);
        }
    return comb;
}

struct Cell { int i, j; long long aln[3], aun[3]; I al[3], au[3], am[3]; };

static std::vector<CI> build_zeta_cands_base(const Cell& C) {
    std::vector<CI> cands;
    I z = ival(0);
    cands.push_back(CI{{TD(TAUI, z, z, z, z, z, z)}, 0});
    std::vector<CI> a_bounds;
    a_bounds.push_back(CI{{TD(TAUI, ival(2), z, z, ival(-4), z, z)}, 0});
    a_bounds.push_back(CI{{TD(ival(2) * TAUI, ival(6), z, z, ival(-12), z, z)}, 0});
    const long long i = C.i;
    for (int w1 = 0; w1 <= 6; ++w1)
        for (int w2 = 0; w2 <= 6; ++w2) {
            if (w1 == 0 && w2 == 0) continue;
            long long M = w1 * C.aun[1] + w2 * C.aun[2];          // m_max = M/N
            // Watt (ZT1=1: height tau, double slack +1e-12 removed): M/N <= 1/2
            if (2 * M <= (long long)N) {
                CI c;
                c.terms.push_back(TD(TAUI, ival(2), ival(w1), ival(w2), ival(-4), ival(-2 * w1), ival(-2 * w2)));
                c.terms.push_back(TD(rat(1, 2) * TAUI, ival(2), ival(3 * w1), ival(3 * w2), ival(-4), ival(-2 * w1), ival(-2 * w2)));
                a_bounds.push_back(std::move(c));
            }
            // BCR (ZT1=1): M/N <= (17/33) min(i/N, 1/2) - 10^-9
            bool bcr;
            if (2 * i < (long long)N) bcr = (i128)33 * E9 * M <= (i128)17 * E9 * i - (i128)33 * N;
            else bcr = (i128)66 * E9 * M <= (i128)17 * E9 * N - (i128)66 * N;
            if (bcr) {
                CI c; c.terms.push_back(TD(TAUI, ival(1), ival(w1), ival(w2), ival(-2), ival(-2 * w1), ival(-2 * w2)));
                a_bounds.push_back(std::move(c));
            }
        }
    // Deshouillers-Iwaniec
    for (int w1 = 1; w1 <= 4; ++w1)
        for (int w2 = 1; w2 <= 4; ++w2) {
            I h = rat(1, 2) * TAUI;
            if ((long long)w1 * C.aln[1] >= (long long)w2 * C.aun[2]) {
                CI c;
                c.terms.push_back(TD(TAUI, ival(1), ival(w1), ival(w2), ival(-2), ival(-2 * w1), ival(-2 * w2)));
                c.terms.push_back(TD(h, ival(1), rat(7 * w1, 4), ival(2 * w2), ival(-2), ival(-2 * w1), ival(-2 * w2)));
                c.terms.push_back(TD(h, ival(1), ival(2 * w1), rat(3 * w2, 2), ival(-2), ival(-2 * w1), ival(-2 * w2)));
                c.terms.push_back(TD(ival(0), ival(1), rat(11 * w1, 4), rat(5 * w2, 2), ival(-2), ival(-2 * w1), ival(-2 * w2)));
                a_bounds.push_back(std::move(c));
            }
            if ((long long)w2 * C.aln[2] >= (long long)w1 * C.aun[1]) {
                CI c;
                c.terms.push_back(TD(TAUI, ival(1), ival(w1), ival(w2), ival(-2), ival(-2 * w1), ival(-2 * w2)));
                c.terms.push_back(TD(h, ival(1), ival(2 * w1), rat(7 * w2, 4), ival(-2), ival(-2 * w1), ival(-2 * w2)));
                c.terms.push_back(TD(h, ival(1), rat(3 * w1, 2), ival(2 * w2), ival(-2), ival(-2 * w1), ival(-2 * w2)));
                c.terms.push_back(TD(ival(0), ival(1), rat(5 * w1, 2), rat(11 * w2, 4), ival(-2), ival(-2 * w1), ival(-2 * w2)));
                a_bounds.push_back(std::move(c));
            }
        }
    for (auto& c : a_bounds) cands.push_back(c);

    std::vector<CI> bc;
    for (int mask = 1; mask < 8; ++mask) {
        long long P = 0, Pm = 0;
        for (int k = 0; k < 3; ++k) if (mask & (1 << k)) { P += C.aln[k]; Pm += C.aun[k]; }
        if (P <= 0) continue;
        long long ce = (N + P - 1) / P;
        int wmax = (int)std::min<long long>(30, std::max<long long>(8, ce));
        for (int w = 1; w <= wmax; ++w) {
            if ((long long)w * P > 3LL * N) break;
            int ws[3] = { (mask & 1) ? w : 0, (mask & 2) ? w : 0, (mask & 4) ? w : 0 };
            bc.push_back(cand_mvt(ws));
            bc.push_back(cand_hux(ws));
            bc.push_back(cand_hb(ws));
            { static const int jks[] = {2, 3, 4, 5, 6}; for (int jk : jks) bc.push_back(cand_jut(ws, jk)); }
            bc.push_back(cand_gm11(ws));
            if (12LL * w * P >= 5LL * N && 2LL * w * Pm <= (long long)N) {
                static const int ks[] = {1, 2, 3, 4, 5, 6, 8};
                for (int k : ks) bc.push_back(cand_p121(ws, mask, k));
            }
            if (8LL * w * P >= 3LL * N && 2LL * w * Pm <= (long long)N) {
                static const int ks[] = {1, 2, 3, 4};
                for (int k : ks) add_gm12_1(bc, ws, 0, 1, k);
            }
            if (2LL * w * Pm <= (long long)N) {
                static const int gg[][2] = {{1, 1}, {11, 10}, {6, 5}, {4, 3}};
                static const int ks[] = {1, 2, 3};
                for (auto& g : gg) if (2LL * g[0] * w * Pm <= (long long)g[1] * N) for (int k : ks) add_gm12_1(bc, ws, g[0], g[1], k);
            }
        }
    }
    for (auto& c : bc) cands.push_back(c);

    static const int thn[][2] = {{1, 4}, {1, 3}, {1, 2}, {2, 3}, {3, 4}};
    size_t na = std::min(a_bounds.size(), (size_t)8);
    auto sumB = [](const TI& t) { return t.B[0].hi + t.B[1].hi + t.B[2].hi; };   // exact integers here
    for (auto& tq : thn) {
        I th = rat(tq[0], tq[1]), om = rat(tq[1] - tq[0], tq[1]);
        for (size_t ia = 0; ia < na; ++ia)
            for (const auto& cb : bc) {
                if (cb.terms.size() > 4 || (cb.terms.size() == 3 && sumB(cb.terms[2]) < -10.0) || (cb.terms.size() == 2 && sumB(cb.terms[1]) < -10.0)) continue;
                cands.push_back(combine(a_bounds[ia], cb, th, om));
            }
    }
    return cands;
}

static std::vector<CI> build_zeta_cands_extra(const Cell& C) {
    std::vector<CI> cands;
    I z = ival(0);
    std::vector<CI> a_bounds;
    a_bounds.push_back(CI{{TD(TAUI, z, z, z, z, z, z)}, 0});
    a_bounds.push_back(CI{{TD(TAUI, ival(2), z, z, ival(-4), z, z)}, 0});
    a_bounds.push_back(CI{{TD(ival(2) * TAUI, ival(6), z, z, ival(-12), z, z)}, 0});
    std::vector<CI> b_only, c_only;
    for (int mask : {2, 4}) {
        long long P = (mask == 2) ? C.aln[1] : C.aln[2];
        long long Pm = (mask == 2) ? C.aun[1] : C.aun[2];
        if (P <= 0) continue;
        long long ce = (N + P - 1) / P;
        int wmax = (int)std::min<long long>(12, std::max<long long>(4, ce));
        auto& vec = (mask == 2) ? b_only : c_only;
        for (int w = 1; w <= wmax; ++w) {
            if (2LL * w * P > 5LL * N) break;
            int ws[3] = { 0, (mask == 2) ? w : 0, (mask == 4) ? w : 0 };
            vec.push_back(cand_mvt(ws));
            vec.push_back(cand_hux(ws));
            vec.push_back(cand_gm11(ws));
            if (12LL * w * P >= 5LL * N && 2LL * w * Pm <= (long long)N) {
                static const int ks[] = {1, 2, 3, 4};
                for (int k : ks) vec.push_back(cand_p121(ws, mask, k));
            }
        }
    }
    static const int thn[][2] = {{1, 5}, {1, 4}, {1, 3}, {2, 5}, {1, 2}, {3, 5}, {2, 3}, {3, 4}, {4, 5}};
    for (auto& tq : thn) {
        I th = rat(tq[0], tq[1]), om = rat(tq[1] - tq[0], tq[1]);
        for (const auto& cb : b_only) for (const auto& cc : c_only) cands.push_back(combine(cb, cc, th, om));
    }
    for (auto& tq : thn) {
        I th = rat(tq[0], tq[1]), om = rat(tq[1] - tq[0], tq[1]);
        for (const auto& ca : a_bounds) {
            for (const auto& cb : b_only) cands.push_back(combine(ca, cb, th, om));
            for (const auto& cc : c_only) cands.push_back(combine(ca, cc, th, om));
        }
    }
    return cands;
}

static inline double maxdiff_ub(const TI& f, int tt, int X, const I al[3], const I au[3], const I sl[3], const I su[3]) {
    I c0 = f.c0;
    if (tt == 2) c0 = c0 - (TAUI + RI);
    double total = c0.hi;
    for (int k = 0; k < 3; ++k) {
        I Ak = f.A[k], Bk = f.B[k];
        if (tt == 0) { Ak = Ak - ival(1); Bk = Bk + ival(1); }
        else if (k != X) {
            if (tt == 1) { Ak = Ak - ival(2); Bk = Bk + ival(2); }
            else { Ak = Ak - ival(1); Bk = Bk + ival(2); }
        }
        I e1 = Ak + Bk * sl[k], e2 = Ak + Bk * su[k];
        double v = std::max(std::max((al[k] * e1).hi, (al[k] * e2).hi), std::max((au[k] * e1).hi, (au[k] * e2).hi));
        total = total + v;
    }
    return total;
}
static inline bool p12_ok(const CI& c, const int mlo[3]) {
    if (c.prop12_mask == 0) return true;
    for (int k = 0; k < 3; ++k) if ((c.prop12_mask & (1 << k)) && mlo[k] < 448) return false;
    return true;
}
static bool cand_passes_box(const CI& c, const I al[3], const I au[3], const int mlo[3], const int mhi[3]) {
    if (!p12_ok(c, mlo)) return false;
    I sl[3], su[3]; for (int k = 0; k < 3; ++k) { sl[k] = SIG[mlo[k]]; su[k] = SIG[mhi[k]]; }
    bool ok57 = true;
    for (const auto& f : c.terms) if (maxdiff_ub(f, 0, 0, al, au, sl, su) > T57TOL) { ok57 = false; break; }
    if (ok57) return true;
    for (int X = 1; X <= 2; ++X) {
        bool ok58 = true;
        for (const auto& f : c.terms)
            if (maxdiff_ub(f, 1, X, al, au, sl, su) > T1TOL || maxdiff_ub(f, 2, X, al, au, sl, su) > T2TOL) { ok58 = false; break; }
        if (ok58) return true;
    }
    return false;
}
static bool cand_meets(const CI& c, int tt, int X, const I al[3], const I au[3], const int mlo[3], const int mhi[3]) {
    if (!p12_ok(c, mlo)) return false;
    I sl[3], su[3]; for (int k = 0; k < 3; ++k) { sl[k] = SIG[mlo[k]]; su[k] = SIG[mhi[k]]; }
    double tol = (tt == 1) ? T1TOL : T2TOL;
    for (const auto& f : c.terms) if (maxdiff_ub(f, tt, X, al, au, sl, su) > tol) return false;
    return true;
}
static bool leaf_split_ok(const std::vector<CI>& cands, const I al[3], const I au[3], const int mlo[3], const int mhi[3]) {
    for (int X = 1; X <= 2; ++X) {
        bool m1 = false, m2 = false;
        for (const auto& c : cands) {
            if (!m1 && cand_meets(c, 1, X, al, au, mlo, mhi)) m1 = true;
            if (!m2 && cand_meets(c, 2, X, al, au, mlo, mhi)) m2 = true;
            if (m1 && m2) return true;
        }
    }
    return false;
}
// Bourgain cut: a0 (s0 - 1/2) > 13/168 + 10^-9 with a0 = an/ad, s0 = m/640
static inline bool bourgain_skip(long long an, long long ad, int m) {
    return (i128)an * (m - 320) * 168 * E9 > (i128)(13 * E9 + 168) * 640 * ad;
}
static bool rec(const std::vector<CI>& cands, const Cell& C, const int mlo[3], const int mhi[3], int depth) {
    if (bourgain_skip(C.aln[0], N, mlo[0])) return true;
    for (const auto& c : cands) if (cand_passes_box(c, C.al, C.au, mlo, mhi)) return true;
    if (TG_SPLIT58 && leaf_split_ok(cands, C.al, C.au, mlo, mhi)) return true;
    if (depth >= TG_DEPTH) return false;
    int mm[3];
    for (int k = 0; k < 3; ++k) { if ((mhi[k] - mlo[k]) % 2) { std::fprintf(stderr, "odd split\n"); std::abort(); } mm[k] = (mlo[k] + mhi[k]) / 2; }
    for (int oct = 0; oct < 8; ++oct) {
        int nl[3], nh[3];
        for (int k = 0; k < 3; ++k) { if (oct & (1 << k)) { nl[k] = mm[k]; nh[k] = mhi[k]; } else { nl[k] = mlo[k]; nh[k] = mm[k]; } }
        if (!rec(cands, C, nl, nh, depth + 1)) return false;
    }
    return true;
}
static bool check_with_cands(const std::vector<CI>& cands, const Cell& C) {
    for (int i0 = 0; i0 <= 8; ++i0)
        for (int i1 = 0; i1 <= 8; ++i1)
            for (int i2 = 0; i2 <= 8; ++i2) {
                int pm[3] = {64 * i0, 64 * i1, 64 * i2};
                if (bourgain_skip(C.aln[0] + C.aun[0], 2LL * N, pm[0])) continue;
                bool ok = false;
                for (const auto& c : cands) if (cand_passes_box(c, C.am, C.am, pm, pm)) { ok = true; break; }
                if (!ok && TG_SPLIT58 && leaf_split_ok(cands, C.am, C.am, pm, pm)) ok = true;
                if (!ok) return false;
            }
    int mlo[3] = {0, 0, 0}, mhi[3] = {512, 512, 512};
    return rec(cands, C, mlo, mhi, 0);
}

int main(int argc, char** argv) {
    if (argc < 5) { std::cerr << "Usage: ivzeta 0.048 N nthreads outpath  (ZT1=1 built in, r = 6/125)\n"; return 1; }
    if (std::string(argv[1]) != "0.048") { std::cerr << "r must be 0.048\n"; return 1; }
    if (std::getenv("NO_WATT_BCR") || std::getenv("NO_DI")) { std::cerr << "switches not supported\n"; return 1; }
    if (const char* e = std::getenv("TG_DEPTH")) TG_DEPTH = std::atoi(e);
    if (const char* e = std::getenv("TG_SPLIT58")) TG_SPLIT58 = std::atoi(e);
    if (TG_DEPTH > 9) { std::cerr << "depth > 9 not supported\n"; return 1; }
    N = std::atoi(argv[2]);
    int nthreads = std::atoi(argv[3]);
    const char* outpath = argv[4];
    double r_hdr = std::atof(argv[1]);
    iv_init();
    TAUI = rat(1, 2); RI = rat(6, 125);
    for (int m = 0; m <= 512; ++m) SIG[m] = rat(m, 640);

    auto t0 = std::chrono::steady_clock::now();
    std::vector<uint8_t> Tab((size_t)(N + 1) * (N + 1), 0);
    int i_start = (N + 3) / 4;                       // ceil(N/4)
    std::atomic<int> next_i{i_start};
    std::atomic<int> total_cert{0}, extra_cert{0}, fast_cnt{0};
    auto worker = [&]() {
        iv_init();
        int lc = 0, le = 0, lf = 0;
        while (true) {
            int i = next_i.fetch_add(1);
            if (i > N) break;
            for (int j = 0; j <= N; ++j) {
                if (N - i - j <= 0) continue;
                if (4LL * i < (long long)N) continue;
                Cell C; C.i = i; C.j = j;
                C.aln[0] = i; C.aln[1] = j; C.aln[2] = std::max<long long>(0, N - i - j - 2);
                C.aun[0] = i + 1; C.aun[1] = j + 1; C.aun[2] = N - i - j;
                // fast pass: (au1 < 1/2 - e && au2 < 1/4 + r - e) || (au2 < 1/2 - e && au1 < 1/4 + r - e), r = 6/125, e = 10^-9
                auto lt_half = [&](long long un) { return (i128)2 * E9 * un < (i128)E9 * N - 2LL * N; };
                auto lt_q = [&](long long un) { return (i128)500 * E9 * un < (i128)149 * E9 * N - 500LL * N; };
                if ((lt_half(C.aun[1]) && lt_q(C.aun[2])) || (lt_half(C.aun[2]) && lt_q(C.aun[1]))) {
                    Tab[(size_t)i * (N + 1) + j] = 1; lc++; lf++; continue;
                }
                for (int k = 0; k < 3; ++k) { C.al[k] = rat(C.aln[k], N); C.au[k] = rat(C.aun[k], N); C.am[k] = rat(C.aln[k] + C.aun[k], 2LL * N); }
                auto cb = build_zeta_cands_base(C);
                if (check_with_cands(cb, C)) { Tab[(size_t)i * (N + 1) + j] = 1; lc++; }
                else {
                    auto ce = build_zeta_cands_extra(C);
                    if (check_with_cands(ce, C)) { Tab[(size_t)i * (N + 1) + j] = 1; lc++; le++; }
                }
                iv_check();
            }
        }
        total_cert += lc; extra_cert += le; fast_cnt += lf;
    };
    std::vector<std::thread> threads;
    for (int t = 0; t < nthreads; ++t) threads.emplace_back(worker);
    for (auto& th : threads) th.join();
    int kit = 2;
    std::ofstream out(outpath, std::ios::binary);
    out.write((char*)&N, sizeof(int)); out.write((char*)&r_hdr, sizeof(double)); out.write((char*)&kit, sizeof(int));
    out.write((char*)Tab.data(), Tab.size()); out.close();
    double secs = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();
    std::cout << "IV Generated " << outpath << " N=" << N << " r=6/125 ZT1=1 depth=" << TG_DEPTH << " split58=" << TG_SPLIT58
              << " certified=" << total_cert.load() << " extra=" << extra_cert.load() << " fastpass=" << fast_cnt.load()
              << " (" << secs << "s)" << std::endl;
    return 0;
}
