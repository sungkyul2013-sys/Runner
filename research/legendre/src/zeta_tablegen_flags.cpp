#include <iostream>
#include <fstream>
#include <vector>
#include <cmath>
#include <algorithm>
#include <thread>
#include <atomic>
#include <chrono>
#include <cstdlib>
static bool flag_off(const char* n){ const char* e=std::getenv(n); return e && std::atoi(e)!=0; }

struct Term { double c0; double A[3]; double B[3]; };
struct Cand { std::vector<Term> terms; int prop12_mask = 0; };

static const double TAU = 0.5;
static const double T1TOL = -1e-9;
static const double T2TOL = -1e-12;
static const double T57TOL = -1e-9;
static const double EPS = 1e-9;
// Bourgain (2017): mu(1/2) <= 13/84 => alpha_0 * (sigma_0 - 0.5) <= 0.5 * 13/84 = 13/168
static const double ZETA_MU_HALF_LIMIT = 0.5 * (13.0 / 84.0);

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

std::vector<Cand> build_zeta_cands_base(const double al[3], const double au[3]) {
    std::vector<Cand> cands;
    { Cand c; c.terms.push_back({TAU, {0,0,0}, {0,0,0}}); cands.push_back(c); }
    std::vector<Cand> a_bounds;
    // 4th moment: T L^{2-4s0}
    { Cand c; c.terms.push_back({TAU, {2.0, 0, 0}, {-4.0, 0, 0}}); a_bounds.push_back(c); }
    // 12th moment (Heath-Brown): T^2 L^{6-12s0}
    { Cand c; c.terms.push_back({2.0 * TAU, {6.0, 0, 0}, {-12.0, 0, 0}}); a_bounds.push_back(c); }

    // Watt (1995): int |zeta(1/2+it)|^4 |M(1/2+it)|^2 dt << T^eps (T + T^{1/2} M^2) for M <= T
    // Bettin-Chandee-Radziwill (2015): int |zeta(1/2+it)|^2 |M(1/2+it)|^2 dt << T^{1+eps} for M <= T^{17/33}
    // ZT1=1: BCR is a dyadic estimate (M < T_1^{17/33} on [T_1, 2T_1]); the zeta conversion is used at heights
    //        T_1 >= A/z_2 = x^{al[0]-o(1)} ([J] Lemma 5.4/5.5), so require M < x^{(17/33) min(al[0], 1/2)}.
    // ZT1=2: in addition require Watt's M <= T_1 at that lowest height.  Default (unset): original thresholds.
    static const int zt1 = std::getenv("ZT1") ? std::atoi(std::getenv("ZT1")) : 0;
    const double hW = (zt1 >= 2) ? std::min(al[0], TAU) : TAU, tW = (zt1 >= 2) ? -1e-9 : 1e-12;
    const double hB = (zt1 >= 1) ? std::min(al[0], TAU) : TAU, tB = (zt1 >= 1) ? -1e-9 : 1e-12;
    if (!flag_off("NO_WATT_BCR"))
    for (int w1 = 0; w1 <= 6; ++w1) {
        for (int w2 = 0; w2 <= 6; ++w2) {
            if (w1 == 0 && w2 == 0) continue;
            double m_max = w1 * au[1] + w2 * au[2];
            if (m_max <= hW + tW) {
                Cand c;
                c.terms.push_back({TAU, {2.0, (double)w1, (double)w2}, {-4.0, -2.0*w1, -2.0*w2}});
                c.terms.push_back({0.5 * TAU, {2.0, 3.0*w1, 3.0*w2}, {-4.0, -2.0*w1, -2.0*w2}});
                a_bounds.push_back(std::move(c));
            }
            if (m_max <= (17.0 / 33.0) * hB + tB) {
                Cand c;
                c.terms.push_back({TAU, {1.0, (double)w1, (double)w2}, {-2.0, -2.0*w1, -2.0*w2}});
                a_bounds.push_back(std::move(c));
            }
        }
    }

    if (!flag_off("NO_DI")) {
    // Deshouillers-Iwaniec (1984) Theorem 1/2:
    // int |zeta(1/2+it)|^2 |N(1/2+it)|^2 |K(1/2+it)|^2 dt << T^eps (T + T^{1/2} N^{3/4} K + T^{1/2} N K^{1/2} + N^{7/4} K^{3/2}) for N >= K
    for (int w1 = 1; w1 <= 4; ++w1) {
        for (int w2 = 1; w2 <= 4; ++w2) {
            if (w1 * al[1] >= w2 * au[2] - 1e-12) {
                // N = B^w1 >= K = C^w2
                Cand c;
                c.terms.push_back({TAU,       {1.0, 1.0*w1,  1.0*w2}, {-2.0, -2.0*w1, -2.0*w2}});
                c.terms.push_back({0.5 * TAU, {1.0, 1.75*w1, 2.0*w2}, {-2.0, -2.0*w1, -2.0*w2}});
                c.terms.push_back({0.5 * TAU, {1.0, 2.0*w1,  1.5*w2}, {-2.0, -2.0*w1, -2.0*w2}});
                c.terms.push_back({0.0,       {1.0, 2.75*w1, 2.5*w2}, {-2.0, -2.0*w1, -2.0*w2}});
                a_bounds.push_back(std::move(c));
            }
            if (w2 * al[2] >= w1 * au[1] - 1e-12) {
                // N = C^w2 >= K = B^w1
                Cand c;
                c.terms.push_back({TAU,       {1.0, 1.0*w1,  1.0*w2}, {-2.0, -2.0*w1, -2.0*w2}});
                c.terms.push_back({0.5 * TAU, {1.0, 2.0*w1,  1.75*w2}, {-2.0, -2.0*w1, -2.0*w2}});
                c.terms.push_back({0.5 * TAU, {1.0, 1.5*w1,  2.0*w2}, {-2.0, -2.0*w1, -2.0*w2}});
                c.terms.push_back({0.0,       {1.0, 2.5*w1,  2.75*w2}, {-2.0, -2.0*w1, -2.0*w2}});
                a_bounds.push_back(std::move(c));
            }
        }
    }

    } // NO_DI
    for (auto& c : a_bounds) cands.push_back(c);

    std::vector<Cand> bc_bounds;
    for (int mask = 1; mask < 8; ++mask) {
        double p = 0.0, p_max = 0.0;
        for (int k = 0; k < 3; ++k) if (mask & (1 << k)) { p += al[k]; p_max += au[k]; }
        if (p <= 0.0) continue;
        int wmax = std::min(30, std::max(8, (int)std::ceil(1.0 / p)));
        for (int w = 1; w <= wmax; ++w) {
            if (w * p > 3.0 + 1e-12) break;
            double ws[3] = { (mask&1)?(double)w:0.0, (mask&2)?(double)w:0.0, (mask&4)?(double)w:0.0 };
            // MVT
            { Cand c; c.terms.push_back({0.0, {2*ws[0],2*ws[1],2*ws[2]}, {-2*ws[0],-2*ws[1],-2*ws[2]}});
              c.terms.push_back({TAU, {1*ws[0],1*ws[1],1*ws[2]}, {-2*ws[0],-2*ws[1],-2*ws[2]}}); bc_bounds.push_back(c); }
            // Huxley
            { Cand c; c.terms.push_back({0.0, {2*ws[0],2*ws[1],2*ws[2]}, {-2*ws[0],-2*ws[1],-2*ws[2]}});
              c.terms.push_back({TAU, {4*ws[0],4*ws[1],4*ws[2]}, {-6*ws[0],-6*ws[1],-6*ws[2]}}); bc_bounds.push_back(c); }
            // Heath-Brown
            { Cand c; c.terms.push_back({0.0, {2*ws[0],2*ws[1],2*ws[2]}, {-2*ws[0],-2*ws[1],-2*ws[2]}});
              c.terms.push_back({TAU, {10*ws[0],10*ws[1],10*ws[2]}, {-13*ws[0],-13*ws[1],-13*ws[2]}}); bc_bounds.push_back(c); }
            // Jutila
            { static const int jks[] = {2, 3, 4, 5, 6};
              for (int jk : jks) {
                double a1 = 4.0 - 2.0 / jk, b1 = 6.0 - 2.0 / jk;
                double a2 = 6.0 * jk, b2 = 8.0 * jk;
                Cand c;
                c.terms.push_back({0.0, {2*ws[0],2*ws[1],2*ws[2]}, {-2*ws[0],-2*ws[1],-2*ws[2]}});
                c.terms.push_back({TAU, {a1*ws[0],a1*ws[1],a1*ws[2]}, {-b1*ws[0],-b1*ws[1],-b1*ws[2]}});
                c.terms.push_back({TAU, {a2*ws[0],a2*ws[1],a2*ws[2]}, {-b2*ws[0],-b2*ws[1],-b2*ws[2]}});
                bc_bounds.push_back(c);
              }
            }
            // GM Thm 1.1
            { Cand c; c.terms.push_back({0.0, {2*ws[0],2*ws[1],2*ws[2]}, {-2*ws[0],-2*ws[1],-2*ws[2]}});
              c.terms.push_back({0.0, {3.6*ws[0],3.6*ws[1],3.6*ws[2]}, {-4*ws[0],-4*ws[1],-4*ws[2]}});
              c.terms.push_back({TAU, {2.4*ws[0],2.4*ws[1],2.4*ws[2]}, {-4*ws[0],-4*ws[1],-4*ws[2]}}); bc_bounds.push_back(c); }
            // GM Prop 12.1
            if (w * p >= (5.0 / 6.0) * TAU && w * p_max <= TAU) {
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
                    bc_bounds.push_back(c);
                }
            }
            // GM (12.1) full
            if (w * p >= 0.75 * TAU && w * p_max <= TAU) {
                static const int ks[] = {1, 2, 3, 4};
                for (int k_gm : ks) add_gm12_1(bc_bounds, ws, 0.0, k_gm);
            }
            // Subdivided GM (12.1)
            if (w * p_max <= TAU) {
                static const double gammas[] = {1.0, 1.1, 1.2, 4.0 / 3.0};
                static const int ks[] = {1, 2, 3};
                for (double gam : gammas) {
                    if (gam * w * p_max <= TAU) {
                        for (int k_gm : ks) add_gm12_1(bc_bounds, ws, gam, k_gm);
                    }
                }
            }
        }
    }
    for (auto& c : bc_bounds) cands.push_back(c);

    // Combine top a_bounds (first 6, i.e., 4th, 12th, and small Watt/BCR) with non-subGM bc_bounds
    static const double thetas[] = {0.25, 1.0/3.0, 0.5, 2.0/3.0, 0.75};
    size_t na = std::min(a_bounds.size(), (size_t)8);
    for (double th : thetas) {
        for (size_t ia = 0; ia < na; ++ia) {
            const auto& ca = a_bounds[ia];
            for (const auto& cb : bc_bounds) {
                if (cb.terms.size() > 4 || (cb.terms.size() == 3 && cb.terms[2].B[0] + cb.terms[2].B[1] + cb.terms[2].B[2] < -10.0) || (cb.terms.size() == 2 && cb.terms[1].B[0] + cb.terms[1].B[1] + cb.terms[1].B[2] < -10.0)) continue; // keep combinations fast (MVT, Huxley, HB, Jutila, GM1.1, Prop12.1)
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
    return cands;
}

std::vector<Cand> build_zeta_cands_extra(const double al[3], const double au[3]) {
    std::vector<Cand> cands;
    std::vector<Cand> a_bounds;
    { Cand c; c.terms.push_back({TAU, {0,0,0}, {0,0,0}}); a_bounds.push_back(c); }
    { Cand c; c.terms.push_back({TAU, {2.0, 0, 0}, {-4.0, 0, 0}}); a_bounds.push_back(c); }
    { Cand c; c.terms.push_back({2.0 * TAU, {6.0, 0, 0}, {-12.0, 0, 0}}); a_bounds.push_back(c); }

    std::vector<Cand> b_only, c_only;
    for (int mask : {2, 4}) {
        double p = (mask == 2) ? al[1] : al[2];
        double p_max = (mask == 2) ? au[1] : au[2];
        if (p <= 0.0) continue;
        int wmax = std::min(12, std::max(4, (int)std::ceil(1.0 / p)));
        auto& vec = (mask == 2) ? b_only : c_only;
        for (int w = 1; w <= wmax; ++w) {
            if (w * p > 2.5 + 1e-12) break;
            double ws[3] = { 0.0, (mask==2)?(double)w:0.0, (mask==4)?(double)w:0.0 };
            { Cand c; c.terms.push_back({0.0, {2*ws[0],2*ws[1],2*ws[2]}, {-2*ws[0],-2*ws[1],-2*ws[2]}});
              c.terms.push_back({TAU, {1*ws[0],1*ws[1],1*ws[2]}, {-2*ws[0],-2*ws[1],-2*ws[2]}}); vec.push_back(c); }
            { Cand c; c.terms.push_back({0.0, {2*ws[0],2*ws[1],2*ws[2]}, {-2*ws[0],-2*ws[1],-2*ws[2]}});
              c.terms.push_back({TAU, {4*ws[0],4*ws[1],4*ws[2]}, {-6*ws[0],-6*ws[1],-6*ws[2]}}); vec.push_back(c); }
            { Cand c; c.terms.push_back({0.0, {2*ws[0],2*ws[1],2*ws[2]}, {-2*ws[0],-2*ws[1],-2*ws[2]}});
              c.terms.push_back({0.0, {3.6*ws[0],3.6*ws[1],3.6*ws[2]}, {-4*ws[0],-4*ws[1],-4*ws[2]}});
              c.terms.push_back({TAU, {2.4*ws[0],2.4*ws[1],2.4*ws[2]}, {-4*ws[0],-4*ws[1],-4*ws[2]}}); vec.push_back(c); }
            if (w * p >= (5.0 / 6.0) * TAU && w * p_max <= TAU) {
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
                    vec.push_back(c);
                }
            }
        }
    }
    static const double thetas[] = {0.2, 0.25, 1.0/3.0, 0.4, 0.5, 0.6, 2.0/3.0, 0.75, 0.8};
    for (double th : thetas) {
        for (const auto& cb : b_only) {
            for (const auto& cc : c_only) {
                Cand comb;
                comb.prop12_mask = cb.prop12_mask | cc.prop12_mask;
                for (const auto& tb : cb.terms) {
                    for (const auto& tc : cc.terms) {
                        Term t;
                        t.c0 = th * tb.c0 + (1.0 - th) * tc.c0;
                        for (int k = 0; k < 3; ++k) {
                            t.A[k] = th * tb.A[k] + (1.0 - th) * tc.A[k];
                            t.B[k] = th * tb.B[k] + (1.0 - th) * tc.B[k];
                        }
                        comb.terms.push_back(t);
                    }
                }
                cands.push_back(std::move(comb));
            }
        }
    }
    for (double th : thetas) {
        for (const auto& ca : a_bounds) {
            for (const auto& cb : b_only) {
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
            for (const auto& cc : c_only) {
                Cand comb;
                comb.prop12_mask = ca.prop12_mask | cc.prop12_mask;
                for (const auto& ta : ca.terms) {
                    for (const auto& tc : cc.terms) {
                        Term t;
                        t.c0 = th * ta.c0 + (1.0 - th) * tc.c0;
                        for (int k = 0; k < 3; ++k) {
                            t.A[k] = th * ta.A[k] + (1.0 - th) * tc.A[k];
                            t.B[k] = th * ta.B[k] + (1.0 - th) * tc.B[k];
                        }
                        comb.terms.push_back(t);
                    }
                }
                cands.push_back(std::move(comb));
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
        double v1 = al[k]*(Ak + Bk*sl[k]), v2 = al[k]*(Ak + Bk*su[k]);
        double v3 = au[k]*(Ak + Bk*sl[k]), v4 = au[k]*(Ak + Bk*su[k]);
        total += std::max({v1, v2, v3, v4});
    }
    return total;
}

bool cand_passes_box(const Cand& c, double r,
                     const double al[3], const double au[3],
                     const double sl[3], const double su[3]) {
    if (c.prop12_mask != 0) {
        for (int k = 0; k < 3; ++k) {
            if ((c.prop12_mask & (1 << k)) && sl[k] < 0.7 - 1e-15) return false;
        }
    }
    bool ok57 = true;
    for (const auto& f : c.terms) if (maxdiff(f, 0, 0, r, al, au, sl, su) > T57TOL) { ok57 = false; break; }
    if (ok57) return true;
    for (int X = 1; X <= 2; ++X) {
        bool ok58 = true;
        for (const auto& f : c.terms) {
            if (maxdiff(f, 1, X, r, al, au, sl, su) > T1TOL ||
                maxdiff(f, 2, X, r, al, au, sl, su) > T2TOL) { ok58 = false; break; }
        }
        if (ok58) return true;
    }
    return false;
}

int TG_DEPTH = 7; int TG_SPLIT58 = 0;
// (5.8) bounds the single number |T_sigma|; a candidate meeting t1(X) and a (possibly different) candidate
// meeting t2(X) together suffice. X ranges over the non-zeta factors 1,2 as in cand_passes_box.
bool cand_meets(const Cand& c, int tt, int X, double r, const double al[3], const double au[3],
                const double sl[3], const double su[3]) {
    if (c.prop12_mask != 0) {
        for (int k = 0; k < 3; ++k) if ((c.prop12_mask & (1 << k)) && sl[k] < 0.7 - 1e-15) return false;
    }
    double tol = (tt == 1) ? T1TOL : T2TOL;
    for (const auto& f : c.terms) if (maxdiff(f, tt, X, r, al, au, sl, su) > tol) return false;
    return true;
}
bool leaf_split_ok(const std::vector<Cand>& cands, double r, const double al[3], const double au[3],
                   const double sl[3], const double su[3]) {
    for (int X = 1; X <= 2; ++X) {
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
    if (al[0] * (sl[0] - 0.5) > ZETA_MU_HALF_LIMIT + 1e-9) return true;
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
            if (am[0] * (pt[0] - 0.5) > ZETA_MU_HALF_LIMIT + 1e-9) continue;
            bool ok = false;
            for (const auto& c : cands) if (cand_passes_box(c, r, am, am, pt, pt)) { ok = true; break; }
            if (!ok && TG_SPLIT58 && leaf_split_ok(cands, r, am, am, pt, pt)) ok = true;
            if (!ok) return false;
        }
    double sl[3] = {0.0, 0.0, 0.0}, su[3] = {0.8, 0.8, 0.8};
    return rec(cands, r, al, au, sl, su, 0);
}

int main(int argc, char** argv) {
    double r = std::atof(argv[1]);
    if (const char* e = std::getenv("TG_DEPTH")) TG_DEPTH = std::atoi(e);
    if (const char* e = std::getenv("TG_SPLIT58")) TG_SPLIT58 = std::atoi(e);
    int N = std::atoi(argv[2]);
    int nthreads = std::atoi(argv[3]);
    const char* outpath = argv[4];

    auto t0 = std::chrono::steady_clock::now();
    std::vector<uint8_t> T((size_t)(N + 1) * (N + 1), 0);
    int i_start = (int)std::ceil(0.25 * N - 1e-12);
    std::atomic<int> next_i{i_start};
    std::atomic<int> total_cert{0}, extra_cert{0};

    auto worker = [&]() {
        int local_cnt = 0, local_ext = 0;
        while (true) {
            int i = next_i.fetch_add(1);
            if (i > N) break;
            for (int j = 0; j <= N; ++j) {
                double al[3] = { (double)i / N, (double)j / N, 1.0 - (double)(i + j + 2) / N };
                double au[3] = { (double)(i + 1) / N, (double)(j + 1) / N, 1.0 - (double)(i + j) / N };
                if (au[2] <= 0.0) continue;
                if (al[2] < 0.0) al[2] = 0.0;
                if (al[0] < 0.25) continue;
                if ((au[1] < 0.5 - EPS && au[2] < 0.25 + r - EPS) ||
                    (au[2] < 0.5 - EPS && au[1] < 0.25 + r - EPS)) {
                    T[(size_t)i * (N + 1) + j] = 1;
                    local_cnt++;
                    continue;
                }
                auto cb = build_zeta_cands_base(al, au);
                if (check_with_cands(cb, r, al, au)) {
                    T[(size_t)i * (N + 1) + j] = 1;
                    local_cnt++;
                } else {
                    auto ce = build_zeta_cands_extra(al, au);
                    if (check_with_cands(ce, r, al, au)) {
                        T[(size_t)i * (N + 1) + j] = 1;
                        local_cnt++;
                        local_ext++;
                    }
                }
            }
        }
        total_cert.fetch_add(local_cnt);
        extra_cert.fetch_add(local_ext);
    };

    std::vector<std::thread> threads;
    for (int t = 0; t < nthreads; ++t) threads.emplace_back(worker);
    for (auto& th : threads) th.join();

    int kit = 2;
    std::ofstream out(outpath, std::ios::binary);
    out.write((char*)&N, sizeof(int));
    out.write((char*)&r, sizeof(double));
    out.write((char*)&kit, sizeof(int));
    out.write((char*)T.data(), T.size());
    out.close();

    auto t1 = std::chrono::steady_clock::now();
    double secs = std::chrono::duration<double>(t1 - t0).count();
    std::cout << "Generated " << outpath << " N=" << N << " r=" << r
              << " certified=" << total_cert.load() << " extra=" << extra_cert.load()
              << " (" << secs << "s)" << std::endl;
    return 0;
}
