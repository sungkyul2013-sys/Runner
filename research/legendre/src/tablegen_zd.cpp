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

struct Term { double c0; double A[3]; double B[3]; };
struct Cand {
    std::vector<Term> terms;
    int prop12_mask = 0;
    int zd_k = -1;   // >= 0: zero-density bound on factor zd_k (see zd_maxdiff); terms unused
};

static const double TAU = 0.5;
static const double T1TOL = -1e-9;
static const double T2TOL = -1e-12;
static const double T57TOL = -1e-9;

// ---------------------------------------------------------------------------------------------
// Zero-density bound for prime-structured factors (env ZD_MASK, default 0 = off).
// If factor k is a product of prime-supported polynomials (no smooth / zeta factor, no HB pieces),
// then |F_k(it)| >= F_k^{sigma_k} forces a zero rho of zeta with Re(rho) >= sigma_k - o(1) within
// x^{o(1)} of t, so |T_sigma| <= T^{Z(sigma_k) + o(1)} with Z(s) = A(s)(1 - s) the zero-density exponent.
// We use Z(s) = min(1, Ingham 3(1-s)/(2-s), Guth-Maynard 15(1-s)/(3+5s)) (Ingham 1940; GM Thm 1.2).
// In x-exponents (T = x^{1/2+o(1)}): candidate value TAU * Z(sigma_k).  Z is concave on [0, 0.7]
// (min of 1 and Ingham) and convex on [0.7, 1] (GM), which zd_maxdiff uses to maximise exactly.
int ZD_MASK = 0;            // bit k set: factor k may use the zero-density bound
double ZD_MINLEN = 0.005;   // only for factors of length >= this (so that the o(1) losses are harmless)
double ZD_SCALE = 1.0;      // test knob only (env ZD_SCALE): multiplies Z; must be 1 for valid tables
inline double Zexp0(double s);
int ZD_TTY = 0;             // env ZD_TTY=1: also Tao-Trudgian-Yang Thm 51 on [17/22, 4/5] (arXiv:2501.16779)
static const double S_TTY = 17.0 / 22.0;
inline double Zgm(double s) { return 15.0 * (1.0 - s) / (3.0 + 5.0 * s); }
inline double Ztty(double s) { return (1.0 - s) * std::max(2.0 / (9.0 * s - 6.0), 9.0 / (8.0 * (2.0 * s - 1.0))); }
inline double Zexp(double s) {
    double z = Zexp0(s);
    if (ZD_TTY && s >= S_TTY && s <= 0.8) z = std::min(z, Ztty(s));
    return ZD_SCALE * z;
}
double ZD_SING = 1.0, ZD_SGM = 1.0;   // test knobs only (env ZD_SING, ZD_SGM): scale the Ingham / GM pieces
inline double Zexp0(double s) {
    if (s <= 0.5) return 1.0;
    double ing = 3.0 * (1.0 - s) / (2.0 - s);
    double gm = 15.0 * (1.0 - s) / (3.0 + 5.0 * s);
    if (ZD_SING != 1.0 || ZD_SGM != 1.0) return (s <= 0.7) ? std::min(1.0, ZD_SING * ing) : ZD_SGM * gm;
    return std::min(1.0, std::min(ing, gm));
}
// max over the box of  TAU*Z(sigma_k) - target_tt,X(a, sigma)
double zd_maxdiff(int k, int tt, int X, double r, const double al[3], const double au[3],
                  const double sl[3], const double su[3]) {
    double total = (tt == 2) ? -(TAU + r) : 0.0;
    for (int j = 0; j < 3; ++j) {
        double TA = 0.0, TB = 0.0;           // target term TA*a_j + TB*a_j*sigma_j
        if (tt == 0) { TA = 1.0; TB = -1.0; }
        else if (j != X) { if (tt == 1) { TA = 2.0; TB = -2.0; } else { TA = 1.0; TB = -2.0; } }
        const double as[2] = {al[j], au[j]};
        double best = -1e300;
        if (j != k) {
            for (double a : as) for (double sg : {sl[j], su[j]}) best = std::max(best, -(TA * a + TB * a * sg));
        } else {
            for (double a : as) {
                double c = TB * a;                // h(s) = TAU*Z(s) - TA*a - c*s
                double pts[6]; int np = 0;
                pts[np++] = sl[j]; pts[np++] = su[j];
                if (sl[j] < 0.5 && 0.5 < su[j]) pts[np++] = 0.5;
                if (sl[j] < 0.7 && 0.7 < su[j]) pts[np++] = 0.7;
                if (ZD_TTY && sl[j] < S_TTY && S_TTY <= su[j]) {   // sup of the GM piece just left of 17/22
                    best = std::max(best, TAU * ZD_SCALE * std::min(Zexp0(S_TTY), Zgm(S_TTY)) - TA * a - c * S_TTY);
                    pts[np++] = S_TTY;                             // TTY value at 17/22 (right piece)
                }
                if (c < 0.0) {                    // stationary point of the concave Ingham part
                    double ss = 2.0 - std::sqrt(-3.0 * TAU / c);
                    if (ss > std::max(sl[j], 0.5) && ss < std::min(su[j], 0.7)) pts[np++] = ss;
                }
                for (int q = 0; q < np; ++q) best = std::max(best, TAU * Zexp(pts[q]) - TA * a - c * pts[q]);
            }
        }
        total += best;
    }
    return total;
}
void add_zd_cands(std::vector<Cand>& cands, const double al[3]) {
    for (int k = 0; k < 3; ++k)
        if ((ZD_MASK >> k) & 1) if (al[k] >= ZD_MINLEN) { Cand c; c.zd_k = k; cands.push_back(c); }
}

void add_gm12_1(std::vector<Cand>& out, const double ws[3], double gamma_sub, int k_gm) {
    auto make_term = [&](double c_T, double a_N, double b_N) -> Term {
        double c0, a, b = b_N;
        if (gamma_sub <= 0.0) { c0 = c_T * TAU; a = a_N; }
        else { c0 = TAU; a = a_N + (c_T - 1.0) * gamma_sub; }
        return Term{c0, {a * ws[0], a * ws[1], a * ws[2]}, {-b * ws[0], -b * ws[1], -b * ws[2]}};
    };
    double c1 = (double)k_gm / (k_gm + 1.0);
    double c2 = 2.0 / (4.0 * k_gm + 3.0);
    double d2 = (4.0 * k_gm) / (4.0 * k_gm + 3.0);
    Cand c;
    c.terms.push_back(make_term(0.0, 2.0, 2.0));
    c.terms.push_back(make_term(0.0, 5.0, 6.0));
    c.terms.push_back(make_term(c1, 4.0 * c1, 6.0 * c1));
    c.terms.push_back(make_term(c2, 5.0 * d2, 6.0 * d2));
    c.terms.push_back(make_term(4.0 / 3.0, 2.0, 4.0));
    c.terms.push_back(make_term(0.5, 3.0, 4.0));
    c.terms.push_back(make_term(1.0, 4.5, 7.0));
    c.terms.push_back(make_term(18.0 / 19.0, 72.0 / 19.0, 112.0 / 19.0));
    out.push_back(std::move(c));
}

// Mixed powers (env TG_MIX=W, default 0 = off): P = F_0^{w0} F_1^{w1} F_2^{w2} with 0 <= w_k <= W not all equal on
// their support (equal powers are already in the main loop) and length sum w_k a_k <= 3.  Every bound used here
// (MVT, Huxley, Heath-Brown 1979, Jutila, Guth-Maynard Thm 1.1) holds for any Dirichlet polynomial with
// coefficients x^{o(1)} and any length, and |P(it)| = prod |F_k(it)|^{w_k}, so these are valid candidates.
int TG_MIX = 0;
void add_mixed_cands(std::vector<Cand>& cands, const double al[3], const double au[3], int kit) {
    for (int w0 = 0; w0 <= TG_MIX; ++w0) for (int w1 = 0; w1 <= TG_MIX; ++w1) for (int w2 = 0; w2 <= TG_MIX; ++w2) {
        int wv[3] = {w0, w1, w2};
        int nz = 0, wmin = 1 << 30, wmx = 0;
        for (int k = 0; k < 3; ++k) if (wv[k] > 0) { nz++; wmin = std::min(wmin, wv[k]); wmx = std::max(wmx, wv[k]); }
        if (nz < 2 || wmin == wmx) continue;
        double q = 0.0, qmax = 0.0;
        for (int k = 0; k < 3; ++k) { q += wv[k] * al[k]; qmax += wv[k] * au[k]; }
        if (q <= 0.0 || q > 3.0 + 1e-12) continue;
        double ws[3] = {(double)w0, (double)w1, (double)w2};
        { Cand c; c.terms.push_back({0.0, {2*ws[0], 2*ws[1], 2*ws[2]}, {-2*ws[0], -2*ws[1], -2*ws[2]}});
          c.terms.push_back({TAU, {1*ws[0], 1*ws[1], 1*ws[2]}, {-2*ws[0], -2*ws[1], -2*ws[2]}}); cands.push_back(c); }
        if (kit >= 1) {
          Cand c; c.terms.push_back({0.0, {2*ws[0], 2*ws[1], 2*ws[2]}, {-2*ws[0], -2*ws[1], -2*ws[2]}});
          c.terms.push_back({TAU, {4*ws[0], 4*ws[1], 4*ws[2]}, {-6*ws[0], -6*ws[1], -6*ws[2]}}); cands.push_back(c); }
        if (kit >= 1) {
          Cand c; c.terms.push_back({0.0, {2*ws[0], 2*ws[1], 2*ws[2]}, {-2*ws[0], -2*ws[1], -2*ws[2]}});
          c.terms.push_back({TAU, {10*ws[0], 10*ws[1], 10*ws[2]}, {-13*ws[0], -13*ws[1], -13*ws[2]}}); cands.push_back(c); }
        if (kit >= 1) {
          static const int jks[] = {2, 3, 4, 5, 6, 8};
          for (int jk : jks) {
            double a1 = 4.0 - 2.0 / jk, b1 = 6.0 - 2.0 / jk, a2 = 6.0 * jk, b2 = 8.0 * jk;
            Cand c;
            c.terms.push_back({0.0, {2*ws[0], 2*ws[1], 2*ws[2]}, {-2*ws[0], -2*ws[1], -2*ws[2]}});
            c.terms.push_back({TAU, {a1*ws[0], a1*ws[1], a1*ws[2]}, {-b1*ws[0], -b1*ws[1], -b1*ws[2]}});
            c.terms.push_back({TAU, {a2*ws[0], a2*ws[1], a2*ws[2]}, {-b2*ws[0], -b2*ws[1], -b2*ws[2]}});
            cands.push_back(c);
          }
        }
        if (kit >= 2) {
          Cand c; c.terms.push_back({0.0, {2*ws[0], 2*ws[1], 2*ws[2]}, {-2*ws[0], -2*ws[1], -2*ws[2]}});
          c.terms.push_back({0.0, {3.6*ws[0], 3.6*ws[1], 3.6*ws[2]}, {-4*ws[0], -4*ws[1], -4*ws[2]}});
          c.terms.push_back({TAU, {2.4*ws[0], 2.4*ws[1], 2.4*ws[2]}, {-4*ws[0], -4*ws[1], -4*ws[2]}}); cands.push_back(c); }
        (void)qmax;
    }
}

std::vector<Cand> build_cands_base(const double al[3], const double au[3], int kit) {
    std::vector<Cand> cands;
    { Cand c; c.terms.push_back({TAU, {0,0,0}, {0,0,0}}); cands.push_back(c); }
    add_zd_cands(cands, al);
    if (TG_MIX > 0) add_mixed_cands(cands, al, au, kit);
    for (int mask = 1; mask < 8; ++mask) {
        double p = 0.0, p_max = 0.0;
        for (int k = 0; k < 3; ++k) {
            if (mask & (1 << k)) { p += al[k]; p_max += au[k]; }
        }
        if (p <= 0.0) continue;
        int wmax = std::min(80, std::max(12, (int)std::ceil(1.0 / p)));
        for (int w = 1; w <= wmax; ++w) {
            if (w * p > 3.0 + 1e-12) break;
            double ws[3] = { (mask & 1) ? (double)w : 0.0,
                             (mask & 2) ? (double)w : 0.0,
                             (mask & 4) ? (double)w : 0.0 };
            // MVT
            { Cand c; c.terms.push_back({0.0, {2*ws[0], 2*ws[1], 2*ws[2]}, {-2*ws[0], -2*ws[1], -2*ws[2]}});
              c.terms.push_back({TAU, {1*ws[0], 1*ws[1], 1*ws[2]}, {-2*ws[0], -2*ws[1], -2*ws[2]}}); cands.push_back(c); }
            // Huxley
            if (kit >= 1) {
              Cand c; c.terms.push_back({0.0, {2*ws[0], 2*ws[1], 2*ws[2]}, {-2*ws[0], -2*ws[1], -2*ws[2]}});
              c.terms.push_back({TAU, {4*ws[0], 4*ws[1], 4*ws[2]}, {-6*ws[0], -6*ws[1], -6*ws[2]}}); cands.push_back(c); }
            // Heath-Brown (1979)
            if (kit >= 1) {
              Cand c; c.terms.push_back({0.0, {2*ws[0], 2*ws[1], 2*ws[2]}, {-2*ws[0], -2*ws[1], -2*ws[2]}});
              c.terms.push_back({TAU, {10*ws[0], 10*ws[1], 10*ws[2]}, {-13*ws[0], -13*ws[1], -13*ws[2]}}); cands.push_back(c); }
            // Jutila (1977)
            if (kit >= 1) {
              static const int jks[] = {2, 3, 4, 5, 6, 8};
              for (int jk : jks) {
                double a1 = 4.0 - 2.0 / jk, b1 = 6.0 - 2.0 / jk;
                double a2 = 6.0 * jk, b2 = 8.0 * jk;
                Cand c;
                c.terms.push_back({0.0, {2*ws[0], 2*ws[1], 2*ws[2]}, {-2*ws[0], -2*ws[1], -2*ws[2]}});
                c.terms.push_back({TAU, {a1*ws[0], a1*ws[1], a1*ws[2]}, {-b1*ws[0], -b1*ws[1], -b1*ws[2]}});
                c.terms.push_back({TAU, {a2*ws[0], a2*ws[1], a2*ws[2]}, {-b2*ws[0], -b2*ws[1], -b2*ws[2]}});
                cands.push_back(c);
              }
            }
            // GM Thm 1.1
            if (kit >= 2) {
              Cand c; c.terms.push_back({0.0, {2*ws[0], 2*ws[1], 2*ws[2]}, {-2*ws[0], -2*ws[1], -2*ws[2]}});
              c.terms.push_back({0.0, {3.6*ws[0], 3.6*ws[1], 3.6*ws[2]}, {-4*ws[0], -4*ws[1], -4*ws[2]}});
              c.terms.push_back({TAU, {2.4*ws[0], 2.4*ws[1], 2.4*ws[2]}, {-4*ws[0], -4*ws[1], -4*ws[2]}}); cands.push_back(c); }
            // GM Prop 12.1
            if (kit >= 2 && w * p >= (5.0 / 6.0) * TAU && w * p_max <= TAU) {
                static const int ks[] = {1, 2, 3, 4, 5, 6, 8};
                for (int k_gm : ks) {
                    double c1 = (double)k_gm / (k_gm + 1.0);
                    double c2 = 2.0 / (4.0 * k_gm + 3.0);
                    double d2 = (4.0 * k_gm) / (4.0 * k_gm + 3.0);
                    Cand c;
                    c.prop12_mask = mask;
                    c.terms.push_back({0.0, {2*ws[0], 2*ws[1], 2*ws[2]}, {-2*ws[0], -2*ws[1], -2*ws[2]}});
                    c.terms.push_back({0.5 * TAU, {3*ws[0], 3*ws[1], 3*ws[2]}, {-4*ws[0], -4*ws[1], -4*ws[2]}});
                    c.terms.push_back({c1 * TAU, {4*c1*ws[0], 4*c1*ws[1], 4*c1*ws[2]}, {-6*c1*ws[0], -6*c1*ws[1], -6*c1*ws[2]}});
                    c.terms.push_back({c2 * TAU, {5*d2*ws[0], 5*d2*ws[1], 5*d2*ws[2]}, {-6*d2*ws[0], -6*d2*ws[1], -6*d2*ws[2]}});
                    cands.push_back(c);
                }
            }
            // GM (12.1) full
            if (kit >= 2 && w * p >= 0.75 * TAU && w * p_max <= TAU) {
                static const int ks[] = {1, 2, 3, 4, 5, 6, 8};
                for (int k_gm : ks) add_gm12_1(cands, ws, 0.0, k_gm);
            }
            // Subdivided GM (12.1)
            if (kit >= 2 && w * p_max <= TAU) {
                static const double gammas[] = {1.0, 1.08, 1.15, 1.22, 1.28, 4.0 / 3.0};
                static const int ks[] = {1, 2, 3, 4};
                for (double gam : gammas) {
                    if (gam * w * p_max <= TAU) {
                        for (int k_gm : ks) add_gm12_1(cands, ws, gam, k_gm);
                    }
                }
            }
        }
    }
    return cands;
}

std::vector<Cand> build_cands_convex(const double al[3], const double au[3], int kit) {
    std::vector<Cand> cands;
    std::vector<Cand> single[4];
    { Cand c; c.terms.push_back({TAU, {0,0,0}, {0,0,0}}); single[3].push_back(c); }
    for (int mask = 1; mask < 8; ++mask) {
        double p = 0.0, p_max = 0.0;
        for (int k = 0; k < 3; ++k) {
            if (mask & (1 << k)) { p += al[k]; p_max += au[k]; }
        }
        if (p <= 0.0) continue;
        if (mask != 1 && mask != 2 && mask != 4) continue;
        int wmax = std::min(10, std::max(4, (int)std::ceil(1.0 / p)));
        int bucket = (mask == 1) ? 0 : (mask == 2) ? 1 : 2;
        for (int w = 1; w <= wmax; ++w) {
            if (w * p > 2.5 + 1e-12) break;
            double ws[3] = { (mask & 1) ? (double)w : 0.0,
                             (mask & 2) ? (double)w : 0.0,
                             (mask & 4) ? (double)w : 0.0 };
            { Cand c; c.terms.push_back({0.0, {2*ws[0], 2*ws[1], 2*ws[2]}, {-2*ws[0], -2*ws[1], -2*ws[2]}});
              c.terms.push_back({TAU, {1*ws[0], 1*ws[1], 1*ws[2]}, {-2*ws[0], -2*ws[1], -2*ws[2]}}); single[bucket].push_back(c); }
            if (kit >= 1) {
              Cand c; c.terms.push_back({0.0, {2*ws[0], 2*ws[1], 2*ws[2]}, {-2*ws[0], -2*ws[1], -2*ws[2]}});
              c.terms.push_back({TAU, {4*ws[0], 4*ws[1], 4*ws[2]}, {-6*ws[0], -6*ws[1], -6*ws[2]}}); single[bucket].push_back(c); }
            if (kit >= 1) {
              static const int jks[] = {};
              for (int jk : jks) {
                double a1 = 4.0 - 2.0 / jk, b1 = 6.0 - 2.0 / jk;
                double a2 = 6.0 * jk, b2 = 8.0 * jk;
                Cand c;
                c.terms.push_back({0.0, {2*ws[0], 2*ws[1], 2*ws[2]}, {-2*ws[0], -2*ws[1], -2*ws[2]}});
                c.terms.push_back({TAU, {a1*ws[0], a1*ws[1], a1*ws[2]}, {-b1*ws[0], -b1*ws[1], -b1*ws[2]}});
                c.terms.push_back({TAU, {a2*ws[0], a2*ws[1], a2*ws[2]}, {-b2*ws[0], -b2*ws[1], -b2*ws[2]}});
                single[bucket].push_back(c);
              }
            }
            if (kit >= 2) {
              Cand c; c.terms.push_back({0.0, {2*ws[0], 2*ws[1], 2*ws[2]}, {-2*ws[0], -2*ws[1], -2*ws[2]}});
              c.terms.push_back({0.0, {3.6*ws[0], 3.6*ws[1], 3.6*ws[2]}, {-4*ws[0], -4*ws[1], -4*ws[2]}});
              c.terms.push_back({TAU, {2.4*ws[0], 2.4*ws[1], 2.4*ws[2]}, {-4*ws[0], -4*ws[1], -4*ws[2]}}); single[bucket].push_back(c); }
            if (kit >= 2 && w * p >= (5.0 / 6.0) * TAU && w * p_max <= TAU) {
                static const int ks[] = {1, 2, 3, 4};
                for (int k_gm : ks) {
                    double c1 = (double)k_gm / (k_gm + 1.0);
                    double c2 = 2.0 / (4.0 * k_gm + 3.0);
                    double d2 = (4.0 * k_gm) / (4.0 * k_gm + 3.0);
                    Cand c;
                    c.prop12_mask = mask;
                    c.terms.push_back({0.0, {2*ws[0], 2*ws[1], 2*ws[2]}, {-2*ws[0], -2*ws[1], -2*ws[2]}});
                    c.terms.push_back({0.5 * TAU, {3*ws[0], 3*ws[1], 3*ws[2]}, {-4*ws[0], -4*ws[1], -4*ws[2]}});
                    c.terms.push_back({c1 * TAU, {4*c1*ws[0], 4*c1*ws[1], 4*c1*ws[2]}, {-6*c1*ws[0], -6*c1*ws[1], -6*c1*ws[2]}});
                    c.terms.push_back({c2 * TAU, {5*d2*ws[0], 5*d2*ws[1], 5*d2*ws[2]}, {-6*d2*ws[0], -6*d2*ws[1], -6*d2*ws[2]}});
                    single[bucket].push_back(c);
                }
            }
        }
    }
    static const double thetas[] = {0.25, 0.5, 0.75};
    for (int a = 0; a < 4; ++a) {
        for (int b = a + 1; b < 4; ++b) {
            for (double th : thetas) {
                for (const auto& ca : single[a]) {
                    for (const auto& cb : single[b]) {
                        Cand comb;
                        comb.prop12_mask = ca.prop12_mask | cb.prop12_mask;
                        for (const auto& ta : ca.terms) {
                            for (const auto& tb : cb.terms) {
                                Term t;
                                t.c0 = th * ta.c0 + (1.0 - th) * tb.c0;
                                for (int k = 0; k < 3; ++k) {
                                    t.A[k] = th * ta.A[k] + (1.0 - th) * tb.A[k];
                                    t.B[k] = th * ta.B[k] + (1.0 - th) * tb.B[k];
                                }
                                comb.terms.push_back(t);
                            }
                        }
                        cands.push_back(std::move(comb));
                    }
                }
            }
        }
    }
    return cands;
}

inline double maxdiff(const Term& f, int target_type, int X, double r,
                      const double al[3], const double au[3],
                      const double sl[3], const double su[3]) {
    double c0 = f.c0;
    if (target_type == 2) c0 -= (TAU + r);
    double total = c0;
    for (int k = 0; k < 3; ++k) {
        double Ak = f.A[k], Bk = f.B[k];
        if (target_type == 0) { Ak -= 1.0; Bk += 1.0; }
        else if (k != X) {
            if (target_type == 1) { Ak -= 2.0; Bk += 2.0; }
            else { Ak -= 1.0; Bk += 2.0; }
        }
        double v1 = al[k] * (Ak + Bk * sl[k]);
        double v2 = al[k] * (Ak + Bk * su[k]);
        double v3 = au[k] * (Ak + Bk * sl[k]);
        double v4 = au[k] * (Ak + Bk * su[k]);
        total += std::max({v1, v2, v3, v4});
    }
    return total;
}

bool cand_passes_box(const Cand& c, double r,
                     const double al[3], const double au[3],
                     const double sl[3], const double su[3]) {
    if (c.zd_k >= 0) {
        if (zd_maxdiff(c.zd_k, 0, 0, r, al, au, sl, su) <= T57TOL) return true;
        for (int X = 0; X < 3; ++X)
            if (zd_maxdiff(c.zd_k, 1, X, r, al, au, sl, su) <= T1TOL &&
                zd_maxdiff(c.zd_k, 2, X, r, al, au, sl, su) <= T2TOL) return true;
        return false;
    }
    if (c.prop12_mask != 0) {
        for (int k = 0; k < 3; ++k) {
            if ((c.prop12_mask & (1 << k)) && sl[k] < 0.7 - 1e-15) return false;
        }
    }
    bool ok57 = true;
    for (const auto& f : c.terms) if (maxdiff(f, 0, 0, r, al, au, sl, su) > T57TOL) { ok57 = false; break; }
    if (ok57) return true;
    for (int X = 0; X < 3; ++X) {
        bool ok58 = true;
        for (const auto& f : c.terms) {
            if (maxdiff(f, 1, X, r, al, au, sl, su) > T1TOL ||
                maxdiff(f, 2, X, r, al, au, sl, su) > T2TOL) { ok58 = false; break; }
        }
        if (ok58) return true;
    }
    return false;
}

bool lp_feasible_point(const std::vector<Cand>& cands, double r, const double am[3], const double pt[3]) {
    for (const auto& c : cands) if (cand_passes_box(c, r, am, am, pt, pt)) return true;
    int M = (int)cands.size();
    for (int X = 0; X < 3; ++X) {
        bool has_v1_neg = false, has_v2_neg = false;
        double best_A = 0.0, best_B = 0.0;
        for (int m = 0; m < M; ++m) {
            if (cands[m].prop12_mask != 0) {
                bool okp = true;
                for (int k = 0; k < 3; ++k) if ((cands[m].prop12_mask & (1 << k)) && pt[k] < 0.7 - 1e-15) { okp = false; break; }
                if (!okp) continue;
            }
            double v1 = -1e9, v2 = -1e9;
            if (cands[m].zd_k >= 0) {
                v1 = zd_maxdiff(cands[m].zd_k, 1, X, r, am, am, pt, pt) - T1TOL;
                v2 = zd_maxdiff(cands[m].zd_k, 2, X, r, am, am, pt, pt) - T2TOL;
            }
            for (const auto& f : cands[m].terms) {
                v1 = std::max(v1, maxdiff(f, 1, X, r, am, am, pt, pt) - T1TOL);
                v2 = std::max(v2, maxdiff(f, 2, X, r, am, am, pt, pt) - T2TOL);
            }
            if (v1 <= 0.0) has_v1_neg = true;
            if (v2 <= 0.0) has_v2_neg = true;
            if (v1 <= 0.0 && v2 > 0.0) best_A = std::max(best_A, -v1 / v2);
            if (v2 <= 0.0 && v1 > 0.0) best_B = std::max(best_B, -v2 / v1);
        }
        if (has_v1_neg && has_v2_neg && best_A * best_B >= 1.0 - 1e-12) return true;
    }
    return false;
}

int TG_DEPTH = 7; int TG_SPLIT58 = 0;
// (5.8) is a bound on the single number |T_sigma| <= min(U1, U2): any valid bound meeting t1 together
// with any valid bound meeting t2 suffices ([J] (5.8)); prop12 candidates keep their sigma>=0.7 guard.
bool cand_meets(const Cand& c, int tt, int X, double r, const double al[3], const double au[3],
                const double sl[3], const double su[3]) {
    if (c.prop12_mask != 0) {
        for (int k = 0; k < 3; ++k) if ((c.prop12_mask & (1 << k)) && sl[k] < 0.7 - 1e-15) return false;
    }
    double tol = (tt == 0) ? T57TOL : (tt == 1 ? T1TOL : T2TOL);
    if (c.zd_k >= 0) return zd_maxdiff(c.zd_k, tt, X, r, al, au, sl, su) <= tol;
    for (const auto& f : c.terms) if (maxdiff(f, tt, X, r, al, au, sl, su) > tol) return false;
    return true;
}
bool leaf_split_ok(const std::vector<Cand>& cands, double r, const double al[3], const double au[3],
                   const double sl[3], const double su[3]) {
    for (int X = 0; X < 3; ++X) {
        bool m1 = false, m2 = false;
        for (const auto& c : cands) {
            if (!m1 && cand_meets(c, 1, X, r, al, au, sl, su)) m1 = true;
            if (!m2 && cand_meets(c, 2, X, r, al, au, sl, su)) m2 = true;
            if (m1 && m2) return true;
        }
    }
    return false;
}
bool rec(const std::vector<Cand>& cands, double r,
         const double al[3], const double au[3],
         const double sl[3], const double su[3], int depth) {
    for (const auto& c : cands) if (cand_passes_box(c, r, al, au, sl, su)) return true;
    if (TG_SPLIT58 && leaf_split_ok(cands, r, al, au, sl, su)) return true;
    if (depth >= TG_DEPTH) return false;
    double sm[3];
    for (int k = 0; k < 3; ++k) sm[k] = 0.5 * (sl[k] + su[k]);
    for (int oct = 0; oct < 8; ++oct) {
        double nsl[3], nsu[3];
        for (int k = 0; k < 3; ++k) {
            if (oct & (1 << k)) { nsl[k] = sm[k]; nsu[k] = su[k]; }
            else { nsl[k] = sl[k]; nsu[k] = sm[k]; }
        }
        if (!rec(cands, r, al, au, nsl, nsu, depth + 1)) return false;
    }
    return true;
}

bool check_with_cands(const std::vector<Cand>& cands, double r, const double al[3], const double au[3]) {
    double am[3];
    for (int k = 0; k < 3; ++k) am[k] = 0.5 * (al[k] + au[k]);
    for (int i0 = 0; i0 <= 8; ++i0)
      for (int i1 = 0; i1 <= 8; ++i1)
        for (int i2 = 0; i2 <= 8; ++i2) {
            double pt[3] = {0.1 * i0, 0.1 * i1, 0.1 * i2};
            bool ok = false;
            for (const auto& c : cands) if (cand_passes_box(c, r, am, am, pt, pt)) { ok = true; break; }
            if (!ok && TG_SPLIT58 && leaf_split_ok(cands, r, am, am, pt, pt)) ok = true;
            if (!ok) return false;
        }
    double sl[3] = {0.0, 0.0, 0.0}, su[3] = {0.8, 0.8, 0.8};
    return rec(cands, r, al, au, sl, su, 0);
}

int main(int argc, char** argv) {
    if (argc < 6) {
        std::cerr << "Usage: tablegen_v3 r kit N nthreads outpath\n";
        return 1;
    }
    double r = std::atof(argv[1]);
    int kit = std::atoi(argv[2]);
    if (const char* e = std::getenv("TG_DEPTH")) TG_DEPTH = std::atoi(e);
    if (const char* e = std::getenv("TG_SPLIT58")) TG_SPLIT58 = std::atoi(e);
    if (const char* e = std::getenv("ZD_MASK")) ZD_MASK = std::atoi(e);
    if (const char* e = std::getenv("ZD_MINLEN")) ZD_MINLEN = std::atof(e);
    if (const char* e = std::getenv("ZD_SCALE")) ZD_SCALE = std::atof(e);
    if (const char* e = std::getenv("ZD_TTY")) ZD_TTY = std::atoi(e);
    if (const char* e = std::getenv("TG_MIX")) TG_MIX = std::atoi(e);
    if (const char* e = std::getenv("ZD_SING")) ZD_SING = std::atof(e);
    if (const char* e = std::getenv("ZD_SGM")) ZD_SGM = std::atof(e);
    const bool sym = ((ZD_MASK & 1) == ((ZD_MASK >> 1) & 1));   // factors 0 and 1 interchangeable?
    int N = std::atoi(argv[3]);
    int nthreads = std::atoi(argv[4]);
    const char* outpath = argv[5];

    auto t0 = std::chrono::steady_clock::now();
    std::vector<uint8_t> T((size_t)(N + 1) * (N + 1), 0);
    std::atomic<int> next_i{0};
    std::atomic<int> total_cert{0}, extra_cert{0}, lp_pass_cnt{0};

    auto worker = [&]() {
        int local_cnt = 0, local_ext = 0, local_lp = 0;
        while (true) {
            int i = next_i.fetch_add(1);
            if (i > N) break;
            for (int j = 0; j <= N; ++j) {
                if (sym && i < j) continue;
                double al[3] = { (double)i / N, (double)j / N, 1.0 - (double)(i + j + 2) / N };
                double au[3] = { (double)(i + 1) / N, (double)(j + 1) / N, 1.0 - (double)(i + j) / N };
                if (au[2] <= 0.0) continue;
                if (al[2] < 0.0) al[2] = 0.0;
                auto cb = build_cands_base(al, au, kit);
                if (check_with_cands(cb, r, al, au)) {
                    T[(size_t)i * (N + 1) + j] = 1;
                    if (sym) T[(size_t)j * (N + 1) + i] = 1;
                    local_cnt += (i == j || !sym) ? 1 : 2;
                } else {
                    // Fast LP feasibility filter on 9x9x9 grid
                    double am[3];
                    for (int k = 0; k < 3; ++k) am[k] = 0.5 * (al[k] + au[k]);
                    bool lp_ok = true;
                    for (int i0 = 0; i0 <= 8 && lp_ok; ++i0)
                      for (int i1 = 0; i1 <= 8 && lp_ok; ++i1)
                        for (int i2 = 0; i2 <= 8 && lp_ok; ++i2) {
                            double pt[3] = {0.1 * i0, 0.1 * i1, 0.1 * i2};
                            if (!lp_feasible_point(cb, r, am, pt)) lp_ok = false;
                        }
                    if (lp_ok && al[0] >= 0.35 && al[0] <= 0.65 && al[1] >= 0.03 && al[2] >= 0.03) {
                        local_lp++;
                        auto cc = build_cands_convex(al, au, kit);
                        add_zd_cands(cc, al);
                        if (check_with_cands(cc, r, al, au)) {
                            T[(size_t)i * (N + 1) + j] = 1;
                            if (sym) T[(size_t)j * (N + 1) + i] = 1;
                            local_cnt += (i == j || !sym) ? 1 : 2;
                            local_ext += (i == j || !sym) ? 1 : 2;
                        }
                    }
                }
            }
        }
        total_cert.fetch_add(local_cnt);
        extra_cert.fetch_add(local_ext);
        lp_pass_cnt.fetch_add(local_lp);
    };

    std::vector<std::thread> threads;
    for (int t = 0; t < nthreads; ++t) threads.emplace_back(worker);
    for (auto& th : threads) th.join();

    std::ofstream out(outpath, std::ios::binary);
    out.write((char*)&N, sizeof(int));
    out.write((char*)&r, sizeof(double));
    out.write((char*)&kit, sizeof(int));
    out.write((char*)T.data(), T.size());
    out.close();

    auto t1 = std::chrono::steady_clock::now();
    double secs = std::chrono::duration<double>(t1 - t0).count();
    std::cout << "Generated " << outpath << " N=" << N << " r=" << r << " kit=" << kit
              << " certified=" << total_cert.load() << " extra=" << extra_cert.load()
              << " lp_pass=" << lp_pass_cnt.load()
              << (ZD_MASK ? " ZD_MASK=" + std::to_string(ZD_MASK) + " ZD_MINLEN=" + std::to_string(ZD_MINLEN) : std::string())
              << (ZD_TTY ? " ZD_TTY=1" : "")
              << (TG_MIX ? " TG_MIX=" + std::to_string(TG_MIX) : std::string())
              << (ZD_SCALE != 1.0 ? " ZD_SCALE=" + std::to_string(ZD_SCALE) + " (TEST ONLY, NOT VALID)" : std::string())
              << ((ZD_SING != 1.0 || ZD_SGM != 1.0) ? " ZD_SING=" + std::to_string(ZD_SING) + " ZD_SGM=" + std::to_string(ZD_SGM) + " (TEST ONLY, NOT VALID)" : std::string())
              << " (" << secs << "s)" << std::endl;
    return 0;
}
