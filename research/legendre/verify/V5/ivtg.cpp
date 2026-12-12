// Interval-arithmetic version of src/tablegen_flags.cpp (GM table), for verification task V5.
// Every comparison that can make a cell pass is decided rigorously:
//  - cell bounds i/N, sigma split points (sigma = m/640, m integer, i.e. 4/5 * m/512), the constants
//    (r = 6/125, 18/5, 12/5, 9/2, 4/3, 18/19, 72/19, 112/19, k/(k+1), 2/(4k+3), 4k/(4k+3), 4-2/jk, gammas,
//    convex weights) and every candidate exponent are outward-rounded intervals enclosing the exact rationals;
//  - maxdiff() returns a rigorous upper bound of the exact maximum, and a test passes only if that bound is <= the
//    program's (negative) tolerance;
//  - the applicability conditions (q in [5/6 tau, tau], q in [3/4 tau, tau], gamma q <= tau, sigma >= 0.7, the
//    w-range) are decided exactly with integers; slack that the double code adds in the loosening direction is removed.
// The LP-feasibility gate before the convex candidates is a filter that only decides whether the convex candidates
// are tried (it never certifies a cell); it is run with the original double code (namespace orig) so that the same
// cells get the second attempt.
#include <cstdlib>
#include <iostream>
#include <fstream>
#include <vector>
#include <array>
#include <cmath>
#include <algorithm>
#include <thread>
#include <atomic>
#include <chrono>
#include <cstdint>
#include "orig_tg.h"
#include "iv.h"

struct TI { I c0; I A[3]; I B[3]; };
struct CI { std::vector<TI> terms; int prop12_mask = 0; };

static int N;            // grid size
static I TAUI, RI;       // 1/2, 6/125
static I SIG[513];       // sigma = m/640
static const double T1TOL = -1e-9, T2TOL = -1e-12, T57TOL = -1e-9;
static int TG_DEPTH = 7, TG_SPLIT58 = 0;
static std::atomic<long> cnt_wmax_diff{0};

static TI mkterm(I c0, I a, I b, const int ws[3]) {
    TI t; t.c0 = c0;
    for (int k = 0; k < 3; ++k) { t.A[k] = a * ival(ws[k]); t.B[k] = -(b * ival(ws[k])); }
    return t;
}
// terms written as {c0, {a*ws}, {-b*ws}}
static TI T(I c0, I a, I b, const int ws[3]) { return mkterm(c0, a, b, ws); }

static void add_gm12_1(std::vector<CI>& out, const int ws[3], int ga, int gb /*gamma = ga/gb, ga=0 => none*/, int k) {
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

// integer numerators of the cell (denominator N)
struct Cell { long long aln[3], aun[3]; I al[3], au[3], am[3]; };

static std::vector<CI> build_cands_base(const Cell& C, int kit) {
    std::vector<CI> cands;
    { CI c; c.terms.push_back(TI{TAUI, {ival(0), ival(0), ival(0)}, {ival(0), ival(0), ival(0)}}); cands.push_back(c); }
    for (int mask = 1; mask < 8; ++mask) {
        long long P = 0, Pm = 0;
        for (int k = 0; k < 3; ++k) if (mask & (1 << k)) { P += C.aln[k]; Pm += C.aun[k]; }
        if (P <= 0) continue;
        long long ce = (N + P - 1) / P;              // exact ceil(1/p)
        double p = 0.0; for (int k = 0; k < 3; ++k) if (mask & (1 << k)) p += (double)C.aln[k] / N;   // (only to count differences)
        if ((long long)std::ceil(1.0 / p) != ce) cnt_wmax_diff++;
        int wmax = (int)std::min<long long>(80, std::max<long long>(12, ce));
        for (int w = 1; w <= wmax; ++w) {
            if ((long long)w * P > 3LL * N) break;   // w p > 3
            int ws[3] = { (mask & 1) ? w : 0, (mask & 2) ? w : 0, (mask & 4) ? w : 0 };
            cands.push_back(cand_mvt(ws));
            if (kit >= 1) cands.push_back(cand_hux(ws));
            if (kit >= 1) cands.push_back(cand_hb(ws));
            if (kit >= 1) { static const int jks[] = {2, 3, 4, 5, 6, 8}; for (int jk : jks) cands.push_back(cand_jut(ws, jk)); }
            if (kit >= 2) cands.push_back(cand_gm11(ws));
            // GM Prop 12.1: w p >= (5/6) tau and w p_max <= tau
            if (kit >= 2 && 12LL * w * P >= 5LL * N && 2LL * w * Pm <= (long long)N) {
                static const int ks[] = {1, 2, 3, 4, 5, 6, 8};
                for (int k : ks) cands.push_back(cand_p121(ws, mask, k));
            }
            // GM (12.1) full: w p >= (3/4) tau and w p_max <= tau
            if (kit >= 2 && 8LL * w * P >= 3LL * N && 2LL * w * Pm <= (long long)N) {
                static const int ks[] = {1, 2, 3, 4, 5, 6, 8};
                for (int k : ks) add_gm12_1(cands, ws, 0, 1, k);
            }
            // Subdivided GM (12.1): w p_max <= tau and gamma w p_max <= tau
            if (kit >= 2 && 2LL * w * Pm <= (long long)N) {
                static const int gg[][2] = {{1, 1}, {27, 25}, {23, 20}, {61, 50}, {32, 25}, {4, 3}};
                static const int ks[] = {1, 2, 3, 4};
                for (auto& g : gg) {
                    if (2LL * g[0] * w * Pm <= (long long)g[1] * N) {
                        for (int k : ks) add_gm12_1(cands, ws, g[0], g[1], k);
                    }
                }
            }
        }
    }
    return cands;
}

static std::vector<CI> build_cands_convex(const Cell& C, int kit) {
    std::vector<CI> cands;
    std::vector<CI> single[4];
    { CI c; c.terms.push_back(TI{TAUI, {ival(0), ival(0), ival(0)}, {ival(0), ival(0), ival(0)}}); single[3].push_back(c); }
    for (int mask = 1; mask < 8; ++mask) {
        long long P = 0, Pm = 0;
        for (int k = 0; k < 3; ++k) if (mask & (1 << k)) { P += C.aln[k]; Pm += C.aun[k]; }
        if (P <= 0) continue;
        if (mask != 1 && mask != 2 && mask != 4) continue;
        long long ce = (N + P - 1) / P;
        int wmax = (int)std::min<long long>(10, std::max<long long>(4, ce));
        int bucket = (mask == 1) ? 0 : (mask == 2) ? 1 : 2;
        for (int w = 1; w <= wmax; ++w) {
            if (2LL * w * P > 5LL * N) break;        // w p > 2.5
            int ws[3] = { (mask & 1) ? w : 0, (mask & 2) ? w : 0, (mask & 4) ? w : 0 };
            single[bucket].push_back(cand_mvt(ws));
            if (kit >= 1) single[bucket].push_back(cand_hux(ws));
            if (kit >= 2) single[bucket].push_back(cand_gm11(ws));
            if (kit >= 2 && 12LL * w * P >= 5LL * N && 2LL * w * Pm <= (long long)N) {
                static const int ks[] = {1, 2, 3, 4};
                for (int k : ks) single[bucket].push_back(cand_p121(ws, mask, k));
            }
        }
    }
    static const int th4[] = {1, 2, 3};   // theta = th/4
    for (int a = 0; a < 4; ++a)
        for (int b = a + 1; b < 4; ++b)
            for (int tq : th4) {
                I th = rat(tq, 4), om = rat(4 - tq, 4);
                for (const auto& ca : single[a])
                    for (const auto& cb : single[b]) {
                        CI comb; comb.prop12_mask = ca.prop12_mask | cb.prop12_mask;
                        for (const auto& ta : ca.terms)
                            for (const auto& tb : cb.terms) {
                                TI t; t.c0 = th * ta.c0 + om * tb.c0;
                                for (int k = 0; k < 3; ++k) { t.A[k] = th * ta.A[k] + om * tb.A[k]; t.B[k] = th * ta.B[k] + om * tb.B[k]; }
                                comb.terms.push_back(t);
                            }
                        cands.push_back(std::move(comb));
                    }
            }
    return cands;
}

// rigorous upper bound of the exact maxdiff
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

// sigma boxes given by integer m-ranges: sl = mlo/640, su = mhi/640
static inline bool p12_ok(const CI& c, const int mlo[3]) {
    if (c.prop12_mask == 0) return true;
    for (int k = 0; k < 3; ++k) if ((c.prop12_mask & (1 << k)) && mlo[k] < 448) return false;   // sigma >= 0.7 exactly
    return true;
}
static bool cand_passes_box(const CI& c, const I al[3], const I au[3], const int mlo[3], const int mhi[3]) {
    if (!p12_ok(c, mlo)) return false;
    I sl[3], su[3]; for (int k = 0; k < 3; ++k) { sl[k] = SIG[mlo[k]]; su[k] = SIG[mhi[k]]; }
    bool ok57 = true;
    for (const auto& f : c.terms) if (maxdiff_ub(f, 0, 0, al, au, sl, su) > T57TOL) { ok57 = false; break; }
    if (ok57) return true;
    for (int X = 0; X < 3; ++X) {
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
    double tol = (tt == 0) ? T57TOL : (tt == 1 ? T1TOL : T2TOL);
    for (const auto& f : c.terms) if (maxdiff_ub(f, tt, X, al, au, sl, su) > tol) return false;
    return true;
}
static bool leaf_split_ok(const std::vector<CI>& cands, const I al[3], const I au[3], const int mlo[3], const int mhi[3]) {
    for (int X = 0; X < 3; ++X) {
        bool m1 = false, m2 = false;
        for (const auto& c : cands) {
            if (!m1 && cand_meets(c, 1, X, al, au, mlo, mhi)) m1 = true;
            if (!m2 && cand_meets(c, 2, X, al, au, mlo, mhi)) m2 = true;
            if (m1 && m2) return true;
        }
    }
    return false;
}
static bool rec(const std::vector<CI>& cands, const I al[3], const I au[3], const int mlo[3], const int mhi[3], int depth) {
    for (const auto& c : cands) if (cand_passes_box(c, al, au, mlo, mhi)) return true;
    if (TG_SPLIT58 && leaf_split_ok(cands, al, au, mlo, mhi)) return true;
    if (depth >= TG_DEPTH) return false;
    int mm[3];
    for (int k = 0; k < 3; ++k) { if ((mhi[k] - mlo[k]) % 2) { std::fprintf(stderr, "odd split\n"); std::abort(); } mm[k] = (mlo[k] + mhi[k]) / 2; }
    for (int oct = 0; oct < 8; ++oct) {
        int nl[3], nh[3];
        for (int k = 0; k < 3; ++k) { if (oct & (1 << k)) { nl[k] = mm[k]; nh[k] = mhi[k]; } else { nl[k] = mlo[k]; nh[k] = mm[k]; } }
        if (!rec(cands, al, au, nl, nh, depth + 1)) return false;
    }
    return true;
}
static bool check_with_cands(const std::vector<CI>& cands, const Cell& C) {
    // fast reject on the 9x9x9 grid sigma = i/10 (= 64 i / 640) at the cell midpoint (interval)
    for (int i0 = 0; i0 <= 8; ++i0)
        for (int i1 = 0; i1 <= 8; ++i1)
            for (int i2 = 0; i2 <= 8; ++i2) {
                int pm[3] = {64 * i0, 64 * i1, 64 * i2};
                bool ok = false;
                for (const auto& c : cands) if (cand_passes_box(c, C.am, C.am, pm, pm)) { ok = true; break; }
                if (!ok && TG_SPLIT58 && leaf_split_ok(cands, C.am, C.am, pm, pm)) ok = true;
                if (!ok) return false;
            }
    int mlo[3] = {0, 0, 0}, mhi[3] = {512, 512, 512};
    return rec(cands, C.al, C.au, mlo, mhi, 0);
}

int main(int argc, char** argv) {
    if (argc < 6) { std::cerr << "Usage: ivtg kit N nthreads outpath (r fixed to 6/125)  [args: 0.048 kit N nthreads out]\n"; return 1; }
    // same argument order as the original: r kit N nthreads outpath; r must be 0.048 and is used as 6/125
    if (std::string(argv[1]) != "0.048") { std::cerr << "r must be 0.048\n"; return 1; }
    int kit = std::atoi(argv[2]);
    if (const char* e = std::getenv("TG_DEPTH")) TG_DEPTH = std::atoi(e);
    if (const char* e = std::getenv("TG_SPLIT58")) TG_SPLIT58 = std::atoi(e);
    if (TG_DEPTH > 9) { std::cerr << "depth > 9 not supported\n"; return 1; }
    N = std::atoi(argv[3]);
    int nthreads = std::atoi(argv[4]);
    const char* outpath = argv[5];
    const char* difflog = std::getenv("IV_DIFFLOG");
    iv_init();
    TAUI = rat(1, 2); RI = rat(6, 125);
    for (int m = 0; m <= 512; ++m) SIG[m] = rat(m, 640);
    // the double header value for r, written into the file exactly like the original
    double r_hdr = std::atof(argv[1]);

    auto t0 = std::chrono::steady_clock::now();
    std::vector<uint8_t> Tab((size_t)(N + 1) * (N + 1), 0);
    std::atomic<int> next_i{0};
    std::atomic<int> total_cert{0}, extra_cert{0}, lp_pass_cnt{0};

    auto worker = [&]() {
        iv_init();
        int local_cnt = 0, local_ext = 0, local_lp = 0;
        while (true) {
            int i = next_i.fetch_add(1);
            if (i > N) break;
            for (int j = 0; j <= N; ++j) {
                if (i < j) continue;
                if (N - i - j <= 0) continue;                       // au[2] <= 0
                Cell C;
                C.aln[0] = i; C.aln[1] = j; C.aln[2] = std::max<long long>(0, N - i - j - 2);
                C.aun[0] = i + 1; C.aun[1] = j + 1; C.aun[2] = N - i - j;
                for (int k = 0; k < 3; ++k) { C.al[k] = rat(C.aln[k], N); C.au[k] = rat(C.aun[k], N); C.am[k] = rat(C.aln[k] + C.aun[k], 2LL * N); }
                auto cb = build_cands_base(C, kit);
                bool ok = check_with_cands(cb, C);
                bool ext = false;
                if (!ok) {
                    // LP gate: original double code, round-to-nearest (non-decisive filter)
                    std::fesetround(FE_TONEAREST);
                    double al[3] = {(double)i / N, (double)j / N, 1.0 - (double)(i + j + 2) / N};
                    double au[3] = {(double)(i + 1) / N, (double)(j + 1) / N, 1.0 - (double)(i + j) / N};
                    if (al[2] < 0.0) al[2] = 0.0;
                    auto cbd = orig::build_cands_base(al, au, kit);
                    double am[3]; for (int k = 0; k < 3; ++k) am[k] = 0.5 * (al[k] + au[k]);
                    bool lp_ok = true;
                    for (int i0 = 0; i0 <= 8 && lp_ok; ++i0)
                        for (int i1 = 0; i1 <= 8 && lp_ok; ++i1)
                            for (int i2 = 0; i2 <= 8 && lp_ok; ++i2) {
                                double pt[3] = {0.1 * i0, 0.1 * i1, 0.1 * i2};
                                if (!orig::lp_feasible_point(cbd, r_hdr, am, pt)) lp_ok = false;
                            }
                    bool gate = lp_ok && al[0] >= 0.35 && al[0] <= 0.65 && al[1] >= 0.03 && al[2] >= 0.03;
                    iv_init();
                    if (gate) {
                        local_lp++;
                        auto cc = build_cands_convex(C, kit);
                        if (check_with_cands(cc, C)) { ok = true; ext = true; }
                    }
                }
                iv_check();
                if (ok) {
                    Tab[(size_t)i * (N + 1) + j] = 1; Tab[(size_t)j * (N + 1) + i] = 1;
                    local_cnt += (i == j) ? 1 : 2;
                    if (ext) local_ext += (i == j) ? 1 : 2;
                }
            }
        }
        total_cert.fetch_add(local_cnt); extra_cert.fetch_add(local_ext); lp_pass_cnt.fetch_add(local_lp);
    };
    std::vector<std::thread> threads;
    for (int t = 0; t < nthreads; ++t) threads.emplace_back(worker);
    for (auto& th : threads) th.join();

    std::ofstream out(outpath, std::ios::binary);
    out.write((char*)&N, sizeof(int));
    out.write((char*)&r_hdr, sizeof(double));
    out.write((char*)&kit, sizeof(int));
    out.write((char*)Tab.data(), Tab.size());
    out.close();
    double secs = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();
    std::cout << "IV Generated " << outpath << " N=" << N << " r=6/125 kit=" << kit << " depth=" << TG_DEPTH << " split58=" << TG_SPLIT58
              << " certified=" << total_cert.load() << " extra=" << extra_cert.load() << " lp_pass=" << lp_pass_cnt.load()
              << " wmax_ceil_diffs=" << cnt_wmax_diff.load() << " (" << secs << "s)" << std::endl;
    (void)difflog;
    return 0;
}
