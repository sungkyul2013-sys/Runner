// Free-surface liquid at the scale of a drop: weakly compressible SPH with physical viscosity and
// surface tension (Akinci 2013 cohesion + curvature). Units: millimetres, milliseconds, milligrams.
// g++ -O3 -march=native -ffast-math -fopenmp -shared -fPIC blood.cpp -o blood.so
#include <vector>
#include <cmath>
#include <algorithm>
#include <cstring>
#include <omp.h>
typedef float R;
struct Par { R d, H, rho0, c, mu, gam, g, wall, fric, adh, zwall, damp; };
static const R PI = 3.14159265f;
struct Grid {
  R H, x0, y0, z0; int nx, ny, nz; std::vector<int> cs, id, cell;
  void build(const R* X, int n, R h) {
    H = h; R lo[3] = {1e9f,1e9f,1e9f}, hi[3] = {-1e9f,-1e9f,-1e9f};
    for (int i = 0; i < n; i++) for (int k = 0; k < 3; k++) { lo[k] = std::min(lo[k], X[3*i+k]); hi[k] = std::max(hi[k], X[3*i+k]); }
    x0 = lo[0]-H; y0 = lo[1]-H; z0 = lo[2]-H; nx = int((hi[0]-x0)/H)+3; ny = int((hi[1]-y0)/H)+3; nz = int((hi[2]-z0)/H)+3;
    size_t m = (size_t)nx*ny*nz; cs.assign(m+1, 0); id.resize(n); cell.resize(n);
    #pragma omp parallel for
    for (int i = 0; i < n; i++) cell[i] = at(X+3*i);
    for (int i = 0; i < n; i++) cs[cell[i]+1]++;
    for (size_t i = 0; i < m; i++) cs[i+1] += cs[i];
    std::vector<int> q(cs.begin(), cs.end()-1); for (int i = 0; i < n; i++) id[q[cell[i]]++] = i;
  }
  int at(const R* x) const { return (int((x[2]-z0)/H)*ny + int((x[1]-y0)/H))*nx + int((x[0]-x0)/H); }
};
template<class F> static inline void near(const Grid& G, const R* X, const R* x, R H2, F f) {
  int a = int((x[0]-G.x0)/G.H), b = int((x[1]-G.y0)/G.H), c = int((x[2]-G.z0)/G.H);
  for (int k = std::max(0,c-1); k <= std::min(G.nz-1,c+1); k++) for (int j = std::max(0,b-1); j <= std::min(G.ny-1,b+1); j++) {
    int i0 = std::max(0,a-1), i1 = std::min(G.nx-1,a+1); int r = (k*G.ny+j)*G.nx;
    for (int q = G.cs[r+i0]; q < G.cs[r+i1+1]; q++) { int o = G.id[q]; R dx = x[0]-X[3*o], dy = x[1]-X[3*o+1], dz = x[2]-X[3*o+2], r2 = dx*dx+dy*dy+dz*dz; if (r2 < H2) f(o, dx, dy, dz, r2); }
  }
}
extern "C" {
// advance n particles by `steps` steps. stuck[i] = 1: soaked into the paper and fixed.
void advance(R* X, R* V, unsigned char* stuck, int n, int steps, R dt, const Par* p_, const R* rough, int rn, R rstep) {
  Par p = *p_; const R H = p.H, H2 = H*H, iH = 1/H, m = p.rho0*p.d*p.d*p.d, k3 = 8.f/(PI*H*H*H), k4 = k3/H, B = p.rho0*p.c*p.c/7.f, eps = 1e-10f;
  typedef std::vector<R> VR; VR x(n), y(n), z(n), vx(n), vy(n), vz(n), rho(n), ir(n), pr(n), nx(n), ny(n), nz(n), ax(n), ay(n), az(n), T(3*(size_t)n); std::vector<unsigned char> sb(n); Grid G; std::vector<size_t> ls(n+1); std::vector<int> nb; const R HV = 1.17f*H, HV2 = HV*HV; const int EVERY = 5;
  R lat = 0; for (int a = -3; a <= 3; a++) for (int b = -3; b <= 3; b++) for (int c = -3; c <= 3; c++) { R q = p.d*std::sqrt(R(a*a+b*b+c*c))/H; if (q < 1) lat += p.d*p.d*p.d*8.f/(PI*H*H*H)*(q < .5f ? 6*(q*q*q-q*q)+1 : 2*(1-q)*(1-q)*(1-q)); }
  const R LN = m/lat, art = m*.035f*p.c*H*2, mu2 = m*2*p.mu;
  for (int s = 0; s < steps; s++) {
    if (s % EVERY == 0) {
      if (s) 
      #pragma omp parallel for
      for (int i = 0; i < n; i++) { X[3*i] = x[i]; X[3*i+1] = y[i]; X[3*i+2] = z[i]; V[3*i] = vx[i]; V[3*i+1] = vy[i]; V[3*i+2] = vz[i]; }
      G.build(X, n, HV);
      if (s % 50 == 0) {   // keep memory order close to space order
        #pragma omp parallel for
        for (int i = 0; i < n; i++) { int o = G.id[i]; memcpy(&T[3*(size_t)i], X+3*o, 12); sb[i] = stuck[o]; }
        memcpy(X, T.data(), 12*(size_t)n); memcpy(stuck, sb.data(), n);
        #pragma omp parallel for
        for (int i = 0; i < n; i++) memcpy(&T[3*(size_t)i], V+3*G.id[i], 12);
        memcpy(V, T.data(), 12*(size_t)n); G.build(X, n, HV);
      }
      #pragma omp parallel for
      for (int i = 0; i < n; i++) { x[i] = X[3*i]; y[i] = X[3*i+1]; z[i] = X[3*i+2]; vx[i] = V[3*i]; vy[i] = V[3*i+1]; vz[i] = V[3*i+2]; }
      std::vector<int> cnt(n);
      #pragma omp parallel for schedule(dynamic,2048)
      for (int i = 0; i < n; i++) { int c = 0; near(G, X, X+3*i, HV2, [&](int j, R, R, R, R) { c += j != i; }); cnt[i] = c; }
      ls[0] = 0; for (int i = 0; i < n; i++) ls[i+1] = ls[i]+cnt[i]; nb.resize(ls[n]);
      #pragma omp parallel for schedule(dynamic,2048)
      for (int i = 0; i < n; i++) { size_t q = ls[i]; near(G, X, X+3*i, HV2, [&](int j, R, R, R, R) { if (j != i) nb[q++] = j; }); }
    }
    #pragma omp parallel
    {
    #pragma omp for schedule(dynamic,1024)
    for (int i = 0; i < n; i++) {
      const int* q = nb.data()+ls[i]; const int k = ls[i+1]-ls[i]; const R xi = x[i], yi = y[i], zi = z[i]; R w = 1.f;
      #pragma omp simd reduction(+:w)
      for (int t = 0; t < k; t++) { const int j = q[t]; R dx = xi-x[j], dy = yi-y[j], dz = zi-z[j], r = std::sqrt(dx*dx+dy*dy+dz*dz+eps)*iH; R a = std::max(0.f, 1-r), b = std::max(0.f, .5f-r); w += 2*a*a*a-8*b*b*b; }
      R wl = 0; R h = zi-p.zwall; if (p.wall > 0 && h < H) { R t = 1-h*iH; wl = .5f*t*t*(.35f+.65f*t); } rho[i] = LN*k3*w + p.rho0*wl; ir[i] = 1/rho[i]; R e = rho[i]/p.rho0, e2 = e*e; pr[i] = std::max(0.f, B*(e2*e2*e2*e-1))*ir[i]*ir[i];
    }
    #pragma omp for schedule(dynamic,1024)
    for (int i = 0; i < n; i++) {
      const int* q = nb.data()+ls[i]; const int k = ls[i+1]-ls[i]; const R xi = x[i], yi = y[i], zi = z[i]; R a0 = 0, b0 = 0, c0 = 0; const R f0 = H*m*k4;
      #pragma omp simd reduction(+:a0,b0,c0)
      for (int t = 0; t < k; t++) { const int j = q[t]; R dx = xi-x[j], dy = yi-y[j], dz = zi-z[j], r = std::sqrt(dx*dx+dy*dy+dz*dz+eps), u = r*iH; R a = std::max(0.f, 1-u), b = std::max(0.f, .5f-u); R f = f0*ir[j]*(24*b*b-6*a*a)/r; a0 += f*dx; b0 += f*dy; c0 += f*dz; }
      nx[i] = a0; ny[i] = b0; nz[i] = c0;
    }
    #pragma omp for schedule(dynamic,1024)
    for (int i = 0; i < n; i++) {
      if (stuck[i]) { ax[i] = ay[i] = az[i] = 0; continue; }
      const int* q = nb.data()+ls[i]; const int k = ls[i+1]-ls[i]; const R xi = x[i], yi = y[i], zi = z[i], ui = vx[i], vi = vy[i], wi = vz[i], pi = pr[i], ri = rho[i], iri = ir[i], n0 = nx[i], n1 = ny[i], n2 = nz[i]; R a0 = 0, b0 = 0, c0 = 0;
      #pragma omp simd reduction(+:a0,b0,c0)
      for (int t = 0; t < k; t++) {
        const int j = q[t]; R dx = xi-x[j], dy = yi-y[j], dz = zi-z[j], r2 = dx*dx+dy*dy+dz*dz+eps, r = std::sqrt(r2), u = r*iH, in = u < 1.f ? 1.f : 0.f; R a = std::max(0.f, 1-u), b = std::max(0.f, .5f-u); R g = k4*(24*b*b-6*a*a)/r;
        R ux = ui-vx[j], uy = vi-vy[j], uz = wi-vz[j], vr = ux*dx+uy*dy+uz*dz; R K = in*2*p.rho0/(ri+rho[j]); R au = a*u, c3 = 64*au*au*au, co = u > .5f ? c3 : 2*c3-1.f;
        R f = -m*(pi+pr[j])*g + (vr < 0 ? art*vr/(r2+.01f*H2)/(ri+rho[j])*g : 0.f) - p.gam*co/r*K; R vs = mu2*iri*ir[j]*g, kk = -.05f*p.gam*K;
        a0 += f*dx + vs*ux + kk*(n0-nx[j]); b0 += f*dy + vs*uy + kk*(n1-ny[j]); c0 += f*dz + vs*uz + kk*(n2-nz[j]);
      }
      R h = zi-p.zwall; c0 -= p.g; if (p.wall > 0 && h < H) { R e = h/(.5f*p.d); if (e < 1) c0 += p.wall*(1-e); if (e > 1) c0 -= p.adh*(1-h*iH); }
      ax[i] = a0; ay[i] = b0; az[i] = c0;
    }
    #pragma omp for
    for (int i = 0; i < n; i++) {
      if (stuck[i]) continue; const R am = 6*p.c*p.c/H; R an = std::sqrt(ax[i]*ax[i]+ay[i]*ay[i]+az[i]*az[i]); R q = dt*(an > am ? am/an : 1.f); vx[i] += q*ax[i]; vy[i] += q*ay[i]; vz[i] += q*az[i]; R h = z[i]-p.zwall;
      if (p.wall > 0 && h < 1.3f*p.d) { R f = p.fric; if (rough) { int a = ((int)std::floor(x[i]/rstep)%rn+rn)%rn, b = ((int)std::floor(y[i]/rstep)%rn+rn)%rn; f *= rough[b*rn+a]; } R e = std::exp(-dt*f*(1.3f-h/p.d)); vx[i] *= e; vy[i] *= e; if (vz[i] > 0) vz[i] *= std::sqrt(e); }
      x[i] += dt*vx[i]; y[i] += dt*vy[i]; z[i] += dt*vz[i]; if (p.wall > 0 && z[i] < p.zwall+.05f*p.d) { z[i] = p.zwall+.05f*p.d; if (vz[i] < 0) vz[i] = 0; }
    }
    }
  }
  for (int i = 0; i < n; i++) { X[3*i] = x[i]; X[3*i+1] = y[i]; X[3*i+2] = z[i]; V[3*i] = vx[i]; V[3*i+1] = vy[i]; V[3*i+2] = vz[i]; }
}
// Zhu-Bridson / Yu-Turk surface: anisotropic kernels splatted to a grid (nx,ny,nz, cell s, origin o). lam: position smoothing, kr: flattest allowed ratio
void splat(const R* X, int n, R d, R* F, int nx, int ny, int nz, R s, const R* o, R lam, R kr, R hs) {
  R r = 2.6f*d, r2 = r*r; Grid G; G.build(X, n, r); std::vector<R> Y(3*(size_t)n), Q(9*(size_t)n), E(n);
  #pragma omp parallel for schedule(dynamic,2048)
  for (int i = 0; i < n; i++) {
    double w = 0, mx = 0, my = 0, mz = 0; int cnt = 0; near(G, X, X+3*i, r2, [&](int j, R, R, R, R q2) { double t = 1-std::pow(std::sqrt(q2)/r, 3); w += t; mx += t*X[3*j]; my += t*X[3*j+1]; mz += t*X[3*j+2]; cnt++; }); mx /= w; my /= w; mz /= w;
    double C[3][3] = {{0,0,0},{0,0,0},{0,0,0}}; near(G, X, X+3*i, r2, [&](int j, R, R, R, R q2) { double t = 1-std::pow(std::sqrt(q2)/r, 3), a = X[3*j]-mx, b = X[3*j+1]-my, c = X[3*j+2]-mz; C[0][0] += t*a*a; C[0][1] += t*a*b; C[0][2] += t*a*c; C[1][1] += t*b*b; C[1][2] += t*b*c; C[2][2] += t*c*c; });
    C[1][0] = C[0][1]; C[2][0] = C[0][2]; C[2][1] = C[1][2]; for (auto& a : C) for (double& b : a) b /= w;
    double Vv[3][3] = {{1,0,0},{0,1,0},{0,0,1}};
    for (int it = 0; it < 12; it++) for (int a = 0; a < 2; a++) for (int b = a+1; b < 3; b++) { if (std::fabs(C[a][b]) < 1e-14) continue; double th = (C[b][b]-C[a][a])/(2*C[a][b]), t = (th >= 0 ? 1 : -1)/(std::fabs(th)+std::sqrt(th*th+1)), c = 1/std::sqrt(t*t+1), q = t*c; for (int k = 0; k < 3; k++) { double u = C[k][a], v = C[k][b]; C[k][a] = c*u-q*v; C[k][b] = q*u+c*v; } for (int k = 0; k < 3; k++) { double u = C[a][k], v = C[b][k]; C[a][k] = c*u-q*v; C[b][k] = q*u+c*v; } for (int k = 0; k < 3; k++) { double u = Vv[k][a], v = Vv[k][b]; Vv[k][a] = c*u-q*v; Vv[k][b] = q*u+c*v; } }
    double e[3] = {std::sqrt(std::max(C[0][0],1e-12)), std::sqrt(std::max(C[1][1],1e-12)), std::sqrt(std::max(C[2][2],1e-12))}; double em = std::max(e[0], std::max(e[1], e[2]));
    if (cnt < 9) { e[0] = e[1] = e[2] = 1; } else { for (double& q : e) q = std::max(q, em/kr); double v = std::cbrt(e[0]*e[1]*e[2]); for (double& q : e) q /= v; }
    R L = cnt < 6 ? 0.f : lam; Y[3*i] = X[3*i]*(1-L)+mx*L; Y[3*i+1] = X[3*i+1]*(1-L)+my*L; Y[3*i+2] = X[3*i+2]*(1-L)+mz*L; E[i] = hs*std::max(e[0], std::max(e[1], e[2]));
    for (int a = 0; a < 3; a++) for (int b = 0; b < 3; b++) { double t = 0; for (int k = 0; k < 3; k++) t += Vv[a][k]*Vv[b][k]/e[k]; Q[9*(size_t)i+3*a+b] = t/hs; }
  }
  const R vol = d*d*d, sg = 8.f/(PI*hs*hs*hs);
  #pragma omp parallel
  { int T = omp_get_num_threads(), me = omp_get_thread_num(); int z0 = (long long)nz*me/T, z1 = (long long)nz*(me+1)/T;
    for (int i = 0; i < n; i++) { const R* y = &Y[3*i]; R e = E[i]; int c0 = std::max(z0, (int)std::ceil((y[2]-e-o[2])/s)), c1 = std::min(z1-1, (int)std::floor((y[2]+e-o[2])/s)); if (c0 > c1) continue;
      int b0 = std::max(0, (int)std::ceil((y[1]-e-o[1])/s)), b1 = std::min(ny-1, (int)std::floor((y[1]+e-o[1])/s)), a0 = std::max(0, (int)std::ceil((y[0]-e-o[0])/s)), a1 = std::min(nx-1, (int)std::floor((y[0]+e-o[0])/s)); const R* q = &Q[9*(size_t)i];
      for (int c = c0; c <= c1; c++) for (int b = b0; b <= b1; b++) for (int a = a0; a <= a1; a++) { R dx = o[0]+a*s-y[0], dy = o[1]+b*s-y[1], dz = o[2]+c*s-y[2]; R u = q[0]*dx+q[1]*dy+q[2]*dz, v = q[3]*dx+q[4]*dy+q[5]*dz, w = q[6]*dx+q[7]*dy+q[8]*dz, r2_ = u*u+v*v+w*w; if (r2_ >= 1) continue; R t = std::sqrt(r2_); F[((size_t)c*ny+b)*nx+a] += vol*sg*(t < .5f ? 6*(t*t*t-t*t)+1 : 2*(1-t)*(1-t)*(1-t)); } } }
}
}
