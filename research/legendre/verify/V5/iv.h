// Outward-rounded interval arithmetic. All operations assume the thread's rounding mode is FE_UPWARD
// (set by iv_init() at the start of every thread). Lower ends are computed as -(upper bound of the negation).
// Build with -frounding-math -ffp-contract=off (no -ffast-math).
#pragma once
#include <cfenv>
#include <cstdio>
#include <cstdlib>
#include <algorithm>

struct I { double lo, hi; };

static inline void iv_init() {
    if (std::fesetround(FE_UPWARD) != 0 || std::fegetround() != FE_UPWARD) { std::fprintf(stderr, "cannot set FE_UPWARD\n"); std::abort(); }
}
static inline void iv_check() { if (std::fegetround() != FE_UPWARD) { std::fprintf(stderr, "rounding mode lost\n"); std::abort(); } }

// exact integer p/q (|p|,|q| < 2^53, q > 0)
static inline I rat(long long p, long long q) {
    volatile double P = (double)p, Q = (double)q;
    double hi = P / Q;
    volatile double mP = -(double)p;
    double lo = -(mP / Q);
    return {lo, hi};
}
static inline I ival(long long p) { return {(double)p, (double)p}; }

static inline I operator+(I a, I b) { volatile double t = (-a.lo) - b.lo; return {-t, a.hi + b.hi}; }
static inline I operator-(I a, I b) { volatile double t = (-a.lo) + b.hi; return {-t, a.hi - b.lo}; }
static inline I operator-(I a) { return {-a.hi, -a.lo}; }
static inline I operator*(I a, I b) {
    double h = std::max(std::max(a.lo * b.lo, a.lo * b.hi), std::max(a.hi * b.lo, a.hi * b.hi));
    double na = -a.lo, nb = -a.hi;
    double l = std::max(std::max(na * b.lo, na * b.hi), std::max(nb * b.lo, nb * b.hi));
    return {-l, h};
}
// division by an interval not containing 0
static inline I operator/(I a, I b) {
    if (b.lo <= 0.0 && b.hi >= 0.0) { std::fprintf(stderr, "div by interval containing 0\n"); std::abort(); }
    double h = std::max(std::max(a.lo / b.lo, a.lo / b.hi), std::max(a.hi / b.lo, a.hi / b.hi));
    double na = -a.lo, nb = -a.hi;
    double l = std::max(std::max(na / b.lo, na / b.hi), std::max(nb / b.lo, nb / b.hi));
    return {-l, h};
}
