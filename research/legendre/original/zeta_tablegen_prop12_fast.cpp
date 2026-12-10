#include <iostream>
#include <fstream>
#include <vector>
#include <cmath>
#include <algorithm>
#include <thread>
#include <atomic>
#include <chrono>

struct Term { double c0; double A[3]; double B[3]; };
struct Cand { std::vector<Term> terms; int prop12_mask = 0; };

static const double TAU = 0.5;
static const double T1TOL = -1e-9;
static const double T2TOL = -1e-12;
static const double T57TOL = -1e-9;
static const double EPS = 1e-9;

std::vector<Cand> build_zeta_cands_base(const double al[3], const double au[3]) {
    std::vector<Cand> cands;
    { Cand c; c.terms.push_back({TAU, {0,0,0}, {0,0,0}}); cands.push_back(c); }
    std::vector<Cand> a_bounds;
    { Cand c; c.terms.push_back({TAU, {2.0, 0, 0}, {-4.0, 0, 0}}); a_bounds.push_back(c); }
    { Cand c; c.terms.push_back({2.0 * TAU, {6.0, 0, 0}, {-12.0, 0, 0}}); a_bounds.push_back(c); }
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
            { Cand c; c.terms.push_back({0.0, {2*ws[0],2*ws[1],2*ws[2]}, {-2*ws[0],-2*ws[1],-2*ws[2]}});
              c.terms.push_back({TAU, {1*ws[0],1*ws[1],1*ws[2]}, {-2*ws[0],-2*ws[1],-2*ws[2]}}); bc_bounds.push_back(c); }
            { Cand c; c.terms.push_back({0.0, {2*ws[0],2*ws[1],2*ws[2]}, {-2*ws[0],-2*ws[1],-2*ws[2]}});
              c.terms.push_back({TAU, {4*ws[0],4*ws[1],4*ws[2]}, {-6*ws[0],-6*ws[1],-6*ws[2]}}); bc_bounds.push_back(c); }
            { Cand c; c.terms.push_back({0.0, {2*ws[0],2*ws[1],2*ws[2]}, {-2*ws[0],-2*ws[1],-2*ws[2]}});
              c.terms.push_back({0.0, {3.6*ws[0],3.6*ws[1],3.6*ws[2]}, {-4*ws[0],-4*ws[1],-4*ws[2]}});
              c.terms.push_back({TAU, {2.4*ws[0],2.4*ws[1],2.4*ws[2]}, {-4*ws[0],-4*ws[1],-4*ws[2]}}); bc_bounds.push_back(c); }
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
        }
    }
    for (auto& c : bc_bounds) cands.push_back(c);
    static const double thetas[] = {0.25, 1.0/3.0, 0.5, 2.0/3.0, 0.75};
    for (double th : thetas) {
        for (const auto& ca : a_bounds) {
            for (const auto& cb : bc_bounds) {
                Cand comb;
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
                cands.push_back(comb);
            }
        }
    }
    return cands;
}

std::vector<Cand> build_zeta_cands_extra(const double al[3]) {
    std::vector<Cand> cands;
    std::vector<Cand> a_bounds;
    { Cand c; c.terms.push_back({TAU, {0,0,0}, {0,0,0}}); a_bounds.push_back(c); }
    { Cand c; c.terms.push_back({TAU, {2.0, 0, 0}, {-4.0, 0, 0}}); a_bounds.push_back(c); }
    { Cand c; c.terms.push_back({2.0 * TAU, {6.0, 0, 0}, {-12.0, 0, 0}}); a_bounds.push_back(c); }

    std::vector<Cand> b_only, c_only;
    for (int mask : {2, 4}) {
        double p = (mask == 2) ? al[1] : al[2];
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
        }
    }
    static const double thetas[] = {0.2, 0.25, 1.0/3.0, 0.4, 0.5, 0.6, 2.0/3.0, 0.75, 0.8};
    // Combine b_only with c_only
    for (double th : thetas) {
        for (const auto& cb : b_only) {
            for (const auto& cc : c_only) {
                Cand comb;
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
                cands.push_back(comb);
            }
        }
    }
    // Combine a_bounds[0] (Cand0) with b_only/c_only
    for (double th : thetas) {
        for (const auto& cb : b_only) {
            Cand comb;
            for (const auto& ta : a_bounds[0].terms) {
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
            cands.push_back(comb);
        }
        for (const auto& cc : c_only) {
            Cand comb;
            for (const auto& ta : a_bounds[0].terms) {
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
            cands.push_back(comb);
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

bool rec(const std::vector<Cand>& cands, double r,
         const double al[3], const double au[3],
         const double sl[3], const double su[3], int depth) {
    for (const auto& c : cands) if (cand_passes_box(c, r, al, au, sl, su)) return true;
    if (depth >= 7) return false;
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
            if (!ok) return false;
        }
    double sl[3] = {0.0, 0.0, 0.0}, su[3] = {0.8, 0.8, 0.8};
    return rec(cands, r, al, au, sl, su, 0);
}

int main(int argc, char** argv) {
    double r = std::atof(argv[1]);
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
