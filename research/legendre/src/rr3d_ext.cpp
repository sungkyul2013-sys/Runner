#include <cstdlib>
#include <iostream>
#include <fstream>
#include <vector>
#include <cmath>
#include <algorithm>
#include <cstdint>
#include <iomanip>
#include <thread>
#include <atomic>
#include <chrono>
#include <string>
#include <cstdio>
#include <cstdarg>
#include <mutex>

static const double EPS = 1e-9;

// ---- certificate output (env CERT=file; default off; format: CERT_SPEC_KO.md) -----------------------------
// Every level-2 box writes the tree of treatments the sieve finally used, one record per line, numbers as %.17g
// (exact doubles).  Records of abandoned attempts are cut off again (ctrunc), so only the accepted tree remains.
// The output never feeds back into the computation: with CERT unset every helper returns at once.
int CERT_ON = 0;
thread_local std::string tl_cert;
static inline size_t cmark() { return tl_cert.size(); }
static inline void ctrunc(size_t m) { if (CERT_ON && tl_cert.size() > m) tl_cert.resize(m); }
static void cput(const char* fmt, ...) {
    if (!CERT_ON) return;
    char buf[512];
    va_list ap; va_start(ap, fmt);
    int k = vsnprintf(buf, sizeof buf, fmt, ap);
    va_end(ap);
    if (k >= (int)sizeof buf) { std::fprintf(stderr, "CERT record too long\n"); std::exit(3); }
    if (k > 0) tl_cert.append(buf, k);
}
static void cnums(const double* a, const double* b, int n) {   // appends " a0 b0 a1 b1 ..."
    if (!CERT_ON) return;
    for (int i = 0; i < n; ++i) cput(" %.17g %.17g", a[i], b[i]);
}

int TAB_N = 0;
double TAB_R = 0.0;
int TAB_KIT = 0;
std::vector<uint8_t> TAB;
std::vector<int> BADPS;

bool load_table(const char* path) {
    std::ifstream in(path, std::ios::binary);
    if (!in) return false;
    in.read((char*)&TAB_N, sizeof(int));
    in.read((char*)&TAB_R, sizeof(double));
    in.read((char*)&TAB_KIT, sizeof(int));
    TAB.resize((size_t)(TAB_N + 1) * (TAB_N + 1));
    in.read((char*)TAB.data(), TAB.size());
    BADPS.assign((size_t)(TAB_N + 1) * (TAB_N + 2), 0);
    for (int i = 0; i <= TAB_N; ++i) {
        int s = 0;
        BADPS[(size_t)i * (TAB_N + 2) + 0] = 0;
        for (int j = 0; j <= TAB_N; ++j) {
            int bad = (TAB[(size_t)i * (TAB_N + 1) + j] == 0) ? 1 : 0;
            s += bad;
            BADPS[(size_t)i * (TAB_N + 2) + (j + 1)] = s;
        }
    }
    return true;
}

inline bool tab_ok(double Al, double Au, double Bl, double Bu, double Cl, double Cu) {
    if (TAB_N == 0) return false;
    if (Au < Al || Bu < Bl || Cu < Cl) return false;
    if (Al < 0 || Bl < 0 || Cl < 0) return false;
    if (Au > 1.0 || Bu > 1.0 || Cu > 1.0) return false;
    // All arguments of floor below are >= 0 here, so a truncating cast gives the same integers.
    const int N = TAB_N;
    int i0 = (int)(Al * N);
    int i1 = std::min(N, (int)(Au * N));
    int j_lo_b = (int)(Bl * N);
    int j_hi_b = std::min(N, (int)(Bu * N));
    const int c_lo = (int)((1.0 - Cu) * N) - 2;
    const int c_hi = (int)((1.0 - Cl) * N);
    const int* ps = BADPS.data();
    const size_t W = (size_t)N + 2;
    for (int i = i0; i <= i1; ++i) {
        int j0 = std::max(j_lo_b, c_lo - i);
        int j1 = std::min(j_hi_b, c_hi - i);
        if (j0 <= j1) {
            const int* row = ps + (size_t)i * W;
            if (row[j1 + 1] - row[j0] > 0) return false;
        }
    }
    return true;
}

int ZTAB_N = 0;
std::vector<uint8_t> ZTAB;
std::vector<int> ZBADPS;

bool load_ztable(const char* path) {
    std::ifstream in(path, std::ios::binary);
    if (!in) return false;
    double zr; int zkit;
    in.read((char*)&ZTAB_N, sizeof(int));
    in.read((char*)&zr, sizeof(double));
    in.read((char*)&zkit, sizeof(int));
    ZTAB.resize((size_t)(ZTAB_N + 1) * (ZTAB_N + 1));
    in.read((char*)ZTAB.data(), ZTAB.size());
    ZBADPS.assign((size_t)(ZTAB_N + 1) * (ZTAB_N + 2), 0);
    for (int i = 0; i <= ZTAB_N; ++i) {
        int s = 0;
        ZBADPS[(size_t)i * (ZTAB_N + 2) + 0] = 0;
        for (int j = 0; j <= ZTAB_N; ++j) {
            int bad = (ZTAB[(size_t)i * (ZTAB_N + 1) + j] == 0) ? 1 : 0;
            s += bad;
            ZBADPS[(size_t)i * (ZTAB_N + 2) + (j + 1)] = s;
        }
    }
    return true;
}

inline bool ztab_ok(double Al, double Au, double Bl, double Bu, double Cl, double Cu) {
    if (ZTAB_N == 0) return false;
    if (Au < Al || Bu < Bl || Cu < Cl) return false;
    if (Al < 0.25 || Bl < 0 || Cl < 0) return false;
    if (Au > 1.0 || Bu > 1.0 || Cu > 1.0) return false;
    int i0 = std::max(0, (int)std::floor(Al * ZTAB_N));
    int i1 = std::min(ZTAB_N, (int)std::floor(Au * ZTAB_N));
    int j_lo_b = std::max(0, (int)std::floor(Bl * ZTAB_N));
    int j_hi_b = std::min(ZTAB_N, (int)std::floor(Bu * ZTAB_N));
    for (int i = i0; i <= i1; ++i) {
        int j_lo_c = (int)std::floor((1.0 - Cu) * ZTAB_N) - i - 2;
        int j_hi_c = (int)std::floor((1.0 - Cl) * ZTAB_N) - i;
        int j0 = std::max(j_lo_b, j_lo_c);
        int j1 = std::min(j_hi_b, j_hi_c);
        if (j0 <= j1) {
            if (j0 < 0 || j1 > ZTAB_N) return false;
            int bad = ZBADPS[(size_t)i * (ZTAB_N + 2) + (j1 + 1)] - ZBADPS[(size_t)i * (ZTAB_N + 2) + j0];
            if (bad > 0) return false;
        }
    }
    return true;
}

double R_PARAM = 0.058;
int MODE = 2;
int USE_HB = 1;
int USE_HB2 = 1;
int USE_EXACT_ORD = 1;
int USE_ZETA_CERT = 1;
int MAXN = 6;
double HR1 = 1.0 / 1000.0;
double HC = 1.0 / 200.0;
int ADAPT_DEPTH = -3;
double HC_DEC = 0.0;
// Heath-Brown piece-length grid (env HB_STEP, JSTEP). A finer grid only shrinks the intervals each check sees.
double G_HB_STEP = 0.005, G_JSTEP = 0.01;
int P3_ADAPT_MAX = 4;
int N4_ADAPT_MAX = 3;
int USE_ROLE_REV = 1;

// R1NT (audit addition): a group that contains the sieve piece R_1 is a Dirichlet polynomial
// >= z_1 (R_1 runs over primes in [z_1, z)), which is all Prop 6.1(i)/(ii) ask of a factor
// ('A, B, C >= z_1'); its length exponent may therefore be ~0.  Flags ntA/ntB/ntC mark such groups.
int R1NT = 0;
int ZLO = 1;  // zeta case (check_factors): scan the zeta length h over [1/4, 1 - sum al].  ZLO=0 restores the old
              // range [max(1/4, 1 - sum be), 1 - sum al], which misses h < 1 - sum be when the R_i take length
              // (found 2026-12-11; runs before that date used the old range).
int SLICEMIN = 0;  // env SLICEMIN=1: per p3 slice (n = 2) use min(z3-decomposition loss, role-reversal loss)
inline bool p75_nt(double Al, double Au, double Bl, double Bu, double Cl, double Cu,
                   bool ntA, bool ntB, bool ntC) {
    if ((!ntA && Al < EPS) || (!ntB && Bl < EPS) || (!ntC && Cl < EPS)) return false;
    if (MODE == 3) return true;
    double half_m_r = 0.5 - R_PARAM;
    double half_p_r = 0.5 + R_PARAM;
    double eight_r = 8.0 * R_PARAM;
    if (Bu > half_m_r - EPS && Al <= half_m_r + EPS) return false;
    if (Bl < half_m_r + EPS) {
        if (Au + 0.6 * Cu >= half_p_r - EPS) return false;
        if (Au >= eight_r + std::min(0.0, 1.0 - 8.0 * Cu) - EPS) return false;
    }
    return true;
}
inline bool p75(double Al, double Au, double Bl, double Bu, double Cl, double Cu) {
    if (Al < EPS || Bl < EPS || Cl < EPS) return false;
    if (MODE == 3) return true;
    double half_m_r = 0.5 - R_PARAM;
    double half_p_r = 0.5 + R_PARAM;
    double eight_r = 8.0 * R_PARAM;
    if (Bu > half_m_r - EPS && Al <= half_m_r + EPS) return false;
    if (Bl < half_m_r + EPS) {
        if (Au + 0.6 * Cu >= half_p_r - EPS) return false;
        if (Au >= eight_r + std::min(0.0, 1.0 - 8.0 * Cu) - EPS) return false;
    }
    return true;
}

bool pred(double Al, double Au, double Bl, double Bu, double Cl, double Cu) {
    double L[3] = {Al, Bl, Cl};
    double U[3] = {Au, Bu, Cu};
    static const int perm[6][3] = {{0,1,2},{0,2,1},{1,0,2},{1,2,0},{2,0,1},{2,1,0}};
    for (int p = 0; p < 6; ++p) {
        if (p75(L[perm[p][0]], U[perm[p][0]],
                L[perm[p][1]], U[perm[p][1]],
                L[perm[p][2]], U[perm[p][2]])) return true;
    }
    if (MODE >= 1 && TAB_N > 0) {
        if (tab_ok(Al, Au, Bl, Bu, Cl, Cu)) return true;
    }
    return false;
}

bool certbox_zeta(double Al, double Au, double Bl, double Bu, double Cl, double Cu) {
    if (!USE_ZETA_CERT) return false;
    if (ZTAB_N > 0) return ztab_ok(Al, Au, Bl, Bu, Cl, Cu);
    return false;
}

inline bool two_parts_arr(const double* vals, int m) {
    int lim = 1 << m;
    for (int mask = 0; mask < lim; ++mask) {
        double s1 = 0.0, s2 = 0.0;
        for (int i = 0; i < m; ++i) {
            if (mask & (1 << i)) s1 += vals[i];
            else s2 += vals[i];
        }
        if (s1 < 0.5 - EPS && s2 < 0.25 + R_PARAM - EPS) return true;
    }
    return false;
}

inline double maxz_b(const double* beta, int n) {
    double minN = 1e9;
    int lim = 1 << n;
    for (int mask = 0; mask < lim; ++mask) {
        double M = 0.0, N = 0.0;
        for (int i = 0; i < n; ++i) {
            if (mask & (1 << i)) M += beta[i];
            else N += beta[i];
        }
        if (M < 0.5 - EPS && M + N < 0.75 - EPS) {
            if (N < minN) minN = N;
        }
    }
    if (minN > 1e8) return -1.0;
    double z = std::min(R_PARAM - EPS, 0.25 + R_PARAM - EPS - minN);
    return (z > 0.0) ? z : -1.0;
}

bool pred(double Al, double Au, double Bl, double Bu, double Cl, double Cu);
// Same as pred() but with per-group 'contains R_1' flags for the [J] (7.5) test.
inline bool pred_nt(double Al, double Au, double Bl, double Bu, double Cl, double Cu,
                    bool ntA, bool ntB, bool ntC) {
    double L[3] = {Al, Bl, Cl};
    double U[3] = {Au, Bu, Cu};
    bool F[3] = {ntA, ntB, ntC};
    static const int perm[6][3] = {{0,1,2},{0,2,1},{1,0,2},{1,2,0},{2,0,1},{2,1,0}};
    for (int p = 0; p < 6; ++p) {
        int a = perm[p][0], b = perm[p][1], c = perm[p][2];
        if (p75_nt(L[a], U[a], L[b], U[b], L[c], U[c], F[a], F[b], F[c])) return true;
    }
    if (MODE >= 1 && TAB_N > 0) {
        if (tab_ok(Al, Au, Bl, Bu, Cl, Cu)) return true;
    }
    return false;
}
// ntidx: index of the item that is the sieve piece R_1 (>= z_1), or -1.
// TAB3 (env TAB3=1, default off): also consult the table with the group A in the third ('c') slot.  The table
// is symmetric in a <-> b (checked at load time) and the certification is symmetric in the three factors, so
// the three slot choices for c are the three distinct orientations; the default code uses only c = C and c = B.
int TAB3 = 0;
// pred(A,B,C) || pred(A,C,B), evaluated with one pass over the six p75 role orders (they coincide).
inline bool pred2(double Al, double Au, double Bl, double Bu, double Cl, double Cu) {
    double L[3] = {Al, Bl, Cl};
    double U[3] = {Au, Bu, Cu};
    static const int perm[6][3] = {{0,1,2},{0,2,1},{1,0,2},{1,2,0},{2,0,1},{2,1,0}};
    for (int p = 0; p < 6; ++p) {
        if (p75(L[perm[p][0]], U[perm[p][0]], L[perm[p][1]], U[perm[p][1]], L[perm[p][2]], U[perm[p][2]])) return true;
    }
    if (MODE >= 1 && TAB_N > 0) {
        if (tab_ok(Al, Au, Bl, Bu, Cl, Cu)) return true;
        if (tab_ok(Al, Au, Cl, Cu, Bl, Bu)) return true;
        if (TAB3 && tab_ok(Bl, Bu, Cl, Cu, Al, Au)) return true;
    }
    return false;
}
inline bool pred_nt2(double Al, double Au, double Bl, double Bu, double Cl, double Cu,
                     bool ntA, bool ntB, bool ntC) {
    double L[3] = {Al, Bl, Cl};
    double U[3] = {Au, Bu, Cu};
    bool F[3] = {ntA, ntB, ntC};
    static const int perm[6][3] = {{0,1,2},{0,2,1},{1,0,2},{1,2,0},{2,0,1},{2,1,0}};
    for (int p = 0; p < 6; ++p) {
        int a = perm[p][0], b = perm[p][1], c = perm[p][2];
        if (p75_nt(L[a], U[a], L[b], U[b], L[c], U[c], F[a], F[b], F[c])) return true;
    }
    if (MODE >= 1 && TAB_N > 0) {
        if (tab_ok(Al, Au, Bl, Bu, Cl, Cu)) return true;
        if (tab_ok(Al, Au, Cl, Cu, Bl, Bu)) return true;
        if (TAB3 && tab_ok(Bl, Bu, Cl, Cu, Al, Au)) return true;
    }
    return false;
}
// Depth-first enumeration of the same groupings (item 0 in A; items 1..k-1 to A, B or C).  Each group's
// bounds are accumulated in increasing item order, exactly as in the base-3 loop, so every pred_nt call
// sees bit-identical arguments; only the order of the (side-effect free) calls differs.
static bool abc_nt_dfs(const double* fl, const double* fu, int k, int ntidx, int i,
                       double Al, double Au, double Bl, double Bu, double Cl, double Cu,
                       int cntB, int cntC, bool ntA, bool ntB, bool ntC) {
    if (i == k) {
        if (cntB == 0 || cntC == 0) return false;
        // This leaf stands for the two groupings (A,B,C) and (A,C,B) of the base-3 loop: the six p75 role
        // orders are the same for both, the table is consulted in both orientations.
        return pred_nt2(Al, Au, Bl, Bu, Cl, Cu, ntA, ntB, ntC);
    }
    if ((cntB == 0) + (cntC == 0) > k - i) return false;
    bool isnt = (i == ntidx);
    if (abc_nt_dfs(fl, fu, k, ntidx, i + 1, Al + fl[i], Au + fu[i], Bl, Bu, Cl, Cu, cntB, cntC, ntA || isnt, ntB, ntC)) return true;
    if (abc_nt_dfs(fl, fu, k, ntidx, i + 1, Al, Au, Bl + fl[i], Bu + fu[i], Cl, Cu, cntB + 1, cntC, ntA, ntB || isnt, ntC)) return true;
    if (cntB == 0 && cntC == 0) return false;   // canonical: the first item outside A goes to B
    return abc_nt_dfs(fl, fu, k, ntidx, i + 1, Al, Au, Bl, Bu, Cl + fl[i], Cu + fu[i], cntB, cntC + 1, ntA, ntB, ntC || isnt);
}
bool any_abc_arr_nt(const double* fl, const double* fu, int k, int ntidx) {
    if (k < 3) return false;
    // Bl, Bu, Cl, Cu start at 0.0 as in the loop (0.0 + x == x exactly).
    return abc_nt_dfs(fl, fu, k, ntidx, 1, fl[0], fu[0], 0.0, 0.0, 0.0, 0.0, 0, 0, ntidx == 0, false, false);
}
static bool abc_dfs(const double* fl, const double* fu, int k, int i,
                    double Al, double Au, double Bl, double Bu, double Cl, double Cu, int cntB, int cntC) {
    if (i == k) {
        if (cntB == 0 || cntC == 0) return false;
        return pred2(Al, Au, Bl, Bu, Cl, Cu);
    }
    if ((cntB == 0) + (cntC == 0) > k - i) return false;
    if (abc_dfs(fl, fu, k, i + 1, Al + fl[i], Au + fu[i], Bl, Bu, Cl, Cu, cntB, cntC)) return true;
    if (abc_dfs(fl, fu, k, i + 1, Al, Au, Bl + fl[i], Bu + fu[i], Cl, Cu, cntB + 1, cntC)) return true;
    if (cntB == 0 && cntC == 0) return false;   // canonical: the first item outside A goes to B
    return abc_dfs(fl, fu, k, i + 1, Al, Au, Bl, Bu, Cl + fl[i], Cu + fu[i], cntB, cntC + 1);
}
bool any_abc_arr(const double* fl, const double* fu, int k) {
    if (k < 3) return false;
    return abc_dfs(fl, fu, k, 1, fl[0], fu[0], 0.0, 0.0, 0.0, 0.0, 0, 0);
}

bool careful_rec(const double* al, const double* be, int n,
                 double sum_al, double sum_be, double rl, double ru) {
    double ql = std::max(0.0, 1.0 - sum_be - ru);
    double qu = 1.0 - sum_al - rl;
    if (qu < 0.0) return true;
    double fl[16], fu[16];
    for (int i = 0; i < n; ++i) { fl[i] = al[i]; fu[i] = be[i]; }
    fl[n] = rl; fu[n] = ru;
    fl[n + 1] = ql; fu[n + 1] = qu;
    if (R1NT ? any_abc_arr_nt(fl, fu, n + 2, n) : any_abc_arr(fl, fu, n + 2)) return true;
    if (ru - rl < HR1) return false;
    double rm = 0.5 * (rl + ru);
    fl[n] = rm; fu[n] = rm;
    fl[n + 1] = std::max(0.0, 1.0 - sum_be - rm);
    fu[n + 1] = 1.0 - sum_al - rm;
    if (fu[n + 1] >= 0.0 && !(R1NT ? any_abc_arr_nt(fl, fu, n + 2, n) : any_abc_arr(fl, fu, n + 2))) return false;
    return careful_rec(al, be, n, sum_al, sum_be, rl, rm) &&
           careful_rec(al, be, n, sum_al, sum_be, rm, ru);
}

bool check_factors(const double* al, const double* be, int n, double r1_max) {
    double sum_al = 0.0, sum_be = 0.0;
    for (int i = 0; i < n; ++i) { sum_al += al[i]; sum_be += be[i]; }

    if (1.0 - sum_al > 0.25 - EPS) {
        double vals[16];
        for (int i = 0; i < n; ++i) vals[i] = be[i];
        vals[n] = std::max(0.0, 0.75 - sum_al);
        if (!two_parts_arr(vals, n + 1)) {
            if (!USE_ZETA_CERT) return false;
            double z_min = ZLO ? 0.25 : std::max(0.25, 1.0 - sum_be);   // ZLO=1: every zeta length h >= 1/4 (R_i may take length)
            double z_max = 1.0 - sum_al;
            const double ZSTEP = 0.005;
            int nsteps = std::max(1, (int)std::ceil((z_max - z_min) / ZSTEP));
            double st = (z_max - z_min) / nsteps;
            for (int s = 0; s < nsteps; ++s) {
                double zl = z_min + s * st;
                double zu = z_min + (s + 1) * st;
                bool ok_step = false;
                int lim = 1 << n;
                for (int mask = 0; mask < lim; ++mask) {
                    double Ml = 0, Mu = 0, Nl = 0, Nu = 0;
                    for (int i = 0; i < n; ++i) {
                        if (mask & (1 << i)) { Ml += al[i]; Mu += be[i]; }
                        else { Nl += al[i]; Nu += be[i]; }
                    }
                    double Bl = std::max(0.0, 1.0 - zu - Nu), Bu = 1.0 - zl - Nl;
                    if (Bu < 0.5 - EPS && Nu < 0.25 + R_PARAM - EPS) { ok_step = true; break; }
                    if (certbox_zeta(zl, zu, Bl, Bu, Nl, Nu)) { ok_step = true; break; }
                }
                if (!ok_step) return false;
            }
        }
    }

    double ql = std::max(0.0, 1.0 - sum_be);
    double qu = 1.0 - sum_al;
    if (qu >= ql) {
        double fl[16], fu[16];
        for (int i = 0; i < n; ++i) { fl[i] = al[i]; fu[i] = be[i]; }
        fl[n] = ql; fu[n] = qu;
        if (any_abc_arr(fl, fu, n + 1)) return true;
        if (sum_be < 0.75 - EPS) {
            double rmax = std::min(r1_max, 1.0 - sum_al);
            if (careful_rec(al, be, n, sum_al, sum_be, 0.0, rmax)) return true;
        }
        return false;
    }
    return true;
}

// ---- PCD (prime-cofactor direct certification; env PCD=1, default off) -----------------------------
// S(A_{p1..pn}, w) with sieve level w >= x^{lev_l} and cofactor exponent in [1-sum(be), 1-sum(al)] < 3*lev_l:
// the cofactor (restricted to >= w, see R050_VERIFICATION_KO.md appendix A, step 0) is a prime q >= w or a
// product q1 q2 with w <= q1 <= q2.  Hence the sum equals #{p1..pn q in A} + #{p1..pn q1 q2 in A}, two sums
// over prime polynomials only (no zeta factor, nothing decomposed, as P_i in [J] Lemma 7.1).  Each is
// certified by an (A,B,C) grouping of the prime polynomials (Prop 6.1(i)/(ii) or the GM table); the length
// box of the cofactor primes is cut into pieces of width PCD_W (the sum constraint is dropped: conservative).
int PCD = 0; double PCD_W = 0.004; int PCD_MAXITEMS = 7;
bool pcd_cert(const double* al, const double* be, int n, double lev_l) {
    if (!PCD || lev_l <= EPS) return false;
    double sal = 0.0, sbe = 0.0;
    for (int i = 0; i < n; ++i) { sal += al[i]; sbe += be[i]; }
    double cl = std::max(0.0, 1.0 - sbe), cu = 1.0 - sal;
    if (cu < lev_l) return true;                      // cofactor < w: empty after the step-0 restriction
    if (cu >= 3.0 * lev_l - EPS) return false;        // a cofactor with >= 3 prime factors is possible
    if (n + 1 > PCD_MAXITEMS) return false;
    double fl[16], fu[16];
    for (int i = 0; i < n; ++i) { fl[i] = al[i]; fu[i] = be[i]; }
    // prime cofactor q in [max(lev_l, cl), cu]
    {
        double lo = std::max(lev_l, cl), hi = cu;
        int ns = std::max(1, (int)std::ceil((hi - lo) / PCD_W));
        double st = (hi - lo) / ns;
        for (int k = 0; k < ns; ++k) {
            fl[n] = lo + k * st; fu[n] = lo + (k + 1) * st;
            if (!any_abc_arr(fl, fu, n + 1)) return false;
        }
    }
    // composite cofactor q1 q2, lev_l <= q1 <= q2, q1 + q2 in [cl, cu]
    double q1lo = lev_l, q1hi = 0.5 * cu;
    if (q1hi >= q1lo) {
        if (n + 2 > PCD_MAXITEMS) return false;
        int ns = std::max(1, (int)std::ceil((q1hi - q1lo) / PCD_W));
        double st = (q1hi - q1lo) / ns;
        for (int k = 0; k < ns; ++k) {
            double a = q1lo + k * st, b = q1lo + (k + 1) * st;
            double q2l = std::max(a, cl - b), q2u = cu - a;
            if (q2u < q2l) continue;
            fl[n] = a; fu[n] = b; fl[n + 1] = q2l; fu[n + 1] = q2u;
            if (!any_abc_arr(fl, fu, n + 2)) return false;
        }
    }
    return true;
}

// Composite part only: #{p1..pn q1 q2 in A}, lev_l <= q1 <= q2 (needs cofactor < 3*lev_l to be the whole
// composite part).  Used where the prime part is handled separately (role reversal).
bool pcd_comp_only(const double* al, const double* be, int n, double lev_l) {
    if (!PCD || lev_l <= EPS) return false;
    double sal = 0.0, sbe = 0.0;
    for (int i = 0; i < n; ++i) { sal += al[i]; sbe += be[i]; }
    double cl = std::max(0.0, 1.0 - sbe), cu = 1.0 - sal;
    if (cu >= 3.0 * lev_l - EPS) return false;
    double q1lo = lev_l, q1hi = 0.5 * cu;
    if (q1hi < q1lo) return true;                     // no composite cofactor possible
    if (n + 2 > PCD_MAXITEMS) return false;
    double fl[16], fu[16];
    for (int i = 0; i < n; ++i) { fl[i] = al[i]; fu[i] = be[i]; }
    int ns = std::max(1, (int)std::ceil((q1hi - q1lo) / PCD_W));
    double st = (q1hi - q1lo) / ns;
    for (int k = 0; k < ns; ++k) {
        double a = q1lo + k * st, b = q1lo + (k + 1) * st;
        double q2l = std::max(a, cl - b), q2u = cu - a;
        if (q2u < q2l) continue;
        fl[n] = a; fu[n] = b; fl[n + 1] = q2l; fu[n + 1] = q2u;
        if (!any_abc_arr(fl, fu, n + 2)) return false;
    }
    return true;
}

// RR3C3 helpers (3 <= u < 4, where the cofactor is q, q1 q2 or q1 q2 q3).
// Two-prime part only, any cofactor size: #{p1..pn q1 q2 in A}, lev_l <= q1 <= q2.  Same pieces as pcd_comp_only.
bool pcd_comp2_part(const double* al, const double* be, int n, double lev_l) {
    if (!PCD || lev_l <= EPS) return false;
    double sal = 0.0, sbe = 0.0;
    for (int i = 0; i < n; ++i) { sal += al[i]; sbe += be[i]; }
    double cl = std::max(0.0, 1.0 - sbe), cu = 1.0 - sal;
    double q1lo = lev_l, q1hi = 0.5 * cu;
    if (q1hi < q1lo) return true;
    if (n + 2 > PCD_MAXITEMS) return false;
    double fl[16], fu[16];
    for (int i = 0; i < n; ++i) { fl[i] = al[i]; fu[i] = be[i]; }
    int ns = std::max(1, (int)std::ceil((q1hi - q1lo) / PCD_W));
    double st = (q1hi - q1lo) / ns;
    for (int k = 0; k < ns; ++k) {
        double a = q1lo + k * st, b = q1lo + (k + 1) * st;
        double q2l = std::max(a, cl - b), q2u = cu - a;
        if (q2u < q2l) continue;
        fl[n] = a; fu[n] = b; fl[n + 1] = q2l; fu[n + 1] = q2u;
        if (!any_abc_arr(fl, fu, n + 2)) return false;
    }
    return true;
}
// Three-prime part: #{p1..pn q1 q2 q3 in A}, lev_l <= q1 <= q2 <= q3, q1+q2+q3 in [cl, cu].  q1 and q2 are cut
// into pieces of width <= PCD_W; q3 gets the range left by the sum constraint (and q3 >= q2).
bool pcd_comp3_part(const double* al, const double* be, int n, double lev_l) {
    if (!PCD || lev_l <= EPS) return false;
    double sal = 0.0, sbe = 0.0;
    for (int i = 0; i < n; ++i) { sal += al[i]; sbe += be[i]; }
    double cl = std::max(0.0, 1.0 - sbe), cu = 1.0 - sal;
    double q1lo = lev_l, q1hi = cu / 3.0;
    if (q1hi < q1lo) return true;                     // no three-prime cofactor possible
    if (n + 3 > PCD_MAXITEMS) return false;
    double fl[16], fu[16];
    for (int i = 0; i < n; ++i) { fl[i] = al[i]; fu[i] = be[i]; }
    int ns1 = std::max(1, (int)std::ceil((q1hi - q1lo) / PCD_W));
    double st1 = (q1hi - q1lo) / ns1;
    for (int k1 = 0; k1 < ns1; ++k1) {
        double a1 = q1lo + k1 * st1, b1 = q1lo + (k1 + 1) * st1;
        double q2lo = a1, q2hi = 0.5 * (cu - a1);
        if (q2hi < q2lo) continue;
        int ns2 = std::max(1, (int)std::ceil((q2hi - q2lo) / PCD_W));
        double st2 = (q2hi - q2lo) / ns2;
        for (int k2 = 0; k2 < ns2; ++k2) {
            double a2 = q2lo + k2 * st2, b2 = q2lo + (k2 + 1) * st2;
            double q3l = std::max(a2, cl - b1 - b2), q3u = cu - a1 - a2;
            if (q3u < q3l) continue;
            fl[n] = a1; fu[n] = b1; fl[n + 1] = a2; fu[n + 1] = b2; fl[n + 2] = q3l; fu[n + 2] = q3u;
            if (!any_abc_arr(fl, fu, n + 3)) return false;
        }
    }
    return true;
}

bool hb_zeta_case_single(const double* al, const double* be, int n, int idx) {
    double other_al[16], other_be[16];
    int m = 0;
    double sum_other_al = 0.0;
    for (int i = 0; i < n; ++i) {
        if (i == idx) continue;
        other_al[m] = al[i];
        other_be[m] = be[i];
        sum_other_al += al[i];
        m++;
    }
    const double HB_STEP = G_HB_STEP;
    int nsteps = std::max(1, (int)std::ceil((be[idx] - 0.25) / HB_STEP));
    double st = (be[idx] - 0.25) / nsteps;
    int lim = 1 << m;

    for (int s = 0; s < nsteps; ++s) {
        double zl = 0.25 + s * st;
        double zu = 0.25 + (s + 1) * st;
        double p1p_u = std::max(0.0, be[idx] - zl);
        double q_u = std::max(0.0, 1.0 - std::max(al[idx], zl) - sum_other_al);

        bool ok = false;
        for (int mask = 0; mask < lim; ++mask) {
            double Ml = 0, Mu = 0, Nl = 0, Nu = 0;
            for (int i = 0; i < m; ++i) {
                if (mask & (1 << i)) { Ml += other_al[i]; Mu += other_be[i]; }
                else { Nl += other_al[i]; Nu += other_be[i]; }
            }
            if (1.0 - zl - Nl < 0.5 - EPS && Nu < 0.25 + R_PARAM - EPS) { ok = true; break; }
            if (Mu < 0.5 - EPS && 1.0 - zl - Ml < 0.25 + R_PARAM - EPS) { ok = true; break; }
            if (Mu + p1p_u < 0.5 - EPS && Nu + q_u < 0.25 + R_PARAM - EPS) { ok = true; break; }
            if (Mu + q_u < 0.5 - EPS && Nu + p1p_u < 0.25 + R_PARAM - EPS) { ok = true; break; }
        }
        if (!ok && USE_ZETA_CERT) {
            for (int mask = 0; mask < lim; ++mask) {
                double Ml = 0, Mu = 0, Nl = 0, Nu = 0;
                for (int i = 0; i < m; ++i) {
                    if (mask & (1 << i)) { Ml += other_al[i]; Mu += other_be[i]; }
                    else { Nl += other_al[i]; Nu += other_be[i]; }
                }
                double Bl1 = std::max(0.0, 1.0 - zu - Nu), Bu1 = std::max(0.0, 1.0 - zl - Nl);
                if (certbox_zeta(zl, zu, Bl1, Bu1, Nl, Nu)) { ok = true; break; }
                double Cl2 = std::max(0.0, 1.0 - zu - Mu), Cu2 = std::max(0.0, 1.0 - zl - Ml);
                if (certbox_zeta(zl, zu, Ml, Mu, Cl2, Cu2)) { ok = true; break; }
            }
        }
        if (!ok) return false;
    }
    return true;
}

bool hb_single_factor(const double* al, const double* be, int n, int idx, double r1_max) {
    if (al[idx] <= 0.25 + EPS) return false;
    if (!hb_zeta_case_single(al, be, n, idx)) return false;

    const double HB_STEP = G_HB_STEP;
    double q1_min = 0.5 * al[idx];
    double q1_max = std::min(be[idx], std::max(0.25, (2.0 / 3.0) * be[idx]));
    int nsteps = std::max(1, (int)std::ceil((q1_max - q1_min) / HB_STEP));
    double st = (q1_max - q1_min) / nsteps;
    auto test_s = [&](int s) -> bool {
        double q1l = q1_min + s * st;
        double q1u = q1_min + (s + 1) * st;
        double q2l = std::max(0.0, al[idx] - q1u);
        double q2u = std::min(q1u, be[idx] - q1l);
        if (q2u < q2l) return true;
        double nal[16], nbe[16];
        int nn = 0;
        nal[nn] = q1l; nbe[nn] = q1u; nn++;
        if (q2u > EPS) { nal[nn] = q2l; nbe[nn] = q2u; nn++; }
        for (int i = 0; i < n; ++i) {
            if (i == idx) continue;
            nal[nn] = al[i]; nbe[nn] = be[i]; nn++;
        }
        return check_factors(nal, nbe, nn, r1_max);
    };
    if (!test_s(nsteps / 2)) return false;
    if (nsteps > 1 && !test_s(0)) return false;
    if (nsteps > 2 && !test_s(nsteps - 1)) return false;
    for (int s = 1; s < nsteps - 1; ++s) {
        if (s == nsteps / 2) continue;
        if (!test_s(s)) return false;
    }
    return true;
}

bool hb_joint_factor(const double* al, const double* be, int n, double r1_max) {
    if (n < 2 || al[0] <= 0.25 + EPS || al[1] <= 0.25 + EPS) return false;
    const double JSTEP = G_JSTEP;
    double q1_min = 0.5 * al[0], q1_max = std::min(be[0], std::max(0.25, (2.0 / 3.0) * be[0]));
    double q2_min = 0.5 * al[1], q2_max = std::min(be[1], std::max(0.25, (2.0 / 3.0) * be[1]));
    int n1 = std::max(1, (int)std::ceil((q1_max - q1_min) / JSTEP));
    int n2 = std::max(1, (int)std::ceil((q2_max - q2_min) / JSTEP));
    double st1 = (q1_max - q1_min) / n1;
    double st2 = (q2_max - q2_min) / n2;

    {
        int nz1 = std::max(1, (int)std::ceil((be[0] - 0.25) / JSTEP));
        double stz1 = (be[0] - 0.25) / nz1;
        auto check2 = [&](int s2, int sz) -> bool {
            double q21l = q2_min + s2 * st2, q21u = q2_min + (s2 + 1) * st2;
            double q22l = std::max(0.0, al[1] - q21u), q22u = std::min(q21u, be[1] - q21l);
            if (q22u < q22l) return true;
            double zl = 0.25 + sz * stz1;
            double p1p_u = std::max(0.0, be[0] - zl);
            double nal[16], nbe[16]; int nn = 0;
            nal[nn] = q21l; nbe[nn] = q21u; nn++;
            if (q22u > EPS) { nal[nn] = q22l; nbe[nn] = q22u; nn++; }
            for (int i = 2; i < n; ++i) { nal[nn] = al[i]; nbe[nn] = be[i]; nn++; }
            double sum_oth_al = 0.0; for (int i = 0; i < nn; ++i) sum_oth_al += nal[i];
            double q_u = std::max(0.0, 1.0 - std::max(al[0], zl) - sum_oth_al);
            int lim = 1 << nn;
            for (int mask = 0; mask < lim; ++mask) {
                double Ml = 0, Mu = 0, Nl = 0, Nu = 0;
                for (int i = 0; i < nn; ++i) {
                    if (mask & (1 << i)) { Ml += nal[i]; Mu += nbe[i]; }
                    else { Nl += nal[i]; Nu += nbe[i]; }
                }
                if (1.0 - zl - Nl < 0.5 - EPS && Nu < 0.25 + R_PARAM - EPS) return true;
                if (Mu < 0.5 - EPS && 1.0 - zl - Ml < 0.25 + R_PARAM - EPS) return true;
                if (Mu + p1p_u < 0.5 - EPS && Nu + q_u < 0.25 + R_PARAM - EPS) return true;
                if (Mu + q_u < 0.5 - EPS && Nu + p1p_u < 0.25 + R_PARAM - EPS) return true;
            }
            if (USE_ZETA_CERT) {
                double zu = 0.25 + (sz + 1) * stz1;
                for (int mask = 0; mask < lim; ++mask) {
                    double Ml = 0, Mu = 0, Nl = 0, Nu = 0;
                    for (int i = 0; i < nn; ++i) {
                        if (mask & (1 << i)) { Ml += nal[i]; Mu += nbe[i]; }
                        else { Nl += nal[i]; Nu += nbe[i]; }
                    }
                    double Bl1 = std::max(0.0, 1.0 - zu - Nu), Bu1 = std::max(0.0, 1.0 - zl - Nl);
                    if (certbox_zeta(zl, zu, Bl1, Bu1, Nl, Nu)) return true;
                    double Cl2 = std::max(0.0, 1.0 - zu - Mu), Cu2 = std::max(0.0, 1.0 - zl - Ml);
                    if (certbox_zeta(zl, zu, Ml, Mu, Cl2, Cu2)) return true;
                }
            }
            return false;
        };
        if (!check2(n2 / 2, 0)) return false;
        for (int s2 = 0; s2 < n2; ++s2)
            for (int sz = 0; sz < nz1; ++sz)
                if (!check2(s2, sz)) return false;
    }
    {
        int nz2 = std::max(1, (int)std::ceil((be[1] - 0.25) / JSTEP));
        double stz2 = (be[1] - 0.25) / nz2;
        auto check3 = [&](int s1, int sz) -> bool {
            double q11l = q1_min + s1 * st1, q11u = q1_min + (s1 + 1) * st1;
            double q12l = std::max(0.0, al[0] - q11u), q12u = std::min(q11u, be[0] - q11l);
            if (q12u < q12l) return true;
            double zl = 0.25 + sz * stz2;
            double p2p_u = std::max(0.0, be[1] - zl);
            double nal[16], nbe[16]; int nn = 0;
            nal[nn] = q11l; nbe[nn] = q11u; nn++;
            if (q12u > EPS) { nal[nn] = q12l; nbe[nn] = q12u; nn++; }
            for (int i = 2; i < n; ++i) { nal[nn] = al[i]; nbe[nn] = be[i]; nn++; }
            double sum_oth_al = 0.0; for (int i = 0; i < nn; ++i) sum_oth_al += nal[i];
            double q_u = std::max(0.0, 1.0 - std::max(al[1], zl) - sum_oth_al);
            int lim = 1 << nn;
            for (int mask = 0; mask < lim; ++mask) {
                double Ml = 0, Mu = 0, Nl = 0, Nu = 0;
                for (int i = 0; i < nn; ++i) {
                    if (mask & (1 << i)) { Ml += nal[i]; Mu += nbe[i]; }
                    else { Nl += nal[i]; Nu += nbe[i]; }
                }
                if (1.0 - zl - Nl < 0.5 - EPS && Nu < 0.25 + R_PARAM - EPS) return true;
                if (Mu < 0.5 - EPS && 1.0 - zl - Ml < 0.25 + R_PARAM - EPS) return true;
                if (Mu + p2p_u < 0.5 - EPS && Nu + q_u < 0.25 + R_PARAM - EPS) return true;
                if (Mu + q_u < 0.5 - EPS && Nu + p2p_u < 0.25 + R_PARAM - EPS) return true;
            }
            if (USE_ZETA_CERT) {
                double zu = 0.25 + (sz + 1) * stz2;
                for (int mask = 0; mask < lim; ++mask) {
                    double Ml = 0, Mu = 0, Nl = 0, Nu = 0;
                    for (int i = 0; i < nn; ++i) {
                        if (mask & (1 << i)) { Ml += nal[i]; Mu += nbe[i]; }
                        else { Nl += nal[i]; Nu += nbe[i]; }
                    }
                    double Bl1 = std::max(0.0, 1.0 - zu - Nu), Bu1 = std::max(0.0, 1.0 - zl - Nl);
                    if (certbox_zeta(zl, zu, Bl1, Bu1, Nl, Nu)) return true;
                    double Cl2 = std::max(0.0, 1.0 - zu - Mu), Cu2 = std::max(0.0, 1.0 - zl - Ml);
                    if (certbox_zeta(zl, zu, Ml, Mu, Cl2, Cu2)) return true;
                }
            }
            return false;
        };
        if (!check3(n1 / 2, 0)) return false;
        for (int s1 = 0; s1 < n1; ++s1)
            for (int sz = 0; sz < nz2; ++sz)
                if (!check3(s1, sz)) return false;
    }
    {
        auto check4 = [&](int s1, int s2) -> bool {
            double q11l = q1_min + s1 * st1, q11u = q1_min + (s1 + 1) * st1;
            double q12l = std::max(0.0, al[0] - q11u), q12u = std::min(q11u, be[0] - q11l);
            if (q12u < q12l) return true;
            double q21l = q2_min + s2 * st2, q21u = q2_min + (s2 + 1) * st2;
            double q22l = std::max(0.0, al[1] - q21u), q22u = std::min(q21u, be[1] - q21l);
            if (q22u < q22l) return true;
            double nal[16], nbe[16]; int nn = 0;
            nal[nn] = q11l; nbe[nn] = q11u; nn++;
            if (q12u > EPS) { nal[nn] = q12l; nbe[nn] = q12u; nn++; }
            nal[nn] = q21l; nbe[nn] = q21u; nn++;
            if (q22u > EPS) { nal[nn] = q22l; nbe[nn] = q22u; nn++; }
            for (int i = 2; i < n; ++i) { nal[nn] = al[i]; nbe[nn] = be[i]; nn++; }
            return check_factors(nal, nbe, nn, r1_max);
        };
        if (!check4(n1 / 2, n2 / 2)) return false;
        if (!check4(0, 0)) return false;
        for (int s1 = 0; s1 < n1; ++s1)
            for (int s2 = 0; s2 < n2; ++s2)
                if (!check4(s1, s2)) return false;
    }
    return true;
}

bool direct_hb_with_rmax(const double* al, const double* be, int n, double r1_max) {
    double z = maxz_b(be, n);
    if (z >= r1_max) return true;
    if (check_factors(al, be, n, r1_max)) return true;
    if (!USE_HB) return false;
    if (hb_single_factor(al, be, n, 0, r1_max)) return true;
    if (USE_HB2 && n >= 2 && hb_single_factor(al, be, n, 1, r1_max)) return true;
    if (USE_HB2 && n >= 3 && hb_single_factor(al, be, n, 2, r1_max)) return true;
    if (USE_HB2 && n >= 2 && n <= 4 && hb_joint_factor(al, be, n, r1_max)) return true;
    return false;
}

bool direct_hb(const double* al, const double* be, int n) {
    return direct_hb_with_rmax(al, be, n, be[n - 1]);
}

bool direct_hb_unordered(const double* al, const double* be, int n, double r1_max) {
    int idx[16];
    for (int i = 0; i < n; ++i) idx[i] = i;
    std::sort(idx, idx + n, [&](int a, int b) {
        return (al[a] + be[a]) > (al[b] + be[b]);
    });
    double sal[16], sbe[16];
    for (int i = 0; i < n; ++i) {
        sal[i] = al[idx[i]];
        sbe[i] = be[idx[i]];
    }
    return direct_hb_with_rmax(sal, sbe, n, r1_max);
}

inline bool inB1(double x, double y) {
    return (x > y + EPS) &&
           (y > 0.25 + EPS) &&
           (x + y < 0.5 + R_PARAM - EPS) &&
           (x + 0.7 * y > 0.5 - R_PARAM + EPS) &&
           (x - 3.0 * y > -8.0 * R_PARAM + EPS) &&
           (x + y > 1.0 - 8.0 * R_PARAM + EPS);
}

inline bool boxB1B2(double al0, double be0, double al1, double be1) {
    double xs[4] = {al0, al0, be0, be0};
    double ys[4] = {al1, be1, al1, be1};
    bool ok1 = true, ok2 = true;
    for (int k = 0; k < 4; ++k) {
        if (!inB1(xs[k], ys[k])) ok1 = false;
        if (!inB1(1.0 - xs[k] - ys[k], ys[k])) ok2 = false;
    }
    return ok1 || ok2;
}

inline double om_u(double u) {
    if (u < 1.0) return 0.0;
    if (u <= 2.0) return 1.0 / u;
    if (u <= 3.0) return (1.0 + std::log(u - 1.0)) / u;
    return 0.565;
}

inline double om_sup(double ul, double uu) {
    if (uu < 1.0) return 0.0;
    if (ul < 1.0) ul = 1.0;
    double m = std::max(om_u(ul), om_u(uu));
    const double u_star = 2.7632228343518967;
    if (ul <= u_star && u_star <= uu) m = std::max(m, om_u(u_star));
    if (ul <= 2.0 && 2.0 <= uu) m = std::max(m, 0.5);
    if (ul <= 3.0 && 3.0 <= uu) m = std::max(m, (1.0 + std::log(2.0)) / 3.0);
    if (uu > 3.0) m = std::max(m, 0.565);
    return m * (1.0 + 1e-12);
}

double exact_ordered_meas(const double* al, const double* be, int n) {
    bool separated = true;
    for (int i = 0; i < n - 1; ++i) {
        if (be[i + 1] > al[i] + 1e-15) { separated = false; break; }
    }
    if (separated || !USE_EXACT_ORD) {
        double meas = 1.0;
        for (int i = 0; i < n - 1; ++i) meas *= std::log(be[i] / al[i]);
        meas *= (1.0 / al[n - 1] - 1.0 / be[n - 1]);
        return meas;
    }

    double pts[32];
    int npts = 0;
    for (int i = 0; i < n; ++i) {
        pts[npts++] = al[i];
        pts[npts++] = be[i];
    }
    std::sort(pts, pts + npts);
    int m = 0;
    for (int i = 0; i < npts; ++i) {
        if (m == 0 || pts[i] > pts[m - 1] + 1e-15) pts[m++] = pts[i];
    }
    int K = m - 1;
    if (K <= 0) return 0.0;

    double dp[16] = {0};
    dp[0] = 1.0;
    for (int k = K - 1; k >= 0; --k) {
        double u = pts[k], v = pts[k + 1];
        double L = std::log(v / u);
        double ndp[16] = {0};
        for (int i = 0; i <= n; ++i) {
            if (dp[i] == 0.0) continue;
            ndp[i] += dp[i];
            double fact_prod = 1.0;
            for (int j = i + 1; j <= n; ++j) {
                int var_idx = j - 1;
                if (al[var_idx] > u + 1e-15 || be[var_idx] < v - 1e-15) break;
                int c = j - i;
                if (j < n) {
                    fact_prod *= L / c;
                    ndp[j] += dp[i] * fact_prod;
                } else {
                    // FIX (audit): exact value is (1/v) * int_0^L e^s s^{c-1}/(c-1)! ds
                    //   = (1/v) * sum_{t>=c} C(t-1,c-1) L^t / t!.
                    // The original code summed L^t/t! (coefficient 1), which underestimates
                    // the measure whenever c >= 2 (checked against nested quadrature).
                    double term = 1.0;
                    for (int t = 1; t <= c; ++t) term *= L / t;   // t = c term: L^c / c!
                    double sum_tail = term;
                    for (int t = c; t < c + 400; ++t) {
                        term *= ((double)t / (double)(t - c + 1)) * (L / (double)(t + 1));
                        sum_tail += term;
                        if (term < 1e-17 * sum_tail) break;
                    }
                    sum_tail *= (1.0 + 1e-12);
                    ndp[n] += dp[i] * (sum_tail / v);
                }
            }
        }
        for (int i = 0; i <= n; ++i) dp[i] = ndp[i];
    }
    return dp[n];
}

// omega_3(u) = (1/u) int_2^{u-1} log(t-1)/t dt (3 <= u <= 4): the part of the Buchstab function omega(u) from
// numbers with exactly three prime factors (omega = omega_1 + omega_2 + omega_3 on [3,4) with omega_1 = 1/u,
// omega_2 = log(u-1)/u).  It increases on [3,4] (d/du [g/u] = (u g' - g)/u^2 with g' = log(u-2)/(u-1) >= g/u there),
// so omega3_sup(uu) bounds omega_3 on any range with u <= uu.  Composite Simpson with 256 panels (error far below
// the 1e-9 safety factor; the integrand is smooth and bounded on [2,3]).
inline double omega3_sup(double uu) {
    if (uu <= 3.0) return 0.0;
    if (uu > 4.0) uu = 4.0;
    const int P = 256;
    double a = 2.0, b = uu - 1.0, h = (b - a) / P, sum = 0.0;
    for (int i = 0; i <= P; ++i) {
        double t = a + i * h;
        double f = std::log(t - 1.0 > 0.0 ? t - 1.0 : 1e-300) / t;
        if (i == 0) f = 0.0;                     // log(1) = 0 at t = 2
        sum += f * ((i == 0 || i == P) ? 1.0 : (i % 2 ? 4.0 : 2.0));
    }
    double g = sum * h / 3.0;
    return std::max(0.0, g) / uu * (1.0 + 1e-9) + 1e-15;
}

// RRMEAS=K (K >= 1; default 0 = previous bounds): tighter measure bounds inside role reversals, computed on K^n
// sub-boxes.  A level-n term with cofactor exponent s = 1 - sum(al) has density dal/(al_1...al_{n-1} al_n^2) * w,
// where w = al_n/s for the prime-cofactor part and w = omega(u) - 1/u (u = s/al_n) for the composite part.  The
// term is restricted to s >= al_n (cofactor >= p_n), so al_n/s <= 1 there.  On each sub-box we bound
//   prime part (kind 0):      w <= min(1, be_n/s_l)
//   composite, 2 <= u < 3 (1): w = log(u-1)/u <= log(uu-1)/uu  (increasing on [2,3]); 0 if uu <= 2
//   composite, any u (2):     w <= sup omega - 1/uu (0 if uu <= 2)
// and multiply by be_I of the sub-box when I >= 0 (the reversed variable's exponent kappa <= be_I).
int RRMEAS = 0;
double rr_meas(const double* al, const double* be, int n, int I, int kind, int K) {
    double total = 0.0;
    int cnt = 1;
    for (int i = 0; i < n; ++i) cnt *= K;
    double sal[16], sbe[16];
    for (int c = 0; c < cnt; ++c) {
        int t = c;
        for (int i = 0; i < n; ++i) {
            int q = t % K; t /= K;
            double w = (be[i] - al[i]) / K;
            sal[i] = al[i] + q * w;
            sbe[i] = (q == K - 1) ? be[i] : al[i] + (q + 1) * w;
        }
        double sum_al = 0.0, sum_be = 0.0;
        for (int i = 0; i < n; ++i) { sum_al += sal[i]; sum_be += sbe[i]; }
        double s_l = 1.0 - sum_be, s_u = 1.0 - sum_al;
        if (s_u < sal[n - 1] - 1e-15) continue;            // cofactor < p_n everywhere: empty
        double w;
        if (kind == 0) {
            w = (s_l > 1e-12) ? std::min(1.0, sbe[n - 1] / s_l) : 1.0;
        } else {
            double uu = s_u / sal[n - 1];
            if (uu <= 2.0) continue;
            if (kind == 1) {
                if (uu > 3.0) uu = 3.0;   // callers use kind 1 only when u < 3 on the whole box
                w = std::log(uu - 1.0) / uu;
            } else if (kind == 3) {
                if (uu > 4.0) uu = 4.0;   // two-prime cofactor part; callers use kind 3 only when u < 4 on the box
                w = std::log(uu - 1.0) / uu;
            } else if (kind == 4) {
                if (uu <= 3.0) continue;  // three-prime cofactor part (empty for u <= 3); callers: u < 4
                if (uu > 4.0) uu = 4.0;
                w = omega3_sup(uu);
            } else {
                double ul = std::max(2.0, std::max(0.0, s_l) / sbe[n - 1]);
                w = (uu <= 3.0) ? std::log(uu - 1.0) / uu : std::max(0.0, om_sup(ul, uu) - 1.0 / uu);
            }
        }
        if (w <= 0.0) continue;
        double m = exact_ordered_meas(sal, sbe, n);
        if (m <= 0.0) continue;
        total += m * w * (I >= 0 ? sbe[I] : 1.0);
    }
    return total * (1.0 + 1e-12);
}

double loss_by_n_thread[64][10];
#include <array>
std::vector<std::array<double,10>> diag_rec[64];
thread_local double tl_fp3l=0, tl_fp3u=0, tl_fu3=0; thread_local int tl_fkind=0;
thread_local double tl_rr3c_acc = 0.0;   // BREAKDOWN bookkeeping only (composite part of RR3C losses)
int BREAKDOWN = 0;
int DIAG_ON = 0;
int NTHREADS = 4;

// DISCK=K (K >= 2; default 0 = one box): the discarded term's density is omega(u) dal/(al_1...al_{n-1} al_n^2),
// u = (1 - sum al)/al_n, and omega(u) = 0 for u < 1 (the term is restricted to cofactor >= p_n).  With DISCK the bound
// sup(omega) * measure is taken on each of K^n sub-boxes (only when K^n <= 4096) and summed; never larger than the
// one-box bound, which is also computed and the smaller value returned.
int DISCK = 0;
double discard_box(const double* al, const double* be, int n) {
    double sum_al = 0.0, sum_be = 0.0;
    for (int i = 0; i < n; ++i) { sum_al += al[i]; sum_be += be[i]; }
    double ul = (1.0 - sum_be) / be[n - 1];
    double uu = (1.0 - sum_al) / al[n - 1];
    if (uu < 1.0) return 0.0;
    double meas = exact_ordered_meas(al, be, n);
    double one = om_sup(ul, uu) * meas;
    if (DISCK < 2 || one <= 0.0) return one;
    int K = DISCK, cnt = 1;
    for (int i = 0; i < n; ++i) { cnt *= K; if (cnt > 4096) return one; }
    double sal[16], sbe[16], total = 0.0;
    for (int c = 0; c < cnt; ++c) {
        int t = c;
        for (int i = 0; i < n; ++i) {
            int q = t % K; t /= K;
            double w = (be[i] - al[i]) / K;
            sal[i] = al[i] + q * w;
            sbe[i] = (q == K - 1) ? be[i] : al[i] + (q + 1) * w;
        }
        double sa = 0.0, sb = 0.0;
        for (int i = 0; i < n; ++i) { sa += sal[i]; sb += sbe[i]; }
        double uus = (1.0 - sa) / sal[n - 1];
        if (uus < 1.0) continue;
        double uls = (1.0 - sb) / sbe[n - 1];
        double m = exact_ordered_meas(sal, sbe, n);
        if (m > 0.0) total += om_sup(uls, uus) * m;
    }
    total *= (1.0 + 1e-12);
    return std::min(one, total);
}

struct P3Slice { double l, u, z; };

// ---- z-search (audit extension) -------------------------------------------------
// Largest z (found by bisection) such that S(A_{p1..pn}, z) is certified by the same
// direct machinery used for S(A_{p1..pn}, p_n) ([J] Sec. 7.2 with R_i <= z instead of
// R_i <= p_n; check is monotone in z).  Returns -1 if even ZS_MIN fails.
int ZSEARCH = 0; double ZS_MIN = 0.004; int ZS_ITERS = 8;
int RRZS = 0;
int RR3 = 1;   // env RR3=0 disables the 3D role reversal in collect_p3_slices_rr3 (diagnostic; default on)
int RR4CHK = 0; // env RR4CHK=1: require 2 al_I > be_I for the reversed variable in role_reversal_4d (audit check)
int RR3C3 = 0; // env RR3C3=1 (with RR3C=1): role reversal also for 3 <= u3 < 4 (cofactor q, q1q2 or q1q2q3)
int RR3C = 0;  // env RR3C=1: 3D role reversal also for 2 <= u3 < 3 (prime and composite cofactor parts separately)
double zsearch(const double* al, const double* be, int n, bool ordered, double zmax) {
    auto cert = [&](double z) -> bool {
        return ordered ? direct_hb_with_rmax(al, be, n, z) : direct_hb_unordered(al, be, n, z);
    };
    if (ZS_MIN >= zmax) return -1.0;
    if (!cert(ZS_MIN)) return -1.0;
    double lo = ZS_MIN, hi = zmax;
    for (int it = 0; it < ZS_ITERS; ++it) {
        double mid = 0.5 * (lo + hi);
        if (cert(mid)) lo = mid; else hi = mid;
    }
    return lo;
}

// ZRAISE=1: raise a valid sieve level z0 (Lemma 7.1 or direct certification) to a larger level <= zmax that is
// certified directly.  Every returned value is either z0 or a level where the direct check succeeded, so this is
// valid whether or not the check is monotone in z (monotonicity only affects how good the result is).
int ZRAISE = 0;
// RRH (default 0.02): floor of the Buchstab step inside role reversals; RRD (default 2): bisection depth of the
// reversed variable's range; RRD5 (default 1): depth of the p5 slices in rr3_p4_rec.  Finer values only refine
// the same bounds (every piece is an exact partition or a monotone re-check).
double RRH = 0.02; int RRD = 2; int RRD5 = 1;
int RR3C2 = 0;  // env RR3C2=1: two-step Buchstab refinement (rr_gen2_rec) in the composite role reversal
int RRGEN = 0;  // env RRGEN=1: use rr_gen2_rec (m = 3) in place of rr3_p4_rec (consistency test; must agree)
double zraise(const double* al, const double* be, int n, bool ordered, double z0, double zmax) {
    if (!ZRAISE || z0 <= 0.0 || zmax <= z0 + 1e-6) return z0;
    auto cert = [&](double z) -> bool {
        return ordered ? direct_hb_with_rmax(al, be, n, z) : direct_hb_unordered(al, be, n, z);
    };
    if (cert(zmax)) return zmax;
    double lo = z0, hi = zmax;
    for (int it = 0; it < ZS_ITERS; ++it) {
        double mid = 0.5 * (lo + hi);
        if (cert(mid)) lo = mid; else hi = mid;
    }
    return lo;
}

struct RR3Slice { double l, u, loss; };
bool role_reversal_3d(const double* al3, const double* be3, double& out_loss, double max_budget, bool prime_part_only);
double rr_gen2_rec(const double* ral, const double* rbe, int m, double p4_l, double p4_u,
                   int depth, int max_depth, double alI, double beI,
                   double meas, double max_budget, double h_dec);
bool role_reversal_3d_comp(const double* al3, const double* be3, double& out_loss, double max_budget, bool two_part_u4 = false);
bool role_reversal_3d_comp3(const double* al3, const double* be3, double& out_loss, double max_budget);

bool collect_p3_slices_rr3(const double* al, const double* be, int n,
                       double p3_l, double p3_u, int depth, int max_depth,
                       bool ordered, double r1_max_override,
                       std::vector<P3Slice>& slices,
                       std::vector<RR3Slice>& rr3_slices,
                       double& rr3_loss_acc, double loss_disc) {
    if (p3_u <= p3_l + 1e-15) { cput("Q %.17g %.17g tiny\n", p3_l, p3_u); return true; }
    double sum_al = 0.0;
    for (int i = 0; i < n; ++i) sum_al += al[i];
    if (sum_al + 2.0 * p3_l > 1.0 + EPS) { cput("Q %.17g %.17g empty\n", p3_l, p3_u); return true; }
    double al3[16], be3[16];
    for (int i = 0; i < n; ++i) { al3[i] = al[i]; be3[i] = be[i]; }
    al3[n] = p3_l; be3[n] = p3_u;
    double rmax = (r1_max_override > 0.0) ? std::min(r1_max_override, p3_u) : p3_u;
    bool cert = ordered ? direct_hb_with_rmax(al3, be3, n + 1, rmax)
                        : direct_hb_unordered(al3, be3, n + 1, rmax);
    bool cpcd = false;
    if (!cert && PCD && rmax >= p3_u - 1e-15) cpcd = cert = pcd_cert(al3, be3, n + 1, p3_l);
    if (cert) { cput("Q %.17g %.17g %s %.17g\n", p3_l, p3_u, cpcd ? "pcd" : "dc", cpcd ? p3_l : rmax); return true; }
    double z3 = maxz_b(be3, n + 1);
    if (z3 > 0.0 && z3 < p3_u) {
        char zk = 'L';
        if (z3 < p3_l) { double z0 = z3; z3 = zraise(al3, be3, n + 1, ordered, z3, p3_l); if (z3 != z0) zk = 'D'; }
        slices.push_back({p3_l, p3_u, z3});
        cput("Q %.17g %.17g dec %.17g %c\n", p3_l, p3_u, z3, zk);
        return true;
    }
    if (ZSEARCH) {
        // z' must not exceed p3 anywhere in the slice (Buchstab needs z' <= p3), so cap at p3_l.
        double zz = zsearch(al3, be3, n + 1, ordered, p3_l);
        if (zz > 0.0 && zz < p3_u) {
            slices.push_back({p3_l, p3_u, zz});
            cput("Q %.17g %.17g dec %.17g D\n", p3_l, p3_u, zz);
            return true;
        }
    }
    if (depth >= 2 && n == 2 && RR3) {
        double uu3 = (1.0 - al3[0] - al3[1] - al3[2]) / al3[2];
        if (uu3 < 2.0 - EPS) {
            double l3 = 0.0;
            size_t cm = cmark();
            cput("Q %.17g %.17g rr3\n", p3_l, p3_u);
            if (role_reversal_3d(al3, be3, l3, loss_disc - rr3_loss_acc, false)) {
                rr3_slices.push_back({p3_l, p3_u, l3});
                rr3_loss_acc += l3;
                cput("QR %.17g\n", l3);
                return true;
            }
            ctrunc(cm);
            if (depth >= max_depth) { tl_fkind = 2; tl_fp3l = p3_l; tl_fp3u = p3_u; tl_fu3 = uu3; return false; }
        } else if (RR3C && uu3 < 3.0 - EPS) {
            // 2 <= u3 < 3: the cofactor is a prime q or a product q1 q2 (p3 <= q1 <= q2).  Both parts carry the
            // negative sign of the level-3 term; each gets its own role reversal (asymptotic main part, the
            // positive remainder discarded).  Nothing of negative sign is dropped.
            double lp = 0.0, lc = 0.0, budget = loss_disc - rr3_loss_acc;
            size_t cm = cmark();
            cput("Q %.17g %.17g rr3c\n", p3_l, p3_u);
            if (role_reversal_3d(al3, be3, lp, budget, true) &&
                role_reversal_3d_comp(al3, be3, lc, budget - lp)) {
                rr3_slices.push_back({p3_l, p3_u, lp + lc});
                rr3_loss_acc += lp + lc;
                tl_rr3c_acc += lc;
                cput("QR %.17g\n", lp + lc);
                return true;
            }
            ctrunc(cm);
            if (depth >= max_depth) { tl_fkind = 5; tl_fp3l = p3_l; tl_fp3u = p3_u; tl_fu3 = uu3; return false; }
        } else if (RR3C && RR3C3 && uu3 < 4.0 - EPS) {
            // 3 <= u3 < 4: the cofactor is q, q1 q2 or q1 q2 q3 (all >= p3), all of negative sign; each part
            // gets its own role reversal (or direct certification).  Nothing of negative sign is dropped.
            double lp = 0.0, lc = 0.0, lc3 = 0.0, budget = loss_disc - rr3_loss_acc;
            size_t cm = cmark();
            cput("Q %.17g %.17g rr3c3\n", p3_l, p3_u);
            if (role_reversal_3d(al3, be3, lp, budget, true) &&
                role_reversal_3d_comp(al3, be3, lc, budget - lp, true) &&
                role_reversal_3d_comp3(al3, be3, lc3, budget - lp - lc)) {
                rr3_slices.push_back({p3_l, p3_u, lp + lc + lc3});
                rr3_loss_acc += lp + lc + lc3;
                tl_rr3c_acc += lc + lc3;
                cput("QR %.17g\n", lp + lc + lc3);
                return true;
            }
            ctrunc(cm);
            if (depth >= max_depth) { tl_fkind = 6; tl_fp3l = p3_l; tl_fp3u = p3_u; tl_fu3 = uu3; return false; }
        } else if (PCD && uu3 < 3.0 - EPS && pcd_comp_only(al3, be3, n + 1, p3_l)) {
            // 2 <= u3 < 3: composite cofactor part certified directly (PCD); prime part by role reversal.
            double l3 = 0.0;
            size_t cm = cmark();
            cput("Q %.17g %.17g pcdrr3 %.17g\n", p3_l, p3_u, p3_l);
            if (role_reversal_3d(al3, be3, l3, loss_disc - rr3_loss_acc, true)) {
                rr3_slices.push_back({p3_l, p3_u, l3});
                rr3_loss_acc += l3;
                cput("QR %.17g\n", l3);
                return true;
            }
            ctrunc(cm);
            if (depth >= max_depth) { tl_fkind = 4; tl_fp3l = p3_l; tl_fp3u = p3_u; tl_fu3 = uu3; return false; }
        } else if (depth >= max_depth) {
            tl_fkind = 1; tl_fp3l = p3_l; tl_fp3u = p3_u; tl_fu3 = uu3;
            return false;
        }
    } else if (depth >= max_depth) {
        tl_fkind = 3; tl_fp3l = p3_l; tl_fp3u = p3_u; tl_fu3 = 0;
        return false;
    }
    double p3_m = 0.5 * (p3_l + p3_u);
    cput("Q %.17g %.17g bisect\n", p3_l, p3_u);
    return collect_p3_slices_rr3(al, be, n, p3_l, p3_m, depth + 1, max_depth, ordered, r1_max_override, slices, rr3_slices, rr3_loss_acc, loss_disc) &&
           collect_p3_slices_rr3(al, be, n, p3_m, p3_u, depth + 1, max_depth, ordered, r1_max_override, slices, rr3_slices, rr3_loss_acc, loss_disc);
}

bool collect_p3_slices(const double* al, const double* be, int n,
                       double p3_l, double p3_u, int depth, int max_depth,
                       bool ordered, double r1_max_override,
                       std::vector<P3Slice>& slices) {
    if (p3_u <= p3_l + 1e-15) { cput("Q %.17g %.17g tiny\n", p3_l, p3_u); return true; }
    double al3[16], be3[16];
    for (int i = 0; i < n; ++i) { al3[i] = al[i]; be3[i] = be[i]; }
    al3[n] = p3_l; be3[n] = p3_u;
    double rmax = (r1_max_override > 0.0) ? std::min(r1_max_override, p3_u) : p3_u;
    bool cert = ordered ? direct_hb_with_rmax(al3, be3, n + 1, rmax)
                        : direct_hb_unordered(al3, be3, n + 1, rmax);
    bool cpcd = false;
    if (!cert && PCD && rmax >= p3_u - 1e-15) cpcd = cert = pcd_cert(al3, be3, n + 1, p3_l);
    if (cert) { cput("Q %.17g %.17g %s %.17g\n", p3_l, p3_u, cpcd ? "pcd" : "dc", cpcd ? p3_l : rmax); return true; }
    double z3 = maxz_b(be3, n + 1);
    if (z3 > 0.0 && z3 < p3_u) {
        char zk = 'L';
        if (z3 < p3_l) { double z0 = z3; z3 = zraise(al3, be3, n + 1, ordered, z3, p3_l); if (z3 != z0) zk = 'D'; }
        slices.push_back({p3_l, p3_u, z3});
        cput("Q %.17g %.17g dec %.17g %c\n", p3_l, p3_u, z3, zk);
        return true;
    }
    if (ZSEARCH) {
        // z' must not exceed p3 anywhere in the slice (Buchstab needs z' <= p3), so cap at p3_l.
        double zz = zsearch(al3, be3, n + 1, ordered, p3_l);
        if (zz > 0.0 && zz < p3_u) {
            slices.push_back({p3_l, p3_u, zz});
            cput("Q %.17g %.17g dec %.17g D\n", p3_l, p3_u, zz);
            return true;
        }
    }
    if (depth >= max_depth) return false;
    double p3_m = 0.5 * (p3_l + p3_u);
    cput("Q %.17g %.17g bisect\n", p3_l, p3_u);
    return collect_p3_slices(al, be, n, p3_l, p3_m, depth + 1, max_depth, ordered, r1_max_override, slices) &&
           collect_p3_slices(al, be, n, p3_m, p3_u, depth + 1, max_depth, ordered, r1_max_override, slices);
}

// Runbo Li's 4D -> 6D Buchstab role-reversal on a 4D box (al[0..3], be[0..3])
// Splits S(A_{p1 p2 p3 p4}, p4) into composite cofactor + prime cofactor (m = q),
// and applies 2-step Buchstab to p_I (where s4_l > al[I]).

double rr3_p4_rec(const double* ral, const double* rbe, double p4_l, double p4_u,
                  int depth, int max_depth, double alI, double beI,
                  double meas_p3, double max_budget, double h_dec) {
    if (p4_u <= p4_l + 1e-15) { cput("P %.17g %.17g tiny\n", p4_l, p4_u); return 0.0; }
    if (2.0 * p4_l > beI + EPS) { cput("P %.17g %.17g empty\n", p4_l, p4_u); return 0.0; }
    double al4[4] = {ral[0], ral[1], ral[2], p4_l};
    double be4[4] = {rbe[0], rbe[1], rbe[2], p4_u};
    if (direct_hb_unordered(al4, be4, 4, p4_u)) { cput("P %.17g %.17g dc %.17g\n", p4_l, p4_u, p4_u); return 0.0; }
    if (PCD && pcd_cert(al4, be4, 4, p4_l)) { cput("P %.17g %.17g pcd %.17g\n", p4_l, p4_u, p4_l); return 0.0; }

    if (depth >= max_depth || (p4_u - p4_l) <= h_dec) {
        double ul4 = (alI - p4_u) / p4_u;
        double uu4 = (beI - p4_l) / p4_l;
        if (uu4 < 1.0) { cput("P %.17g %.17g empty\n", p4_l, p4_u); return 0.0; }
        double meas4 = (1.0 / p4_l - 1.0 / p4_u);
        double loss4 = meas_p3 * beI * meas4 * om_sup(ul4, uu4);
        size_t cm6 = cmark();

        // Try 2-step Buchstab (p5, p6) on B_{p4}
        double z4 = maxz_b(be4, 4); char zk4 = 'L';
        if (!(z4 > 0.0 && z4 < p4_u) && RRZS) { z4 = zsearch(al4, be4, 4, false, p4_l); zk4 = 'D'; }  // z4 <= p4_l
        if (z4 > 0.0 && z4 < p4_l) { double z0 = z4; z4 = zraise(al4, be4, 4, false, z4, p4_l); if (z4 != z0) zk4 = 'D'; }
        if (z4 > 0.0 && z4 < p4_u) {
            cput("P %.17g %.17g six %.17g %c\n", p4_l, p4_u, z4, zk4);
            int steps5 = std::max(1, (int)std::ceil((p4_u - z4) / h_dec));
            double step5 = (p4_u - z4) / steps5;
            std::vector<P3Slice> p5_slices;
            bool ok5 = true;
            for (int s5 = steps5 - 1; s5 >= 0; --s5) {
                double p5_l = z4 + s5 * step5;
                double p5_u = z4 + (s5 + 1) * step5;
                if (p4_l + 2.0 * p5_l > beI + EPS) { cput("Q %.17g %.17g empty\n", p5_l, p5_u); continue; }
                if (!collect_p3_slices(al4, be4, 4, p5_l, p5_u, 0, RRD5, false, p5_u, p5_slices)) {
                    ok5 = false;
                    break;
                }
            }
            if (ok5) {
                cput("QE\n");
                double loss6 = 0.0;
                bool ab = false;
                for (const auto& sl5 : p5_slices) {
                    double p5_l = sl5.l, p5_u = sl5.u, z5 = sl5.z;
                    cput("G %.17g %.17g %.17g\n", p5_l, p5_u, z5);
                    int steps6 = std::max(1, (int)std::ceil((p5_u - z5) / h_dec));
                    double step6 = (p5_u - z5) / steps6;
                    for (int s6 = 0; s6 < steps6; ++s6) {
                        double p6_l = z5 + s6 * step6;
                        double p6_u = std::min(p5_u, z5 + (s6 + 1) * step6);
                        if (p6_l >= p5_u) { cput("X %.17g %.17g empty\n", p6_l, p6_u); continue; }
                        if (p4_l + p5_l + 2.0 * p6_l > beI + EPS) { cput("X %.17g %.17g empty\n", p6_l, p6_u); continue; }
                        double al6[6] = {al4[0], al4[1], al4[2], al4[3], p5_l, p6_l};
                        double be6[6] = {be4[0], be4[1], be4[2], be4[3], p5_u, p6_u};
                        if (direct_hb_unordered(al6, be6, 6, p6_u)) { cput("X %.17g %.17g dc %.17g\n", p6_l, p6_u, p6_u); continue; }
                        if (PCD && pcd_cert(al6, be6, 6, p6_l)) { cput("X %.17g %.17g pcd %.17g\n", p6_l, p6_u, p6_l); continue; }
                        double ul6 = (alI - p4_u - p5_u - p6_u) / p6_u;
                        double uu6 = (beI - p4_l - p5_l - p6_l) / p6_l;
                        if (uu6 < 1.0) { cput("X %.17g %.17g empty\n", p6_l, p6_u); continue; }
                        double ord_al[3] = {p4_l, p5_l, p6_l};
                        double ord_be[3] = {p4_u, p5_u, p6_u};
                        double meas456 = exact_ordered_meas(ord_al, ord_be, 3);
                        double l6 = meas_p3 * beI * meas456 * om_sup(ul6, uu6);
                        loss6 += l6;
                        cput("X %.17g %.17g disc %.17g\n", p6_l, p6_u, l6);
                        if (loss6 >= loss4) { ab = true; break; }
                    }
                    cput("GE\n");
                    if (ab) break;
                }
                if (!ab && loss6 < loss4) { cput("PE %.17g\n", loss6); return loss6; }
            }
        }
        ctrunc(cm6);
        cput("P %.17g %.17g disc %.17g\n", p4_l, p4_u, loss4);
        return loss4;
    }
    double p4_m = 0.5 * (p4_l + p4_u);
    cput("P %.17g %.17g bisect\n", p4_l, p4_u);
    double l1 = rr3_p4_rec(ral, rbe, p4_l, p4_m, depth + 1, max_depth, alI, beI, meas_p3, max_budget, h_dec);
    if (l1 >= max_budget) return l1;
    double l2 = rr3_p4_rec(ral, rbe, p4_m, p4_u, depth + 1, max_depth, alI, beI, meas_p3, max_budget - l1, h_dec);
    return l1 + l2;
}

bool role_reversal_3d(const double* al3, const double* be3, double& out_loss, double max_budget, bool prime_part_only = false) {
    double sum_al = al3[0] + al3[1] + al3[2];
    double sum_be = be3[0] + be3[1] + be3[2];
    double s3_l = std::max(0.0, 1.0 - sum_be);
    double s3_u = 1.0 - sum_al;
    double ul3 = s3_l / be3[2];
    double uu3 = s3_u / al3[2];
    if (uu3 < 1.0) { out_loss = 0.0; cput("R p empty\n"); return true; }
    if ((!prime_part_only && uu3 >= 2.0 - EPS) || s3_l <= EPS) return false;

    double meas3 = exact_ordered_meas(al3, be3, 3);
    double meas_p3 = (be3[2] / s3_l) * meas3;
    double h_dec = std::max(RRH, (HC_DEC > 0.0) ? HC_DEC : HC);
    double best_loss = max_budget;
    bool found = false;
    std::string best_rec;   // CERT: record of the best attempt so far

    for (int I = 0; I < 3; ++I) {
        if (2.0 * al3[I] <= be3[I]) continue;
        double ral[3], rbe[3];
        int m = 0;
        for (int j = 0; j < 3; ++j) {
            if (j == I) continue;
            ral[m] = al3[j]; rbe[m] = be3[j]; m++;
        }
        ral[2] = s3_l; rbe[2] = s3_u;

        double z_rev = maxz_b(rbe, 3); char zk = 'L';
        // RRZS: direct certification of S(A_rest, z') (any z' <= x^{be_I/2} is valid here, since the
        // upper sieve level of the reversed variable is fixed at x^{be_I/2}).
        if (z_rev <= 0.0 && RRZS) { z_rev = zsearch(ral, rbe, 3, false, 0.5 * be3[I]); zk = 'D'; }
        if (z_rev <= 0.0) continue;
        { double z0 = z_rev; z_rev = zraise(ral, rbe, 3, false, z_rev, 0.5 * be3[I]); if (z_rev != z0) zk = 'D'; }

        double p4_hi = 0.5 * be3[I];
        if (z_rev >= p4_hi) {
            out_loss = 0.0;
            if (CERT_ON) { cput("R p full %d %.17g %c", I, z_rev, zk); cnums(ral, rbe, 3); cput("\n"); }
            return true;
        }

        double mI = RRMEAS ? std::min(meas_p3, rr_meas(al3, be3, 3, I, 0, RRMEAS) / be3[I]) : meas_p3;
        size_t cm = cmark();
        if (CERT_ON) { cput("R p rev %d %.17g %c %.17g", I, z_rev, zk, mI); cnums(ral, rbe, 3); cput("\n"); }
        double loss_rev = RRGEN ? rr_gen2_rec(ral, rbe, 3, z_rev, p4_hi, 0, RRD, al3[I], be3[I], mI, best_loss, h_dec)
                                : rr3_p4_rec(ral, rbe, z_rev, p4_hi, 0, RRD, al3[I], be3[I], mI, best_loss, h_dec);
        if (loss_rev < best_loss) {
            best_loss = loss_rev;
            found = true;
            cput("RE %.17g\n", loss_rev);
            if (best_loss == 0.0) { out_loss = 0.0; return true; }
            if (CERT_ON) best_rec.assign(tl_cert, cm, std::string::npos);
        }
        ctrunc(cm);
    }
    if (found) { out_loss = best_loss; if (CERT_ON) tl_cert += best_rec; return true; }
    return false;
}

// rr_gen2_rec: rr3_p4_rec for m remaining variables rho (rr3_p4_rec is the case m = 3, kept unchanged for
// reproducibility).  Reversed variable k in [x^alI, x^beI] (2 alI > beI), Buchstab on k from z' to x^{beI/2}:
// the pieces p4 of the positive remainder sum_{p4} S(B_{rho p4}, p4) are certified directly, discarded
// (loss meas*beI*int omega/p4^2), or decomposed twice more (p5: negative sign, certified via collect_p3_slices;
// p6: positive sign, discarded with loss meas*beI*meas456*omega).  Every option is an exact identity plus
// dropped nonnegative terms, so the minimum over options is a valid loss.
double rr_gen2_rec(const double* ral, const double* rbe, int m, double p4_l, double p4_u,
                   int depth, int max_depth, double alI, double beI,
                   double meas, double max_budget, double h_dec) {
    if (p4_u <= p4_l + 1e-15) return 0.0;
    if (2.0 * p4_l > beI + EPS) return 0.0;
    double al4[16], be4[16];
    for (int i = 0; i < m; ++i) { al4[i] = ral[i]; be4[i] = rbe[i]; }
    al4[m] = p4_l; be4[m] = p4_u;
    if (direct_hb_unordered(al4, be4, m + 1, p4_u)) return 0.0;
    if (PCD && pcd_cert(al4, be4, m + 1, p4_l)) return 0.0;

    if (depth >= max_depth || (p4_u - p4_l) <= h_dec) {
        double ul4 = (alI - p4_u) / p4_u;
        double uu4 = (beI - p4_l) / p4_l;
        if (uu4 < 1.0) return 0.0;
        double loss4 = meas * beI * (1.0 / p4_l - 1.0 / p4_u) * om_sup(ul4, uu4);

        double z4 = maxz_b(be4, m + 1);
        if (!(z4 > 0.0 && z4 < p4_u) && RRZS) z4 = zsearch(al4, be4, m + 1, false, p4_l);  // z4 <= p4_l
        if (z4 > 0.0 && z4 < p4_l) z4 = zraise(al4, be4, m + 1, false, z4, p4_l);
        if (z4 > 0.0 && z4 < p4_u) {
            int steps5 = std::max(1, (int)std::ceil((p4_u - z4) / h_dec));
            double step5 = (p4_u - z4) / steps5;
            std::vector<P3Slice> p5_slices;
            bool ok5 = true;
            for (int s5 = steps5 - 1; s5 >= 0; --s5) {
                double p5_l = z4 + s5 * step5;
                double p5_u = z4 + (s5 + 1) * step5;
                if (p4_l + 2.0 * p5_l > beI + EPS) continue;
                if (!collect_p3_slices(al4, be4, m + 1, p5_l, p5_u, 0, RRD5, false, p5_u, p5_slices)) {
                    ok5 = false;
                    break;
                }
            }
            if (ok5) {
                double loss6 = 0.0;
                bool ab = false;
                for (const auto& sl5 : p5_slices) {
                    double p5_l = sl5.l, p5_u = sl5.u, z5 = sl5.z;
                    int steps6 = std::max(1, (int)std::ceil((p5_u - z5) / h_dec));
                    double step6 = (p5_u - z5) / steps6;
                    for (int s6 = 0; s6 < steps6; ++s6) {
                        double p6_l = z5 + s6 * step6;
                        double p6_u = std::min(p5_u, z5 + (s6 + 1) * step6);
                        if (p6_l >= p5_u) continue;
                        if (p4_l + p5_l + 2.0 * p6_l > beI + EPS) continue;
                        double al6[16], be6[16];
                        for (int i = 0; i <= m; ++i) { al6[i] = al4[i]; be6[i] = be4[i]; }
                        al6[m + 1] = p5_l; be6[m + 1] = p5_u;
                        al6[m + 2] = p6_l; be6[m + 2] = p6_u;
                        if (direct_hb_unordered(al6, be6, m + 3, p6_u)) continue;
                        if (PCD && pcd_cert(al6, be6, m + 3, p6_l)) continue;
                        double ul6 = (alI - p4_u - p5_u - p6_u) / p6_u;
                        double uu6 = (beI - p4_l - p5_l - p6_l) / p6_l;
                        if (uu6 < 1.0) continue;
                        double ord_al[3] = {p4_l, p5_l, p6_l};
                        double ord_be[3] = {p4_u, p5_u, p6_u};
                        double meas456 = exact_ordered_meas(ord_al, ord_be, 3);
                        loss6 += meas * beI * meas456 * om_sup(ul6, uu6);
                        if (loss6 >= loss4) { ab = true; break; }
                    }
                    if (ab) break;
                }
                if (!ab && loss6 < loss4) return loss6;
            }
        }
        return loss4;
    }
    double p4_m = 0.5 * (p4_l + p4_u);
    double l1 = rr_gen2_rec(ral, rbe, m, p4_l, p4_m, depth + 1, max_depth, alI, beI, meas, max_budget, h_dec);
    if (l1 >= max_budget) return l1;
    double l2 = rr_gen2_rec(ral, rbe, m, p4_m, p4_u, depth + 1, max_depth, alI, beI, meas, max_budget - l1, h_dec);
    return l1 + l2;
}

// Generic discard for a role reversal with m remaining prime variables rho (ranges ral/rbe) and reversed
// variable k in [x^alI, x^beI]: the positive remainder sum_{z' <= p < x^{beI/2}} S(B_{rho p}, p).  Its B-value is at
// most meas * beI * int omega((alI - p)/p) dp/p^2 (same change of variables as rr3_p4_rec; meas is an upper bound
// for the measure of the reversed sum).  Pieces (rho, p) that are directly certified are not discarded.
double rr_gen_p_rec(const double* ral, const double* rbe, int m, double p_l, double p_u,
                    int depth, int max_depth, double alI, double beI,
                    double meas, double max_budget, double h_dec) {
    if (p_u <= p_l + 1e-15) { cput("P %.17g %.17g tiny\n", p_l, p_u); return 0.0; }
    if (2.0 * p_l > beI + EPS) { cput("P %.17g %.17g empty\n", p_l, p_u); return 0.0; }
    double alx[16], bex[16];
    for (int i = 0; i < m; ++i) { alx[i] = ral[i]; bex[i] = rbe[i]; }
    alx[m] = p_l; bex[m] = p_u;
    if (direct_hb_unordered(alx, bex, m + 1, p_u)) { cput("P %.17g %.17g dc %.17g\n", p_l, p_u, p_u); return 0.0; }
    if (PCD && pcd_cert(alx, bex, m + 1, p_l)) { cput("P %.17g %.17g pcd %.17g\n", p_l, p_u, p_l); return 0.0; }
    if (depth >= max_depth || (p_u - p_l) <= h_dec) {
        double ul = (alI - p_u) / p_u;
        double uu = (beI - p_l) / p_l;
        if (uu < 1.0) { cput("P %.17g %.17g empty\n", p_l, p_u); return 0.0; }
        double lp = meas * beI * (1.0 / p_l - 1.0 / p_u) * om_sup(ul, uu);
        cput("P %.17g %.17g disc %.17g\n", p_l, p_u, lp);
        return lp;
    }
    double p_m = 0.5 * (p_l + p_u);
    cput("P %.17g %.17g bisect\n", p_l, p_u);
    double l1 = rr_gen_p_rec(ral, rbe, m, p_l, p_m, depth + 1, max_depth, alI, beI, meas, max_budget, h_dec);
    if (l1 >= max_budget) return l1;
    return l1 + rr_gen_p_rec(ral, rbe, m, p_m, p_u, depth + 1, max_depth, alI, beI, meas, max_budget - l1, h_dec);
}

// Composite cofactor part of the level-3 term for 2 <= u3 < 3:
//   N_comp = #{p1 p2 p3 q1 q2 in A : p3 <= q1 <= q2},  sign -  (it cannot be discarded).
// Its measure is int dal/(al1 al2 al3) * log(u3 - 1)/s3 <= meas3 * log(uu3 - 1)/uu3 (log(u-1)/u increases on [2,3];
// meas3 = int dal/(al1 al2 al3^2)).  Reverse p_I (2 al_I > be_I, so "p_I prime" = "P^-(k) >= x^{be_I/2}"):
//   N_comp = sum_rho S(A_rho, x^{be_I/2}) = sum_rho S(A_rho, z') - sum_rho sum_{z'<=p<x^{be_I/2}} S(A_{rho p}, p),
// rho = (the other two p's, q1, q2).  -N_comp >= -sum_rho S(A_rho, z') (asymptotic: Lemma 7.1 or direct
// certification), and the dropped positive part is the loss (rr_gen_p_rec with m = 4).
bool role_reversal_3d_comp(const double* al3, const double* be3, double& out_loss, double max_budget, bool two_part_u4) {
    double sum_al = al3[0] + al3[1] + al3[2];
    double sum_be = be3[0] + be3[1] + be3[2];
    double s3_l = std::max(0.0, 1.0 - sum_be);
    double s3_u = 1.0 - sum_al;
    if (s3_u < 2.0 * al3[2] - 1e-15) { out_loss = 0.0; cput("R c2 none\n"); return true; }   // cofactor < p3^2: no composite part
    double uu3 = s3_u / al3[2];
    // two_part_u4 (RR3C3, 3 <= u3 < 4): only the two-prime part q1 q2; the three-prime part is handled by
    // role_reversal_3d_comp3.  log(u-1)/u still bounds its weight (increasing on [2, 4.6]).
    if (uu3 >= (two_part_u4 ? 4.0 : 3.0) - EPS) return false;           // more prime factors possible
    if (PCD && (two_part_u4 ? pcd_comp2_part(al3, be3, 3, al3[2]) : pcd_comp_only(al3, be3, 3, al3[2]))) { out_loss = 0.0; cput("R c2 pcd %.17g\n", al3[2]); return true; }
    double meas3 = exact_ordered_meas(al3, be3, 3);
    double meas_c = meas3 * std::max(0.0, std::log(uu3 - 1.0)) / uu3 * (1.0 + 1e-12);
    if (meas_c <= 0.0) { out_loss = 0.0; cput("R c2 zero\n"); return true; }
    double q1l = al3[2], q1u = 0.5 * s3_u;
    double q2l = std::max(al3[2], 0.5 * s3_l), q2u = s3_u - al3[2];
    double h_dec = std::max(RRH, (HC_DEC > 0.0) ? HC_DEC : HC);
    double best_loss = max_budget;
    bool found = false;
    std::string best_rec;   // CERT
    for (int I = 0; I < 3; ++I) {
        if (2.0 * al3[I] <= be3[I]) continue;
        double ral[4], rbe[4];
        int m = 0;
        for (int j = 0; j < 3; ++j) {
            if (j == I) continue;
            ral[m] = al3[j]; rbe[m] = be3[j]; m++;
        }
        ral[2] = q1l; rbe[2] = q1u;
        ral[3] = q2l; rbe[3] = q2u;
        double z_rev = maxz_b(rbe, 4); char zk = 'L';
        if (z_rev <= 0.0 && RRZS) { z_rev = zsearch(ral, rbe, 4, false, 0.5 * be3[I]); zk = 'D'; }
        if (z_rev <= 0.0) continue;
        { double z0 = z_rev; z_rev = zraise(ral, rbe, 4, false, z_rev, 0.5 * be3[I]); if (z_rev != z0) zk = 'D'; }
        double p_hi = 0.5 * be3[I];
        if (z_rev >= p_hi) { out_loss = 0.0; if (CERT_ON) { cput("R c2 full %d %.17g %c", I, z_rev, zk); cnums(ral, rbe, 4); cput("\n"); } return true; }
        double mc = RRMEAS ? std::min(meas_c, rr_meas(al3, be3, 3, I, two_part_u4 ? 3 : 1, RRMEAS) / be3[I]) : meas_c;
        if (mc <= 0.0) { out_loss = 0.0; cput("R c2 zero2 %d\n", I); return true; }
        size_t cm = cmark();
        if (CERT_ON) { cput("R c2 rev %d %.17g %c %.17g", I, z_rev, zk, mc); cnums(ral, rbe, 4); cput("\n"); }
        double loss_rev = RR3C2 ? rr_gen2_rec(ral, rbe, 4, z_rev, p_hi, 0, RRD, al3[I], be3[I], mc, best_loss, h_dec)
                                : rr_gen_p_rec(ral, rbe, 4, z_rev, p_hi, 0, RRD, al3[I], be3[I], mc, best_loss, h_dec);
        if (loss_rev < best_loss) {
            best_loss = loss_rev;
            found = true;
            cput("RE %.17g\n", loss_rev);
            if (best_loss == 0.0) { out_loss = 0.0; return true; }
            if (CERT_ON) best_rec.assign(tl_cert, cm, std::string::npos);
        }
        ctrunc(cm);
    }
    if (found) { out_loss = best_loss; if (CERT_ON) tl_cert += best_rec; return true; }
    return false;
}

// Three-prime cofactor part of the level-3 term for 3 <= u3 < 4 (RR3C3):
//   N_3 = #{p1 p2 p3 q1 q2 q3 in A : p3 <= q1 <= q2 <= q3},  sign - (not discardable).
// Direct certification of the six-prime sum (PCD) gives loss 0; otherwise reverse p_I (2 al_I > be_I) as in
// role_reversal_3d_comp with rho = (the other two p's, q1, q2, q3).  Measure: meas3 * omega_3(uu3).
bool role_reversal_3d_comp3(const double* al3, const double* be3, double& out_loss, double max_budget) {
    double sum_al = al3[0] + al3[1] + al3[2];
    double sum_be = be3[0] + be3[1] + be3[2];
    double s3_l = std::max(0.0, 1.0 - sum_be);
    double s3_u = 1.0 - sum_al;
    if (s3_u < 3.0 * al3[2] - 1e-15) { out_loss = 0.0; cput("R c3 none\n"); return true; }   // cofactor < p3^3: no three-prime part
    double uu3 = s3_u / al3[2];
    if (uu3 >= 4.0 - EPS) return false;                                 // four prime factors possible
    if (PCD && pcd_comp3_part(al3, be3, 3, al3[2])) { out_loss = 0.0; cput("R c3 pcd %.17g\n", al3[2]); return true; }
    double meas3 = exact_ordered_meas(al3, be3, 3);
    double mc3 = meas3 * omega3_sup(uu3) * (1.0 + 1e-12);
    if (mc3 <= 0.0) { out_loss = 0.0; cput("R c3 zero\n"); return true; }
    double p3 = al3[2];
    double q1l = p3, q1u = s3_u / 3.0;
    double q2l = p3, q2u = 0.5 * (s3_u - p3);
    double q3l = std::max(p3, s3_l / 3.0), q3u = s3_u - 2.0 * p3;
    double h_dec = std::max(RRH, (HC_DEC > 0.0) ? HC_DEC : HC);
    double best_loss = max_budget;
    bool found = false;
    std::string best_rec;   // CERT
    for (int I = 0; I < 3; ++I) {
        if (2.0 * al3[I] <= be3[I]) continue;
        double ral[5], rbe[5];
        int m = 0;
        for (int j = 0; j < 3; ++j) {
            if (j == I) continue;
            ral[m] = al3[j]; rbe[m] = be3[j]; m++;
        }
        ral[2] = q1l; rbe[2] = q1u;
        ral[3] = q2l; rbe[3] = q2u;
        ral[4] = q3l; rbe[4] = q3u;
        double z_rev = maxz_b(rbe, 5); char zk = 'L';
        if (z_rev <= 0.0 && RRZS) { z_rev = zsearch(ral, rbe, 5, false, 0.5 * be3[I]); zk = 'D'; }
        if (z_rev <= 0.0) continue;
        { double z0 = z_rev; z_rev = zraise(ral, rbe, 5, false, z_rev, 0.5 * be3[I]); if (z_rev != z0) zk = 'D'; }
        double p_hi = 0.5 * be3[I];
        if (z_rev >= p_hi) { out_loss = 0.0; if (CERT_ON) { cput("R c3 full %d %.17g %c", I, z_rev, zk); cnums(ral, rbe, 5); cput("\n"); } return true; }
        double mc = RRMEAS ? std::min(mc3, rr_meas(al3, be3, 3, I, 4, RRMEAS) / be3[I]) : mc3;
        if (mc <= 0.0) { out_loss = 0.0; cput("R c3 zero2 %d\n", I); return true; }
        size_t cm = cmark();
        if (CERT_ON) { cput("R c3 rev %d %.17g %c %.17g", I, z_rev, zk, mc); cnums(ral, rbe, 5); cput("\n"); }
        double loss_rev = rr_gen_p_rec(ral, rbe, 5, z_rev, p_hi, 0, RRD, al3[I], be3[I], mc, best_loss, h_dec);
        if (loss_rev < best_loss) {
            best_loss = loss_rev;
            found = true;
            cput("RE %.17g\n", loss_rev);
            if (best_loss == 0.0) { out_loss = 0.0; return true; }
            if (CERT_ON) best_rec.assign(tl_cert, cm, std::string::npos);
        }
        ctrunc(cm);
    }
    if (found) { out_loss = best_loss; if (CERT_ON) tl_cert += best_rec; return true; }
    return false;
}

double role_reversal_4d(const double* al, const double* be, double loss_disc, int tid) {
    if (!USE_ROLE_REV) {
        loss_by_n_thread[tid][4] += loss_disc;
        cput(" disc %.17g\n", loss_disc);
        return loss_disc;
    }
    double sum_al = al[0] + al[1] + al[2] + al[3];
    double sum_be = be[0] + be[1] + be[2] + be[3];
    double s4_l = std::max(0.0, 1.0 - sum_be);
    double s4_u = 1.0 - sum_al;
    if (s4_l <= EPS || s4_u < al[3]) {
        loss_by_n_thread[tid][4] += loss_disc;
        cput(" disc %.17g\n", loss_disc);
        return loss_disc;
    }

    double meas4 = exact_ordered_meas(al, be, 4);
    double ul = s4_l / be[3];
    double uu = s4_u / al[3];
    double w_comp = 0.0;
    if (uu > 2.0) {
        if (uu <= 3.0) {
            w_comp = (std::log(uu - 1.0) / uu) * (1.0 + 1e-12);
        } else {
            w_comp = std::max(0.0, om_sup(std::max(2.0, ul), uu) - 1.0 / uu);
        }
    }
    double loss_comp = w_comp * meas4;
    if (RRMEAS && loss_comp > 0.0) loss_comp = std::min(loss_comp, rr_meas(al, be, 4, -1, 2, RRMEAS));
    bool comp_pcd = false;
    if (PCD && loss_comp > 0.0 && uu < 3.0 - EPS && pcd_comp_only(al, be, 4, al[3])) { loss_comp = 0.0; comp_pcd = true; }
    if (loss_comp >= loss_disc) {
        loss_by_n_thread[tid][4] += loss_disc;
        cput(" disc %.17g\n", loss_disc);
        return loss_disc;
    }

    double meas_p4 = (be[3] / s4_l) * meas4;
    double best_total = loss_disc;
    double best_n4 = loss_disc;
    double best_n6 = 0.0;
    std::string best_rec;   // CERT: record of the best prime-part treatment so far

    double h_dec = (HC_DEC > 0.0) ? HC_DEC : HC;

    for (int I = 0; I < 4; ++I) {
        if (s4_l <= al[I]) continue; // strictly s_4 > a_I
        if (RR4CHK && 2.0 * al[I] <= be[I] + EPS) continue;  // k = p_I prime <=> P^-(k) >= x^{be_I/2} needs 2 al_I > be_I
        double ral[4], rbe[4];
        int m = 0;
        for (int j = 0; j < 4; ++j) {
            if (j == I) continue;
            ral[m] = al[j];
            rbe[m] = be[j];
            m++;
        }
        ral[3] = s4_l;
        rbe[3] = s4_u;

        double z4 = maxz_b(rbe, 4); char zk = 'L';
        if (z4 <= 0.0 && ZRAISE && RRZS) { z4 = zsearch(ral, rbe, 4, false, 0.5 * be[I]); zk = 'D'; }
        if (z4 <= 0.0) continue;
        { double z0 = z4; z4 = zraise(ral, rbe, 4, false, z4, 0.5 * be[I]); if (z4 != z0) zk = 'D'; }

        double p5_hi = 0.5 * be[I];
        double mp4 = RRMEAS ? std::min(meas_p4, rr_meas(al, be, 4, I, 0, RRMEAS) / be[I]) : meas_p4;
        size_t cm = cmark();
        if (z4 >= p5_hi) {
            // Prime cofactor part is 100% certified!
            best_total = loss_comp;
            best_n4 = loss_comp;
            best_n6 = 0.0;
            if (CERT_ON) {
                cput("R p4 full %d %.17g %c", I, z4, zk); cnums(ral, rbe, 4); cput("\n");
                best_rec.assign(tl_cert, cm, std::string::npos); ctrunc(cm);
            }
            break;
        }
        if (CERT_ON) { cput("R p4 rev %d %.17g %c %.17g", I, z4, zk, mp4); cnums(ral, rbe, 4); cput("\n"); }

        int steps = std::max(1, (int)std::ceil((p5_hi - z4) / h_dec));
        double step = (p5_hi - z4) / steps;
        std::vector<P3Slice> p5_slices;
        bool ok_p5 = true;
        for (int s = steps - 1; s >= 0; --s) {
            double p5_l = z4 + s * step;
            double p5_u = z4 + (s + 1) * step;
            if (!collect_p3_slices(ral, rbe, 4, p5_l, p5_u, 0, 2, false, p5_u, p5_slices)) {
                ok_p5 = false;
                break;
            }
        }
        if (!ok_p5) { ctrunc(cm); continue; }
        cput("QE\n");

        double loss_rev6 = 0.0;
        bool aborted = false;
        for (const auto& sl5 : p5_slices) {
            double p5_l = sl5.l, p5_u = sl5.u, z5 = sl5.z;
            cput("G %.17g %.17g %.17g\n", p5_l, p5_u, z5);
            int steps6 = std::max(1, (int)std::ceil((p5_u - z5) / h_dec));
            double step6 = (p5_u - z5) / steps6;
            for (int s6 = 0; s6 < steps6; ++s6) {
                double p6_l = z5 + s6 * step6;
                double p6_u = std::min(p5_u, z5 + (s6 + 1) * step6);
                if (p6_l >= p5_u) { cput("X %.17g %.17g empty\n", p6_l, p6_u); continue; }
                if (p5_l + 2.0 * p6_l > be[I] + EPS) { cput("X %.17g %.17g empty\n", p6_l, p6_u); continue; }

                double al6[6] = {ral[0], ral[1], ral[2], ral[3], p5_l, p6_l};
                double be6[6] = {rbe[0], rbe[1], rbe[2], rbe[3], p5_u, p6_u};
                if (direct_hb_unordered(al6, be6, 6, p6_u)) { cput("X %.17g %.17g dc %.17g\n", p6_l, p6_u, p6_u); continue; }
                if (PCD && pcd_cert(al6, be6, 6, p6_l)) { cput("X %.17g %.17g pcd %.17g\n", p6_l, p6_u, p6_l); continue; }

                double ul6 = (al[I] - p5_u - p6_u) / p6_u;
                double uu6 = (be[I] - p5_l - p6_l) / p6_l;
                if (uu6 < 1.0) { cput("X %.17g %.17g empty\n", p6_l, p6_u); continue; }
                double ord_in[2] = {p5_l, p6_l};
                double ord_be[2] = {p5_u, p6_u};
                double meas56 = exact_ordered_meas(ord_in, ord_be, 2);
                double l6 = mp4 * be[I] * meas56 * om_sup(ul6, uu6);
                loss_rev6 += l6;
                cput("X %.17g %.17g disc %.17g\n", p6_l, p6_u, l6);
                if (loss_comp + loss_rev6 >= best_total) {
                    aborted = true;
                    break;
                }
            }
            cput("GE\n");
            if (aborted) break;
        }
        if (!aborted && loss_comp + loss_rev6 < best_total) {
            best_total = loss_comp + loss_rev6;
            best_n4 = loss_comp;
            best_n6 = loss_rev6;
            if (CERT_ON) { cput("RE %.17g\n", loss_rev6); best_rec.assign(tl_cert, cm, std::string::npos); }
        }
        ctrunc(cm);
    }

    loss_by_n_thread[tid][4] += best_n4;
    loss_by_n_thread[tid][6] += best_n6;
    if (best_total < loss_disc) loss_by_n_thread[tid][7] += best_n4;   // bookkeeping: composite part kept after a successful 4D RR
    if (CERT_ON) {
        if (best_total < loss_disc) {
            cput(" rr4\n");
            if (comp_pcd) cput("C pcd %.17g\n", al[3]); else cput("C val %.17g\n", loss_comp);
            tl_cert += best_rec;
            cput("BE %.17g\n", best_total);
        } else {
            cput(" disc %.17g\n", best_total);
        }
    }
    return best_total;
}

// RR2=1: level-2 role reversal, an alternative to the Buchstab decomposition of a level-2 box (sign +).
// S(A_{p1p2}, p2) (cofactor >= p2) = #{p1 p2 q in A} + (composite cofactor part, u2 >= 2).  The composite part has
// sign + and is discarded (loss w_comp * meas2, as in role_reversal_4d).  For the prime part reverse p_I with
// 2 al_I > be_I (so p_I prime <=> P^-(k) >= x^{be_I/2}), rho = (other p, q):
//   N = sum_rho S(A_rho, z) - sum_{p5} S(A_{rho p5}, z5) + sum_{p5, p6} S(A_{rho p5 p6}, p6),
// where the p5 slices are certified or z5-decomposed (collect_p3_slices) and the last, positive, sum is discarded:
// loss meas_p2 * be_I * meas56 * omega (same change of variables as role_reversal_4d).  Returns the total loss
// (>= loss_disc means "no improvement").
int RR2 = 0;
double role_reversal_2d(const double* al, const double* be, double loss_disc) {
    double s2_l = std::max(0.0, 1.0 - be[0] - be[1]);
    double s2_u = 1.0 - al[0] - al[1];
    if (s2_l <= EPS || s2_u < al[1]) return loss_disc;
    double meas2 = exact_ordered_meas(al, be, 2);
    double ul = s2_l / be[1], uu = s2_u / al[1];
    double w_comp = 0.0;
    if (uu > 2.0) {
        if (uu <= 3.0) w_comp = (std::log(uu - 1.0) / uu) * (1.0 + 1e-12);
        else w_comp = std::max(0.0, om_sup(std::max(2.0, ul), uu) - 1.0 / uu);
    }
    double loss_comp = w_comp * meas2;
    if (loss_comp >= loss_disc) return loss_disc;
    double meas_p2 = (be[1] / s2_l) * meas2;
    double h_dec = (HC_DEC > 0.0) ? HC_DEC : HC;
    double best_total = loss_disc;
    for (int I = 0; I < 2; ++I) {
        if (2.0 * al[I] <= be[I] + EPS) continue;
        double ral[2] = {al[1 - I], s2_l}, rbe[2] = {be[1 - I], s2_u};
        double z = maxz_b(rbe, 2);
        if (z <= 0.0 && RRZS) z = zsearch(ral, rbe, 2, false, 0.5 * be[I]);
        if (z <= 0.0) continue;
        z = zraise(ral, rbe, 2, false, z, 0.5 * be[I]);
        double p5_hi = 0.5 * be[I];
        if (z >= p5_hi) { best_total = std::min(best_total, loss_comp); continue; }
        int steps = std::max(1, (int)std::ceil((p5_hi - z) / h_dec));
        double step = (p5_hi - z) / steps;
        std::vector<P3Slice> p5_slices;
        bool ok = true;
        for (int s5 = steps - 1; s5 >= 0; --s5) {
            double p5_l = z + s5 * step, p5_u = z + (s5 + 1) * step;
            if (!collect_p3_slices(ral, rbe, 2, p5_l, p5_u, 0, 2, false, p5_u, p5_slices)) { ok = false; break; }
        }
        if (!ok) continue;
        double loss6 = 0.0;
        bool ab = false;
        for (const auto& sl5 : p5_slices) {
            double p5_l = sl5.l, p5_u = sl5.u, z5 = sl5.z;
            int steps6 = std::max(1, (int)std::ceil((p5_u - z5) / h_dec));
            double step6 = (p5_u - z5) / steps6;
            for (int s6 = 0; s6 < steps6; ++s6) {
                double p6_l = z5 + s6 * step6;
                double p6_u = std::min(p5_u, z5 + (s6 + 1) * step6);
                if (p6_l >= p5_u) continue;
                if (p5_l + 2.0 * p6_l > be[I] + EPS) continue;
                double al4[4] = {ral[0], ral[1], p5_l, p6_l};
                double be4[4] = {rbe[0], rbe[1], p5_u, p6_u};
                if (direct_hb_unordered(al4, be4, 4, p6_u)) continue;
                if (PCD && pcd_cert(al4, be4, 4, p6_l)) continue;
                double ul6 = (al[I] - p5_u - p6_u) / p6_u;
                double uu6 = (be[I] - p5_l - p6_l) / p6_l;
                if (uu6 < 1.0) continue;
                double o_al[2] = {p5_l, p6_l}, o_be[2] = {p5_u, p6_u};
                loss6 += meas_p2 * be[I] * exact_ordered_meas(o_al, o_be, 2) * om_sup(ul6, uu6);
                if (loss_comp + loss6 >= best_total) { ab = true; break; }
            }
            if (ab) break;
        }
        if (!ab) best_total = std::min(best_total, loss_comp + loss6);
    }
    return best_total;
}

// SLICEMIN helper: role-reversal cost of a level-3 slice (al3, be3) (n = 2), the same choices as in
// collect_p3_slices_rr3 (u3 < 2: RR3; 2 <= u3 < 3: RR3C prime + composite; 3 <= u3 < 4: RR3C3; PCD variant).
// Returns true with out (total) and out_c (composite part, bookkeeping) if a role reversal below budget exists.
bool slice_rr_cost(const double* al3, const double* be3, double budget, double& out, double& out_c) {
    out = 0.0; out_c = 0.0;
    if (!RR3 || budget <= 0.0) return false;
    double uu3 = (1.0 - al3[0] - al3[1] - al3[2]) / al3[2];
    if (uu3 < 2.0 - EPS) {
        double l3 = 0.0;
        if (role_reversal_3d(al3, be3, l3, budget, false)) { out = l3; return true; }
        return false;
    }
    if (RR3C && uu3 < 3.0 - EPS) {
        double lp = 0.0, lc = 0.0;
        if (role_reversal_3d(al3, be3, lp, budget, true) && role_reversal_3d_comp(al3, be3, lc, budget - lp)) {
            out = lp + lc; out_c = lc; return true;
        }
        return false;
    }
    if (RR3C && RR3C3 && uu3 < 4.0 - EPS) {
        double lp = 0.0, lc = 0.0, lc3 = 0.0;
        if (role_reversal_3d(al3, be3, lp, budget, true) &&
            role_reversal_3d_comp(al3, be3, lc, budget - lp, true) &&
            role_reversal_3d_comp3(al3, be3, lc3, budget - lp - lc)) {
            out = lp + lc + lc3; out_c = lc + lc3; return true;
        }
        return false;
    }
    if (PCD && uu3 < 3.0 - EPS && pcd_comp_only(al3, be3, 3, al3[2])) {
        double l3 = 0.0;
        if (role_reversal_3d(al3, be3, l3, budget, true)) { out = l3; return true; }
    }
    return false;
}

double process(const double* al_in, const double* be_in, int n, int tid, int n4_depth = 0) {
    size_t cm0 = cmark();
    if (CERT_ON) { cput("B %d", n); cnums(al_in, be_in, n); }
    double al[16], be[16];
    for (int i = 0; i < n; ++i) { al[i] = al_in[i]; be[i] = be_in[i]; }
    for (int i = n - 2; i >= 0; --i) al[i] = std::max(al[i], al[i + 1]);
    for (int i = 0; i < n - 1; ++i) be[i + 1] = std::min(be[i + 1], be[i]);
    for (int i = 0; i < n; ++i) if (al[i] >= be[i]) { cput(" empty\n"); return 0.0; }

    double sum_al_no_last = 0.0;
    for (int i = 0; i < n - 1; ++i) sum_al_no_last += al[i];
    if (sum_al_no_last + 2.0 * al[n - 1] > 1.0 + EPS) { cput(" empty\n"); return 0.0; }

    if (n == 2 && boxB1B2(al[0], be[0], al[1], be[1])) { cput(" b1b2\n"); return 0.0; }
    if (direct_hb(al, be, n)) { cput(" dc %.17g\n", be[n - 1]); return 0.0; }
    if (PCD && pcd_cert(al, be, n, al[n - 1])) { cput(" pcd %.17g\n", al[n - 1]); return 0.0; }

    double loss_disc = discard_box(al, be, n);
    if (n + 2 > MAXN) {
        loss_by_n_thread[tid][n] += loss_disc;
        cput(" disc %.17g\n", loss_disc);
        return loss_disc;
    }

    double saved[10];
    for (int k = 0; k < 10; ++k) saved[k] = loss_by_n_thread[tid][k];

    double z = maxz_b(be, n); char zk = 'L';
    // cap at al[n-1]: S(A_d, p_n) = S(A_d, z) - sum_{z<=p<p_n} needs z <= p_n for every p_n in the box.
    if (ZSEARCH && !(z > 0.0 && z < be[n - 1])) { z = zsearch(al, be, n, true, al[n - 1]); zk = 'D'; }
    if (z > 0.0 && z < al[n - 1]) { double z0 = z; z = zraise(al, be, n, true, z, al[n - 1]); if (z != z0) zk = 'D'; }
    double loss_res = loss_disc;
    bool did_dec = false;
    bool diag_ok_all = false; double diag_loss_dec = -1.0;
    size_t cmd = cmark();

    if (z > 0.0 && z < be[n - 1]) {
        cput(" dec %.17g %c\n", z, zk);
        double p_lo = z;
        double p_hi = be[n - 1];
        double h_dec = (HC_DEC > 0.0) ? HC_DEC : HC;
        int steps = std::max(1, (int)std::ceil((p_hi - p_lo) / h_dec));
        double step = (p_hi - p_lo) / steps;

        int p3_max = (n == 2) ? P3_ADAPT_MAX : 2;
        std::vector<P3Slice> slices;
        std::vector<RR3Slice> rr3_slices;
        double rr3_loss_acc = 0.0;
        bool ok_all = true;
        double rr3c_c0 = tl_rr3c_acc;
        for (int s = steps - 1; s >= 0; --s) {
            double p3_l = p_lo + s * step;
            double p3_u = p_lo + (s + 1) * step;
            if (n == 2) {
                if (!collect_p3_slices_rr3(al, be, n, p3_l, p3_u, 0, p3_max, true, p3_u, slices, rr3_slices, rr3_loss_acc, loss_disc)) {
                    ok_all = false;
                    break;
                }
            } else {
                if (!collect_p3_slices(al, be, n, p3_l, p3_u, 0, p3_max, true, p3_u, slices)) {
                    ok_all = false;
                    break;
                }
            }
        }

        diag_ok_all = ok_all;
        if (ok_all) {
            cput("QE\n");
            double loss_dec = rr3_loss_acc;
            bool aborted = (loss_dec >= loss_disc);
            loss_by_n_thread[tid][4] += rr3_loss_acc;
            loss_by_n_thread[tid][3] += rr3_loss_acc;                 // bookkeeping: all RR3 losses (inside n4)
            loss_by_n_thread[tid][5] += tl_rr3c_acc - rr3c_c0;        // bookkeeping: composite part (inside n4)
            tl_rr3c_acc = rr3c_c0;
            if (!(SLICEMIN && n == 2)) {
            if (!aborted) for (const auto& sl : slices) {
                double p3_l = sl.l, p3_u = sl.u, z3 = sl.z;
                cput("G %.17g %.17g %.17g\n", p3_l, p3_u, z3);
                int steps4 = std::max(1, (int)std::ceil((p3_u - z3) / h_dec));
                double step4 = (p3_u - z3) / steps4;
                for (int s4 = 0; s4 < steps4; ++s4) {
                    double p4_l = z3 + s4 * step4;
                    double p4_u = std::min(p3_u, z3 + (s4 + 1) * step4);
                    double nal[16], nbe[16];
                    for (int i = 0; i < n; ++i) { nal[i] = al[i]; nbe[i] = be[i]; }
                    nal[n] = p3_l; nbe[n] = p3_u;
                    nal[n + 1] = p4_l; nbe[n + 1] = p4_u;
                    if (p4_l >= p3_u) { if (CERT_ON) { cput("B %d", n + 2); cnums(nal, nbe, n + 2); cput(" empty\n"); } continue; }
                    loss_dec += process(nal, nbe, n + 2, tid, 0);
                    if (loss_dec >= loss_disc) {
                        aborted = true;
                        break;
                    }
                }
                cput("GE\n");
                if (aborted) break;
            }
            } else {
            if (!aborted) for (const auto& sl : slices) {
                double p3_l = sl.l, p3_u = sl.u, z3 = sl.z;
                // SLICEMIN: role-reversal alternative for this slice (same term, another valid treatment).
                double rr_alt = 0.0, rr_alt_c = 0.0;
                bool have_rr = false;
                if (SLICEMIN && n == 2) {
                    double al3s[3] = {al[0], al[1], p3_l}, be3s[3] = {be[0], be[1], p3_u};
                    have_rr = slice_rr_cost(al3s, be3s, loss_disc - loss_dec, rr_alt, rr_alt_c);
                }
                double saved_sl[10];
                for (int k = 0; k < 10; ++k) saved_sl[k] = loss_by_n_thread[tid][k];
                double slice_loss = 0.0;
                bool use_rr = false;
                int steps4 = std::max(1, (int)std::ceil((p3_u - z3) / h_dec));
                double step4 = (p3_u - z3) / steps4;
                for (int s4 = 0; s4 < steps4; ++s4) {
                    double p4_l = z3 + s4 * step4;
                    double p4_u = std::min(p3_u, z3 + (s4 + 1) * step4);
                    if (p4_l >= p3_u) continue;
                    double nal[16], nbe[16];
                    for (int i = 0; i < n; ++i) { nal[i] = al[i]; nbe[i] = be[i]; }
                    nal[n] = p3_l; nbe[n] = p3_u;
                    nal[n + 1] = p4_l; nbe[n + 1] = p4_u;
                    slice_loss += process(nal, nbe, n + 2, tid, 0);
                    if (have_rr && slice_loss >= rr_alt) { use_rr = true; break; }
                    if (loss_dec + slice_loss >= loss_disc) {
                        aborted = true;
                        break;
                    }
                }
                if (use_rr) {
                    for (int k = 0; k < 10; ++k) loss_by_n_thread[tid][k] = saved_sl[k];
                    loss_by_n_thread[tid][4] += rr_alt;
                    loss_by_n_thread[tid][3] += rr_alt;
                    loss_by_n_thread[tid][5] += rr_alt_c;
                    loss_dec += rr_alt;
                    if (loss_dec >= loss_disc) aborted = true;
                } else {
                    loss_dec += slice_loss;
                }
                if (aborted) break;
            }
            }
            diag_loss_dec = loss_dec;
            if (!aborted) {
                cput("BE %.17g\n", loss_dec);
                loss_res = loss_dec;
                did_dec = true;
            } else {
                for (int k = 0; k < 10; ++k) loss_by_n_thread[tid][k] = saved[k];
            }
        }
    }
    if (!did_dec) ctrunc(cmd);

    if (RR2 && n == 2) {
        double l2 = role_reversal_2d(al, be, loss_res);
        if (l2 < loss_res) {
            for (int k = 0; k < 10; ++k) loss_by_n_thread[tid][k] = saved[k];
            loss_by_n_thread[tid][2] += l2;   // counted as n2 so that ADAPT refines these boxes like discards
            loss_res = l2;
            did_dec = true;
        }
    }
    if (!did_dec && n == 2 && DIAG_ON) {
        int reason = 0;
        if (z > 0.0 && z < be[n - 1]) reason = diag_ok_all ? 4 : (10 + tl_fkind);
        diag_rec[tid].push_back({al[0], be[0], al[1], be[1], loss_disc, (double)reason, tl_fp3l, tl_fp3u, tl_fu3, diag_loss_dec});
    }
    if (!did_dec) {
        if (n == 4) {
            loss_res = role_reversal_4d(al, be, loss_disc, tid);   // writes " disc L" or " rr4 ..." (CERT)
        } else {
            loss_by_n_thread[tid][n] += loss_disc;
            loss_res = loss_disc;
            cput(" disc %.17g\n", loss_disc);
        }
    }

    // Adaptive subdivision on n4 if any n4 loss occurred!
    if (n == 4 && n4_depth < N4_ADAPT_MAX && loss_by_n_thread[tid][4] > saved[4]) {
        for (int k = 0; k < 10; ++k) loss_by_n_thread[tid][k] = saved[k];
        ctrunc(cm0);
        if (CERT_ON) { cput("B 4"); cnums(al_in, be_in, 4); cput(" split 4\n"); }   // the box as received
        // Pick 2 widest dimensions among 0..3
        int d1 = 0, d2 = 1;
        double w1 = -1.0, w2 = -1.0;
        for (int i = 0; i < 4; ++i) {
            double w = be[i] - al[i];
            if (w > w1) { w2 = w1; d2 = d1; w1 = w; d1 = i; }
            else if (w > w2) { w2 = w; d2 = i; }
        }
        double m1 = 0.5 * (al[d1] + be[d1]);
        double m2 = 0.5 * (al[d2] + be[d2]);
        double sub_res = 0.0;
        for (int b1 = 0; b1 < 2; ++b1) {
            for (int b2 = 0; b2 < 2; ++b2) {
                double nal[4], nbe[4];
                for (int i = 0; i < 4; ++i) { nal[i] = al[i]; nbe[i] = be[i]; }
                if (b1 == 0) nbe[d1] = m1; else nal[d1] = m1;
                if (b2 == 0) nbe[d2] = m2; else nal[d2] = m2;
                sub_res += process(nal, nbe, 4, tid, n4_depth + 1);
            }
        }
        return sub_res;
    }

    return loss_res;
}

// ADMIN=1 (default 0): with ADAPT < 0, when the whole box gives a smaller loss than the sum over its four sub-boxes,
// keep the whole-box value (each is a valid upper bound for the same box).  Default: always the sub-box sum.
int ADMIN = 0;
double process_n2_adaptive(double al0, double be0, double al1, double be1, int depth, int tid) {
    size_t cm0 = cmark();
    const double in_al0 = al0, in_be1 = be1;   // CERT: records show the box as received
    cput("B 2 %.17g %.17g %.17g %.17g", al0, be0, al1, be1);
    al0 = std::max(al0, al1);
    be1 = std::min(be1, be0);
    if (al0 >= be0 || al1 >= be1) { cput(" empty\n"); return 0.0; }
    if (al0 + 2.0 * al1 > 1.0 + EPS) { cput(" empty\n"); return 0.0; }
    if (boxB1B2(al0, be0, al1, be1)) { cput(" b1b2\n"); return 0.0; }
    double al[2] = {al0, al1}, be[2] = {be0, be1};
    if (direct_hb(al, be, 2)) { cput(" dc %.17g\n", be1); return 0.0; }
    if (PCD && pcd_cert(al, be, 2, al[1])) { cput(" pcd %.17g\n", al1); return 0.0; }
    ctrunc(cm0);   // CERT: process() writes its own record for the (clipped) box
    if (ADAPT_DEPTH > 0 && depth < ADAPT_DEPTH) {
        double m0 = 0.5 * (al0 + be0);
        double m1 = 0.5 * (al1 + be1);
        double res = 0.0;
        res += process_n2_adaptive(al0, m0, al1, m1, depth + 1, tid);
        res += process_n2_adaptive(al0, m0, m1, be1, depth + 1, tid);
        res += process_n2_adaptive(m0, be0, al1, m1, depth + 1, tid);
        res += process_n2_adaptive(m0, be0, m1, be1, depth + 1, tid);
        return res;
    }
    double saved[10];
    for (int k = 0; k < 10; ++k) saved[k] = loss_by_n_thread[tid][k];
    size_t dmark = diag_rec[tid].size();
    double res = process(al, be, 2, tid, 0);
    if (ADAPT_DEPTH < 0 && depth < -ADAPT_DEPTH && loss_by_n_thread[tid][2] > saved[2]) {
        double after[10];
        for (int k = 0; k < 10; ++k) after[k] = loss_by_n_thread[tid][k];
        std::vector<std::array<double,10>> whole_diag;
        if (ADMIN) whole_diag.assign(diag_rec[tid].begin() + dmark, diag_rec[tid].end());
        for (int k = 0; k < 10; ++k) loss_by_n_thread[tid][k] = saved[k];
        diag_rec[tid].resize(dmark);
        ctrunc(cm0);
        if (CERT_ON) cput("B 2 %.17g %.17g %.17g %.17g split 4\n", in_al0, be0, al1, in_be1);
        double m0 = 0.5 * (al0 + be0);
        double m1 = 0.5 * (al1 + be1);
        double sub_res = 0.0;
        sub_res += process_n2_adaptive(al0, m0, al1, m1, depth + 1, tid);
        sub_res += process_n2_adaptive(al0, m0, m1, be1, depth + 1, tid);
        sub_res += process_n2_adaptive(m0, be0, al1, m1, depth + 1, tid);
        sub_res += process_n2_adaptive(m0, be0, m1, be1, depth + 1, tid);
        if (ADMIN && res < sub_res) {   // both are valid upper bounds for the same box: keep the smaller
            for (int k = 0; k < 10; ++k) loss_by_n_thread[tid][k] = after[k];
            diag_rec[tid].resize(dmark);
            diag_rec[tid].insert(diag_rec[tid].end(), whole_diag.begin(), whole_diag.end());
            return res;
        }
        return sub_res;
    }
    return res;
}

int main(int argc, char** argv) {
    if (argc < 6) {
        std::cerr << "Usage: rig7_combined r MODE USE_HB 1/HC KD [table.bin] [MAXN=6] [HB2=1] [ORD=1] [ZETA=1] [ztable.bin] [ADAPT=-3] [1/HC_DEC=200] [P3_ADAPT=4] [N4_ADAPT=3] [ROLE_REV=1]\n";
        return 1;
    }
    R_PARAM = std::atof(argv[1]);
    MODE = std::atoi(argv[2]);
    USE_HB = std::atoi(argv[3]);
    HC = 1.0 / std::atof(argv[4]);
    int KD = std::atoi(argv[5]);
    if (argc > 6 && std::string(argv[6]) != "-") {
        if (!load_table(argv[6])) { std::cerr << "Failed to load table\n"; return 1; }
    }
    if (argc > 7) MAXN = std::atoi(argv[7]);
    if (argc > 8) USE_HB2 = std::atoi(argv[8]);
    if (argc > 9) USE_EXACT_ORD = std::atoi(argv[9]);
    if (argc > 10) USE_ZETA_CERT = std::atoi(argv[10]);
    if (argc > 11 && std::string(argv[11]) != "-") {
        if (!load_ztable(argv[11])) { std::cerr << "Failed to load ztable\n"; return 1; }
    }
    if (argc > 12) ADAPT_DEPTH = std::atoi(argv[12]);
    if (argc > 13) HC_DEC = 1.0 / std::atof(argv[13]);
    if (argc > 14) P3_ADAPT_MAX = std::atoi(argv[14]);
    if (argc > 15) N4_ADAPT_MAX = std::atoi(argv[15]);
    if (argc > 16) USE_ROLE_REV = std::atoi(argv[16]);

    auto t0 = std::chrono::steady_clock::now();
    int Ni = (int)std::ceil((0.5 - R_PARAM) / HC);

    struct Task { double al0, be0, al1, be1; };
    std::vector<Task> tasks;
    for (int i = 0; i < Ni; ++i) {
        double al0 = R_PARAM + i * HC;
        double be0 = std::min(0.5, al0 + HC);
        if (al0 >= 0.5) break;
        for (int j = 0; j <= i; ++j) {
            double al1 = R_PARAM + j * HC;
            double be1 = std::min(be0, al1 + HC);
            if (al1 >= be0) break;
            if (al0 + 2.0 * al1 > 1.0 + EPS) continue;
            for (int ki = 0; ki < KD; ++ki) {
                double kal0 = al0 + ki * (be0 - al0) / KD;
                double kbe0 = al0 + (ki + 1) * (be0 - al0) / KD;
                for (int kj = 0; kj < KD; ++kj) {
                    double kal1 = al1 + kj * (be1 - al1) / KD;
                    double kbe1 = al1 + (kj + 1) * (be1 - al1) / KD;
                    if (kal1 >= kbe0) continue;
                    if (kbe1 > kbe0) kbe1 = kbe0;
                    if (kal0 + 2.0 * kal1 > 1.0 + EPS) continue;
                    tasks.push_back({kal0, kbe0, kal1, kbe1});
                }
            }
        }
    }

    std::atomic<size_t> next_idx{0};
    double thread_loss[64] = {0.0};
    if (std::getenv("DIAG")) DIAG_ON = 1;
    if (const char* e = std::getenv("ZSEARCH")) ZSEARCH = std::atoi(e);
    if (const char* e = std::getenv("R1NT")) R1NT = std::atoi(e);
    if (const char* e = std::getenv("RRZS")) RRZS = std::atoi(e);
    if (const char* e = std::getenv("RR3")) RR3 = std::atoi(e);
    if (const char* e = std::getenv("RR3C")) RR3C = std::atoi(e);
    if (const char* e = std::getenv("RR3C3")) RR3C3 = std::atoi(e);
    if (const char* e = std::getenv("RR2")) RR2 = std::atoi(e);
    if (const char* e = std::getenv("RR4CHK")) RR4CHK = std::atoi(e);
    if (const char* e = std::getenv("ZRAISE")) ZRAISE = std::atoi(e);
    if (const char* e = std::getenv("RRH")) RRH = std::atof(e);
    if (const char* e = std::getenv("RRD")) RRD = std::atoi(e);
    if (const char* e = std::getenv("RRD5")) RRD5 = std::atoi(e);
    if (const char* e = std::getenv("RR3C2")) RR3C2 = std::atoi(e);
    if (const char* e = std::getenv("RRGEN")) RRGEN = std::atoi(e);
    if (const char* e = std::getenv("BREAKDOWN")) BREAKDOWN = std::atoi(e);
    if (const char* e = std::getenv("RRMEAS")) RRMEAS = std::max(0, std::min(8, std::atoi(e)));
    if (const char* e = std::getenv("DISCK")) DISCK = std::max(0, std::min(16, std::atoi(e)));
    if (const char* e = std::getenv("PCD")) PCD = std::atoi(e);
    if (const char* e = std::getenv("TAB3")) TAB3 = std::atoi(e);
    if (const char* e = std::getenv("ADMIN")) ADMIN = std::atoi(e);
    if (const char* e = std::getenv("ZLO")) ZLO = std::atoi(e);
    if (const char* e = std::getenv("SLICEMIN")) SLICEMIN = std::atoi(e);
    if (TAB3 && TAB_N > 0) {
        for (int i = 0; i <= TAB_N; ++i)
            for (int j = 0; j < i; ++j)
                if (TAB[(size_t)i * (TAB_N + 1) + j] != TAB[(size_t)j * (TAB_N + 1) + i]) {
                    std::cerr << "TAB3 needs a table symmetric in a <-> b\n"; return 1;
                }
    }
    if (const char* e = std::getenv("PCD_W")) PCD_W = std::atof(e);
    if (const char* e = std::getenv("PCD_MAXITEMS")) PCD_MAXITEMS = std::atoi(e);
    if (const char* e = std::getenv("HB_STEP")) G_HB_STEP = std::atof(e);
    if (const char* e = std::getenv("JSTEP")) G_JSTEP = std::atof(e);
    if (const char* e = std::getenv("ZS_MIN")) ZS_MIN = std::atof(e);
    if (const char* e = std::getenv("ZS_ITERS")) ZS_ITERS = std::atoi(e);
    if (const char* e = std::getenv("NTHREADS")) NTHREADS = std::max(1, std::min(64, std::atoi(e)));
    // env TASKMOD=k:m: process only the level-2 boxes with task index % m == k.  The loss is a sum over boxes,
    // so the m partial LOSS values (and n2/n4/... parts) add up to the full run; used for resumable runs.
    int TASK_K = 0, TASK_M = 1;
    if (const char* e = std::getenv("TASKMOD")) {
        char* p = nullptr; long k = std::strtol(e, &p, 10); long m = (p && *p == ':') ? std::strtol(p + 1, nullptr, 10) : 0;
        if (m < 1 || k < 0 || k >= m) { std::cerr << "bad TASKMOD (use k:m with 0 <= k < m)\n"; return 2; }
        TASK_K = (int)k; TASK_M = (int)m;
    }
    for (int t = 0; t < 64; ++t)
        for (int k = 0; k < 10; ++k) loss_by_n_thread[t][k] = 0.0;

    // env CERT=file: write the certificate (format: CERT_SPEC_KO.md).  Settings whose choices the format does not
    // describe are refused.
    // A name ending in ".gz" is written through gzip.
    FILE* cert_out = nullptr; bool cert_pipe = false; std::mutex cert_mx;
    if (const char* cp = std::getenv("CERT")) {
        if (SLICEMIN || RR2 || RRGEN || RR3C2 || ADMIN || ADAPT_DEPTH > 0) {
            std::cerr << "CERT: SLICEMIN, RR2, RRGEN, RR3C2, ADMIN and ADAPT > 0 are not supported\n"; return 2;
        }
        std::string cps(cp);
        if (cps.size() > 3 && cps.compare(cps.size() - 3, 3, ".gz") == 0) {
            cert_out = popen(("gzip -c > '" + cps + "'").c_str(), "w"); cert_pipe = true;
        } else {
            cert_out = std::fopen(cp, "wb");
        }
        if (!cert_out) { std::cerr << "cannot write CERT " << cp << "\n"; return 2; }
        CERT_ON = 1;
        char hb[2048];
        std::snprintf(hb, sizeof hb,
            "H CERT1 r=%.17g EPS=%.17g MODE=%d HB=%d HB2=%d ORD=%d ZC=%d MAXN=%d HC=%.17g KD=%d ADAPT=%d HC_DEC=%.17g "
            "P3A=%d N4A=%d RR=%d ZS=%d ZS_MIN=%.17g ZS_ITERS=%d R1NT=%d RRZS=%d RR3=%d RR3C=%d RR3C3=%d RR4CHK=%d "
            "ZRAISE=%d PCD=%d PCD_W=%.17g PCD_MAXITEMS=%d RRH=%.17g RRD=%d RRD5=%d RRMEAS=%d DISCK=%d TAB3=%d ZLO=%d "
            "HBS=%.17g JS=%.17g HR1=%.17g table=%s ztable=%s\n",
            R_PARAM, EPS, MODE, USE_HB, USE_HB2, USE_EXACT_ORD, USE_ZETA_CERT, MAXN, HC, KD, ADAPT_DEPTH, HC_DEC,
            P3_ADAPT_MAX, N4_ADAPT_MAX, USE_ROLE_REV, ZSEARCH, ZS_MIN, ZS_ITERS, R1NT, RRZS, RR3, RR3C, RR3C3, RR4CHK,
            ZRAISE, PCD, PCD_W, PCD_MAXITEMS, RRH, RRD, RRD5, RRMEAS, DISCK, TAB3, ZLO,
            G_HB_STEP, G_JSTEP, HR1, argc > 6 ? argv[6] : "-", argc > 11 ? argv[11] : "-");
        std::fputs(hb, cert_out);
    }

    // env TASKLIST=file: process only the level-2 boxes whose task index is listed (first integer of each line).
    // env TASKLOG=file: write one line per processed box: "idx al0 be0 al1 be1 loss n2 n4 n6 n8 seconds".
    // The task indices depend only on r, 1/HC and KD.  Each box's loss is an upper bound computed independently,
    // so boxes computed with different refinement settings may be combined (box by box) into a valid total.
    std::vector<char> task_on;
    if (const char* e = std::getenv("TASKLIST")) {
        std::ifstream tf(e);
        if (!tf) { std::cerr << "cannot read TASKLIST " << e << "\n"; return 2; }
        task_on.assign(tasks.size(), 0);
        std::string line; size_t cnt = 0;
        while (std::getline(tf, line)) {
            if (line.empty() || line[0] == '#') continue;
            long v = std::strtol(line.c_str(), nullptr, 10);
            if (v >= 0 && (size_t)v < tasks.size()) { if (!task_on[v]) cnt++; task_on[v] = 1; }
        }
        std::cerr << "TASKLIST: " << cnt << " of " << tasks.size() << " boxes\n";
    }
    const char* tasklog_path = std::getenv("TASKLOG");
    std::vector<std::vector<std::array<double, 11>>> task_rec(NTHREADS);

    auto worker = [&](int tid) {
        double loc = 0.0;
        while (true) {
            size_t idx = next_idx.fetch_add(1);
            if (idx >= tasks.size()) break;
            if ((int)(idx % (size_t)TASK_M) != TASK_K) continue;
            if (!task_on.empty() && !task_on[idx]) continue;
            const auto& tk = tasks[idx];
            double before[10];
            for (int k = 0; k < 10; ++k) before[k] = loss_by_n_thread[tid][k];
            auto tt0 = std::chrono::steady_clock::now();
            if (CERT_ON) { tl_cert.clear(); cput("T %zu %.17g %.17g %.17g %.17g\n", idx, tk.al0, tk.be0, tk.al1, tk.be1); }
            double l = process_n2_adaptive(tk.al0, tk.be0, tk.al1, tk.be1, 0, tid);
            if (CERT_ON) {
                cput("TE %zu %.17g\n", idx, l);
                std::lock_guard<std::mutex> lk(cert_mx);
                std::fwrite(tl_cert.data(), 1, tl_cert.size(), cert_out);
                tl_cert.clear();
            }
            double tsec = std::chrono::duration<double>(std::chrono::steady_clock::now() - tt0).count();
            loc += l;
            if (tasklog_path)
                task_rec[tid].push_back({(double)idx, tk.al0, tk.be0, tk.al1, tk.be1, l,
                                         loss_by_n_thread[tid][2] - before[2], loss_by_n_thread[tid][4] - before[4],
                                         loss_by_n_thread[tid][6] - before[6], loss_by_n_thread[tid][8] - before[8], tsec});
        }
        thread_loss[tid] = loc;
    };

    std::vector<std::thread> ths;
    for (int t = 0; t < NTHREADS; ++t) ths.emplace_back(worker, t);
    for (auto& th : ths) th.join();

    double total_loss = 0.0;
    double nsum[10] = {0};
    for (int t = 0; t < NTHREADS; ++t) { total_loss += thread_loss[t]; for (int k = 0; k < 10; ++k) nsum[k] += loss_by_n_thread[t][k]; }
    if (cert_out) {
        int rc = cert_pipe ? pclose(cert_out) : std::fclose(cert_out);
        if (rc != 0) { std::cerr << "CERT: error while closing the output\n"; return 3; }
    }
    if (const char* dp = std::getenv("DIAG")) {
        std::ofstream df(dp);
        df.precision(10);
        for (int t = 0; t < NTHREADS; ++t) for (auto& a : diag_rec[t]) {
            for (int k = 0; k < 10; ++k) df << a[k] << (k == 9 ? '\n' : ' ');
        }
    }
    if (tasklog_path) {
        std::vector<std::array<double, 11>> all;
        for (int t = 0; t < NTHREADS; ++t) all.insert(all.end(), task_rec[t].begin(), task_rec[t].end());
        std::sort(all.begin(), all.end(), [](const std::array<double, 11>& a, const std::array<double, 11>& b) { return a[0] < b[0]; });
        std::ofstream lf(tasklog_path);
        lf.precision(12);
        for (auto& a : all) {
            lf << (long)a[0];
            for (int k = 1; k < 11; ++k) lf << ' ' << a[k];
            lf << '\n';
        }
    }
    auto t1 = std::chrono::steady_clock::now();
    double secs = std::chrono::duration<double>(t1 - t0).count();

    std::cout << std::fixed << std::setprecision((TASK_M > 1 || !task_on.empty()) ? 10 : 6)   // partial runs: more digits for summing
              << "r=" << R_PARAM << " MODE=" << MODE << " HB=" << USE_HB
              << " HB2=" << USE_HB2 << " ORD=" << USE_EXACT_ORD << " ZC=" << USE_ZETA_CERT
              << " MAXN=" << MAXN << " 1/HC=" << (int)std::round(1.0/HC) << " KD=" << KD
              << " ADAPT=" << ADAPT_DEPTH << " P3A=" << P3_ADAPT_MAX
              << " N4A=" << N4_ADAPT_MAX << " RR=" << USE_ROLE_REV
              << " ZS=" << ZSEARCH << " R1NT=" << R1NT << " RRZS=" << RRZS
              << " HBS=" << G_HB_STEP << " JS=" << G_JSTEP << (RR3 ? "" : " RR3=0") << (RR4CHK ? " RR4CHK=1" : "") << (RR3C ? " RR3C=1" : "") << (RR3C3 ? " RR3C3=1" : "") << (RR2 ? " RR2=1" : "") << (ZRAISE ? " ZRAISE=1" : "") << (PCD ? " PCD=1" : "") << (RRH != 0.02 ? " RRH=" + std::to_string(RRH) : std::string()) << (RRD != 2 ? " RRD=" + std::to_string(RRD) : std::string()) << (RRD5 != 1 ? " RRD5=" + std::to_string(RRD5) : std::string()) << (RR3C2 ? " RR3C2=1" : "") << (RRGEN ? " RRGEN=1" : "") << (RRMEAS ? " RRMEAS=" + std::to_string(RRMEAS) : std::string()) << (DISCK ? " DISCK=" + std::to_string(DISCK) : std::string()) << (TAB3 ? " TAB3=1" : "") << (ADMIN ? " ADMIN=1" : "") << (ZLO ? " ZLO=1" : " ZLO=0(old-range)") << (SLICEMIN ? " SLICEMIN=1" : "")
              << (TASK_M > 1 ? " TASKMOD=" + std::to_string(TASK_K) + ":" + std::to_string(TASK_M) : std::string())
              << (task_on.empty() ? std::string() : std::string(" TASKLIST"))
              << " LOSS=" << total_loss << " [n2=" << nsum[2]
              << " n4=" << nsum[4]
              << " n6=" << nsum[6]
              << " n8=" << nsum[8] << "]";
    if (BREAKDOWN)
        std::cout << " {inside n4: rr3=" << nsum[3] << " of which rr3c=" << nsum[5]
                  << "; 4D-RR composite=" << nsum[7] << "}";
    std::cout << " (" << std::fixed << std::setprecision(2) << secs << "s)" << std::endl;
    return 0;
}
