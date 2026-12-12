// chk2.cpp -- independent checker for the CERT1 sieve certificate (task V1, second version).
// Written only from CERT_SPEC_KO.md (version of commit 26cd99e) and R048_PROOF_KO.md.
// It does not use src/rr3d_ext.cpp, original/*, or scripts/cert_read.py.
//
// Changes from chk.cpp (first version), following CERT_SPEC 26cd99e:
//  * 7: grid snapping. A number within 1e-15 of k/2000 means exactly k/2000. All exponents are held in
//    units of 1/2000 ("scaled"), so grid values are exact integers in double. Every other number is the
//    exact rational of its double, enclosed by directed rounding. Table cells are closed; a range with
//    nonempty interior needs only the cells that meet it in positive area.
//  * 7: every judgement uses the margin EPS/2 (no other tolerance, no relaxation levels).
//  * 7: a gap left after snapping is closed by widening the piece that touches it to the parent's end;
//    that piece (with its whole sub-tree) is checked again on the widened interval.
//  * 5.2: Heath-Brown single- and two-factor procedures exactly as written in the spec.
//  * 4.3: S5 / GX `empty` judged with beta_I; no point mass for cofactor 1 in the 6.3 loss.
//  * 7 (b9f5f1e): split HB pieces whose upper end is <= EPS are kept (DROP=1 drops them, for comparison only).
//  * 7: closed cells also for a segment or a point: it is covered when each of its points lies in a certified cell.
//  * 7: "R full" with z below beta_I/2 (z is the double half of the double b_I, b_I snapped) is a gap
//    (z, beta_I/2]; the full term is widened to beta_I/2 and judged there.
//  * 8: box digest and content digest as defined (lines "idx md5" in index order).
// Diagnostic only, off by default: CELLTOL=t shrinks every table query by t (scaled), like chk.cpp's cell tolerance,
// and counts the queries that pass only because of it. Not part of the spec.
//
// Build: g++ -O2 -march=native -ffp-contract=off -std=c++17 -pthread -o chk2 chk2.cpp -lz -lcrypto -lquadmath
#include <bits/stdc++.h>
#include <zlib.h>
#include <openssl/evp.h>
using namespace std;
typedef __float128 q128;

// ------------------------------------------------------------ directed rounding
static inline double nd(double x){ return nextafter(x, -INFINITY); }
static inline double nu(double x){ return nextafter(x,  INFINITY); }
static inline void two_sum(double a,double b,double&s,double&e){ s=a+b; double bb=s-a; e=(a-(s-bb))+(b-bb); }
static inline double add_dn(double a,double b){ double s,e; two_sum(a,b,s,e); return e<0? nd(s):s; }
static inline double add_up(double a,double b){ double s,e; two_sum(a,b,s,e); return e>0? nu(s):s; }
static inline double sub_dn(double a,double b){ return add_dn(a,-b); }
static inline double sub_up(double a,double b){ return add_up(a,-b); }
static inline double mul_dn(double a,double b){ double p=a*b; double e=fma(a,b,-p); return e<0? nd(p):p; }
static inline double mul_up(double a,double b){ double p=a*b; double e=fma(a,b,-p); return e>0? nu(p):p; }
static inline double div_dn(double a,double b){ double q=a/b; double r=fma(-q,b,a); return r<0? nd(q):q; } // b>0
static inline double div_up(double a,double b){ double q=a/b; double r=fma(-q,b,a); return r>0? nu(q):q; } // b>0
static inline double log_up(double x){ double l=log(x); return l + fabs(l)*1e-15 + 1e-300; }

struct Rng { double lo, hi; };
static inline Rng radd(Rng a, Rng b){ return {add_dn(a.lo,b.lo), add_up(a.hi,b.hi)}; }

// ------------------------------------------------------------ scale and constants (scaled units: 1 = 1/2000)
static const double SC = 2000.0;
static const double ONE=2000, HALF=1000, QUART=500, THREEQ=1500;
static const double RS = 96;            // r = 0.048 = 96/2000 (a grid point, spec 7)
static double EPS0 = 1e-9;              // program's EPS (unscaled), from the header
static double EPSP = 1e-6;              // checker margin EPS/2, scaled
static double EPSF = 2e-6;              // program's EPS, scaled, rounded up (p75 nontrivial guard)
static double EPSF_dn = 2e-6;           // program's EPS, scaled, rounded down (5.2: dropping pieces with upper end <= EPS)
static double C_HALF_mE_lo, C_34_mE_lo, C_QR_mE_lo, C_HMR_mE_lo, C_HMR_pE_hi, C_HPR_mE_lo, C_R8, C_RmE_lo, C_06_up, C_QpE_hi;
static void init_consts(){
  EPSP = mul_dn(EPS0, SC)*0.5;   // a fixed positive margin, <= EPS/2
  EPSF = mul_up(EPS0, SC);
  EPSF_dn = mul_dn(EPS0, SC);
  C_HALF_mE_lo = sub_dn(HALF, EPSP);
  C_34_mE_lo   = sub_dn(THREEQ, EPSP);
  C_QR_mE_lo   = sub_dn(QUART+RS, EPSP);
  C_HMR_mE_lo  = sub_dn(HALF-RS, EPSP);
  C_HMR_pE_hi  = add_up(HALF-RS, EPSP);
  C_HPR_mE_lo  = sub_dn(HALF+RS, EPSP);
  C_R8 = 8.0*RS;
  C_RmE_lo = sub_dn(RS, EPSP);
  C_06_up = nu(0.6);
  C_QpE_hi = add_up(QUART, EPSP);
}
static inline double UL(double X){ return div_dn(X,SC); }   // scaled -> unscaled, lower
static inline double UH(double X){ return div_up(X,SC); }   // scaled -> unscaled, upper

// ------------------------------------------------------------ coordinates
// exact value v (scaled, as binary128: exact for any double times 2000 and for k), and a double enclosure
struct Cd { q128 v=0; double lo=0, hi=0; double raw=0; bool snap=false; };
static Cd cd_of_q(q128 v){
  Cd c; c.v=v; double d=(double)v;
  c.lo = ((q128)d<=v)? d : nd(d);
  c.hi = ((q128)d>=v)? d : nu(d);
  return c;
}
struct SnapCount { long parsed=0, snapped=0, snappedMoved=0, near=0; };
// 1e-15 and 1e-12 times 2000, as binary128 (2e-12 and 2e-9 are not exact in binary; compare 2000|x-k/2000| with 2000*1e-15 computed in binary128)
static const q128 TH15 = (q128)2000 * (q128)1 / (q128)1000000000000000LL;
static const q128 TH12 = (q128)2000 * (q128)1 / (q128)1000000000000LL;
static Cd cd_parse(const char* s, SnapCount* sc){
  double x=strtod(s,nullptr);
  q128 X=(q128)x*(q128)2000;              // exact (53+11 bits)
  q128 k=(q128)llround((double)X);
  q128 d=X-k; if(d<0) d=-d;               // = 2000 |x - k/2000|, exact
  if(sc) sc->parsed++;
  if(d <= TH15 && k>=0 && k<=2000){ if(sc){ sc->snapped++; if(d!=0) sc->snappedMoved++; } Cd c; c.v=k; c.lo=c.hi=(double)k; c.raw=x; c.snap=true; return c; }
  if(sc && d < TH12) sc->near++;           // 1e-15 < |x - k/2000| < 1e-12
  Cd c=cd_of_q(X); c.raw=x; return c;
}
static inline bool operator<(const Cd&a,const Cd&b){ return a.v<b.v; }
static inline bool ceq(const Cd&a,const Cd&b){ return a.v==b.v; }
static inline Cd cmin(const Cd&a,const Cd&b){ return a.v<=b.v? a:b; }
static inline Cd cmax(const Cd&a,const Cd&b){ return a.v>=b.v? a:b; }
static Cd cd_half(const Cd&a){ return cd_of_q(a.v/2); }    // exact
static string cdstr(const Cd&a){ char b[64]; snprintf(b,sizeof b,"%.17g", (double)(a.v/2000)); return b; }

// ------------------------------------------------------------ tables (closed cells, scaled indices)
// diagnostic only (CELLTOL env, scaled): shrink every query by this much, like the old checker's cell tolerance; off by default
static double OPT_CELLTOL=0; static atomic<long> g_flip{0}; static atomic<long> g_degen[2];
struct Table {
  int N=0; double r=0; int kit=0; vector<uint8_t> v; vector<int> zc;
  bool load(const string& path){
    FILE* f=fopen(path.c_str(),"rb"); if(!f) return false;
    if(fread(&N,4,1,f)!=1||fread(&r,8,1,f)!=1||fread(&kit,4,1,f)!=1){fclose(f);return false;}
    size_t M=(size_t)(N+1)*(N+1); v.resize(M); if(fread(v.data(),1,M,f)!=M){fclose(f);return false;} fclose(f);
    zc.assign((size_t)(N+1)*(N+2),0);
    for(int i=0;i<=N;i++){ int* z=&zc[(size_t)i*(N+2)]; z[0]=0; for(int j=0;j<=N;j++) z[j+1]=z[j]+(v[(size_t)i*(N+1)+j]?0:1); }
    return true;
  }
  inline bool cell(int i,int j) const { return v[(size_t)i*(N+1)+j]!=0; }
  // cell (i,j) = [i,i+1] x [j,j+1] (scaled, N = 2000). Needed: all cells covering {a in A, b in B, 1-a-b in C}.
  bool ok(Rng A, Rng B, Rng C) const {
    if(A.hi<A.lo||B.hi<B.lo||C.hi<C.lo) return true; // empty set
    if(OPT_CELLTOL>0){
      if(ok2(A,B,C)) return true;
      Rng a=A,b=B,c=C; double t=OPT_CELLTOL; a.lo+=t;a.hi-=t;b.lo+=t;b.hi-=t;c.lo+=t;c.hi-=t;
      bool r = (a.hi<a.lo||b.hi<b.lo||c.hi<c.lo) || ok2(a,b,c);
      if(r){ g_flip++; if(getenv("FLIPLOG")) fprintf(stderr,"FLIP A[%.17g,%.17g] B[%.17g,%.17g] C[%.17g,%.17g]\n",A.lo,A.hi,B.lo,B.hi,C.lo,C.hi); }
      return r;
    }
    return ok2(A,B,C);
  }
  // closed cells (spec 7): a set of measure zero is covered when each of its points lies in some certified closed cell.
  bool cellIn(long i,long j) const { return i>=0&&j>=0&&i<=N&&j<=N&&cell((int)i,(int)j); }
  // vertical segment {a} x [bl,bh] inside column i: cells meeting it in positive length (or, for a point, the cells holding it)
  bool colCovers(long i,double bl,double bh) const {
    if(bl<bh){ for(long j=(long)floor(bl); (double)j<bh; j++){ if((double)(j+1)<=bl) continue; if(!cellIn(i,j)) return false; } return true; }
    long j=(long)floor(bl); if(cellIn(i,j)) return true; if((double)j==bl && cellIn(i,j-1)) return true; return false;
  }
  // returns 1 covered, 0 not covered, -1 not an exact degenerate case (caller uses the inclusive rule)
  int degenerate(double alo,double ahi,double blo,double bhi,double Slo,double Shi) const {
    auto cols=[&](double a,vector<long>&c){ long i=(long)floor(a); c.push_back(i); if((double)i==a) c.push_back(i-1); };
    if(alo==ahi){ double a=alo; double bl=max(blo,sub_dn(Slo,a)), bh=min(bhi,sub_up(Shi,a)); if(bl>bh) return 1;
      vector<long> c; cols(a,c); for(long i:c) if(colCovers(i,bl,bh)) return 1; return 0; }
    if(blo==bhi){ double b=blo; double al=max(alo,sub_dn(Slo,b)), ah=min(ahi,sub_up(Shi,b)); if(al>ah) return 1;
      vector<long> c; cols(b,c); // by symmetry of the roles: rows i over a, fixed column j=b
      for(long j:c){ bool ok=true;
        if(al<ah){ for(long i=(long)floor(al);(double)i<ah;i++){ if((double)(i+1)<=al) continue; if(!cellIn(i,j)){ok=false;break;} } }
        else { long i=(long)floor(al); ok = cellIn(i,j) || ((double)i==al && cellIn(i-1,j)); }
        if(ok) return 1; }
      return 0; }
    if(Slo==Shi){ double sv=Slo; double al=max(alo,sub_dn(sv,bhi)), ah=min(ahi,sub_up(sv,blo)); if(al>ah) return 1;
      if(al<ah){
        for(long i=(long)floor(al);(double)i<ah;i++){
          if((double)(i+1)<=al) continue;
          double xl=max((double)i,al), xh=min((double)(i+1),ah);
          double yl=sub_dn(sv,xh), yh=sub_up(sv,xl);
          for(long j=(long)floor(yl);(double)j<yh;j++){ if((double)(j+1)<=yl) continue; if(!cellIn(i,j)) return 0; }
        }
        return 1;
      }
      // a point: need its b exactly
      q128 bq=(q128)sv-(q128)al; double b=(double)bq; if((q128)b!=bq) return -1;
      vector<long> ci,cj; cols(al,ci); cols(b,cj); for(long i:ci) for(long j:cj) if(cellIn(i,j)) return 1; return 0;
    }
    return -1;
  }
  bool ok2(Rng A, Rng B, Rng C) const {
    double alo=max(0.0,A.lo), blo=max(0.0,B.lo);
    if(A.hi<0||B.hi<0) return true;
    double Slo=sub_dn(ONE,C.hi), Shi=sub_up(ONE,max(0.0,C.lo));   // a+b in [Slo,Shi]
    long i0,i1,j0,j1,s0,s1;
    bool interior = alo<A.hi && blo<B.hi && Slo<Shi && max(add_up(alo,blo),Slo) < min(add_dn(A.hi,B.hi),Shi);
    if(interior){ // closed cells: those meeting the region in positive area suffice
      i0=(long)floor(alo); i1=(long)ceil(A.hi)-1; j0=(long)floor(blo); j1=(long)ceil(B.hi)-1;
      s0=(long)floor(Slo)-1; s1=(long)ceil(Shi)-1;
    } else {      // degenerate region (a segment or a point)
      int d=degenerate(alo,A.hi,blo,B.hi,Slo,Shi);
      if(d>=0){ g_degen[d]++; return d>0; }
      // not one of the exact cases below: every cell meeting it (sound, stricter than needed)
      i0=(long)floor(alo); i1=(long)floor(A.hi); j0=(long)floor(blo); j1=(long)floor(B.hi);
      s0=(long)ceil(Slo)-2; s1=(long)floor(Shi);
    }
    if(s0<0) s0=0;
    for(long i=i0;i<=i1;i++){
      long a=max(j0,s0-i), b=min(j1,s1-i);
      if(a>b) continue;
      if(i>N||b>N) return false;
      if(a<0) a=0;
      const int* z=&zc[(size_t)i*(N+2)];
      if(z[b+1]-z[a]!=0) return false;
    }
    return true;
  }
};
static Table GT, ZT;

// ------------------------------------------------------------ Prop 6.1 pieces (report 6.3 (da), scaled)
static inline bool p75(Rng A, Rng B, Rng C, bool ntA, bool ntB, bool ntC){
  if((A.lo<EPSF&&!ntA)||(B.lo<EPSF&&!ntB)||(C.lo<EPSF&&!ntC)) return false;
  bool t1 = !(B.hi <= C_HMR_mE_lo);
  if(t1 && !(A.lo > C_HMR_pE_hi)) return false;
  bool t2 = !(B.lo >= C_HMR_pE_hi);
  if(t2){
    double lhs = add_up(A.hi, mul_up(C_06_up, max(0.0,C.hi)));
    if(!(lhs < C_HPR_mE_lo)) return false;
    double m = min(0.0, sub_dn(ONE, 8.0*C.hi));
    double rhs = sub_dn(add_dn(C_R8, m), EPSP);
    if(!(A.hi < rhs)) return false;
  }
  return true;
}
static inline bool p61iii(Rng B, Rng C){ return B.hi < C_HALF_mE_lo && C.hi < C_QR_mE_lo; }
static inline bool tab3(Rng a, Rng b, Rng c){ return GT.ok(a,b,c)||GT.ok(a,c,b)||GT.ok(b,c,a); }
static inline bool pred2(Rng b0, Rng b1, Rng b2, bool n0, bool n1, bool n2){
  if(p75(b0,b1,b2,n0,n1,n2)||p75(b0,b2,b1,n0,n2,n1)||p75(b1,b0,b2,n1,n0,n2)||
     p75(b1,b2,b0,n1,n2,n0)||p75(b2,b0,b1,n2,n0,n1)||p75(b2,b1,b0,n2,n1,n0)) return true;
  return tab3(b0,b1,b2);
}
static inline bool ztab(Rng H, Rng B, Rng C){
  if(H.lo < QUART) return false;
  return ZT.ok(H,B,C);
}

// ------------------------------------------------------------ any_abc: partitions into 3 nonempty bundles
struct AbcState { const Rng* it; int k; unsigned nt; };
static bool abc_rec(AbcState& S, int i, int mx, Rng* bs, bool* bn, bool used[3]){
  if(i==S.k){
    if(mx<2) return false;
    return pred2(bs[0],bs[1],bs[2],bn[0],bn[1],bn[2]);
  }
  int lim=min(mx+1,2);
  for(int g=0; g<=lim; g++){
    Rng sv=bs[g]; bool svn=bn[g];
    if(!used[g]){ bs[g]=S.it[i]; used[g]=true; bn[g]=(S.nt>>i)&1; }
    else { bs[g]=radd(bs[g],S.it[i]); bn[g]=bn[g]||((S.nt>>i)&1); }
    bool wasUsed = (g<=mx);
    bool ok=abc_rec(S,i+1,max(mx,g),bs,bn,used);
    bs[g]=sv; bn[g]=svn; if(!wasUsed) used[g]=false;
    if(ok) return true;
  }
  return false;
}
static bool any_abc(const vector<Rng>& it, unsigned ntmask){
  if(it.size()<3) return false;
  AbcState S; S.it=it.data(); S.k=(int)it.size(); S.nt=ntmask;
  Rng bs[3]; bool bn[3]={false,false,false}; bool used[3]={false,false,false};
  bs[0]=it[0]; bn[0]=ntmask&1; used[0]=true;
  return abc_rec(S,1,0,bs,bn,used);
}

// ------------------------------------------------------------ Z71 (spec 5.1), scaled lower bound or -1
static double z71_lo(const vector<Rng>& F){
  int k=(int)F.size(); double best=-1;
  double all=0; for(auto&x:F) all=add_up(all,x.hi);
  if(!(all < C_34_mE_lo)) return -1;
  for(unsigned m=0;m<(1u<<k);m++){
    double sm=0, sn=0;
    for(int i=0;i<k;i++){ if(m>>i&1) sm=add_up(sm,F[i].hi); else sn=add_up(sn,F[i].hi); }
    if(!(sm < C_HALF_mE_lo)) continue;
    double z=min(C_RmE_lo, sub_dn(C_QR_mE_lo, sn));
    if(z>best) best=z;
  }
  if(best<=0) return -1;
  return best;
}

// ------------------------------------------------------------ slicing helper (own partition points)
static vector<double> slices(double lo, double hi, double width){
  vector<double> e;
  if(!(hi>lo)){ e.push_back(lo); e.push_back(max(lo,hi)); return e; }
  int K=(int)ceil((hi-lo)/width); if(K<1) K=1;
  e.resize(K+1); for(int k=0;k<=K;k++) e[k]=lo+(hi-lo)*k/K; e[0]=lo; e[K]=hi;
  for(int k=1;k<=K;k++) if(e[k]<e[k-1]) e[k]=e[k-1];
  return e;
}

// ------------------------------------------------------------ check_factors (report 6.3 (ga)(na)(da))
static atomic<long> g_cf_calls{0};
static double sum_lo_dn(const vector<Rng>&P){ double s=0; for(auto&x:P) s=add_dn(s,x.lo); return s; }
static double sum_hi_up(const vector<Rng>&P){ double s=0; for(auto&x:P) s=add_up(s,x.hi); return s; }

static bool zeta_piece_ok(const vector<Rng>& P, Rng H){
  int n=(int)P.size();
  for(int pass=0;pass<2;pass++)
  for(unsigned m=0;m<(1u<<n);m++){ // m = N side
    double cl=0,ch=0,ml=0;
    for(int i=0;i<n;i++){ if(m>>i&1){ cl=add_dn(cl,P[i].lo); ch=add_up(ch,P[i].hi);} else ml=add_dn(ml,P[i].lo); }
    Rng C{cl,ch};
    Rng B{max(max(0.0,ml), sub_dn(sub_dn(ONE,H.hi),ch)), sub_up(sub_up(ONE,H.lo),cl)};
    if(pass==0){ if(p61iii(B,C)) return true; }
    else if(ztab(H,B,C)) return true;
  }
  return false;
}
static bool zeta_case_ok(const vector<Rng>& P){
  int n=(int)P.size();
  double sa=sum_lo_dn(P);
  double hmax=sub_up(ONE,sa);
  if(!(hmax>QUART)) return true; // no zeta factor possible
  {
    vector<double> vals; for(auto&x:P) vals.push_back(x.hi); vals.push_back(sub_up(THREEQ,sa));
    int k=n+1;
    for(unsigned m=0;m<(1u<<k);m++){
      double s1=0,s2=0; for(int i=0;i<k;i++){ if(m>>i&1) s1=add_up(s1,vals[i]); else s2=add_up(s2,vals[i]); }
      if(s1<C_HALF_mE_lo && s2<C_QR_mE_lo) return true;
    }
  }
  vector<double> e=slices(QUART,hmax,10.0);
  for(size_t k=0;k+1<e.size();k++){
    vector<pair<pair<double,double>,int>> st; st.push_back({{e[k],e[k+1]},0});
    while(!st.empty()){
      auto it=st.back(); st.pop_back();
      Rng H{it.first.first,it.first.second};
      if(zeta_piece_ok(P,H)) continue;
      if(it.second>=4) return false;
      double mid=0.5*(H.lo+H.hi);
      st.push_back({{H.lo,mid},it.second+1}); st.push_back({{mid,H.hi},it.second+1});
    }
  }
  return true;
}
static bool careful_rec(const vector<Rng>& P, double sa, double sb, double rl, double ru, int depth){
  vector<Rng> it=P; it.push_back({rl,ru});
  Rng Q{max(0.0, sub_dn(sub_dn(ONE,sb),ru)), sub_up(sub_up(ONE,sa),rl)};
  if(Q.hi<0) return true;
  it.push_back(Q);
  unsigned nt = 1u<<P.size();
  if(any_abc(it,nt)) return true;
  if(ru-rl < 0.5 || depth>14) return false;
  double mid=0.5*(rl+ru);
  return careful_rec(P,sa,sb,rl,mid,depth+1) && careful_rec(P,sa,sb,mid,ru,depth+1);
}
static bool check_factors(const vector<Rng>& P, double wu){
  g_cf_calls++;
  if(!zeta_case_ok(P)) return false;
  double sa=sum_lo_dn(P), sb=sum_hi_up(P);
  vector<Rng> it=P; it.push_back({max(0.0,sub_dn(ONE,sb)), sub_up(ONE,sa)});
  if(any_abc(it,0)) return true;
  if(sb < THREEQ){
    double ru=min(wu, sub_up(ONE,sa));
    if(ru<0) return true;
    if(careful_rec(P,sa,sb,0.0,ru,0)) return true;
  }
  return false;
}
// "묶음 판정" of spec 5.2: Z71 and 6.3 (ga)(na)(da)
static bool bundle(const vector<Rng>& L, double w){
  double z=z71_lo(L); if(z>=0 && z>=w) return true;
  return check_factors(L,w);
}

// ------------------------------------------------------------ Heath-Brown, spec 5.2
static double OPT_HBS=10.0, OPT_JS=20.0;   // 0.005 and 0.01, scaled
static atomic<long> g_hb_single{0}, g_hb_joint{0};
// spec 7 (b9f5f1e): the checker does not drop split pieces whose upper end is <= EPS; with OPT_DROP=1 it does (program's behaviour, for comparison)
static int OPT_DROP=0;
static void drop_tiny(vector<Rng>& L){ if(!OPT_DROP) return; vector<Rng> o; for(auto&x:L) if(!(x.hi<=EPSF_dn)) o.push_back(x); L.swap(o); }
// (i) with the other factors L, factor [alpha,beta], zeta cell [zl,zu]
static bool hb_zeta_cell(const vector<Rng>& L, double alpha, double beta, double zl, double zu){
  int n=(int)L.size();
  double Pu = max(0.0, sub_up(beta, zl));
  double Qu = max(0.0, sub_up(sub_up(ONE, max(alpha, zl)), sum_lo_dn(L)));
  Rng Z{zl,zu};
  for(int pass=0;pass<2;pass++)
  for(unsigned m=0;m<(1u<<n);m++){ // m = M side
    double Ml=0,Mu=0,Nl=0,Nu=0;
    for(int i=0;i<n;i++){ if(m>>i&1){ Ml=add_dn(Ml,L[i].lo); Mu=add_up(Mu,L[i].hi);} else { Nl=add_dn(Nl,L[i].lo); Nu=add_up(Nu,L[i].hi);} }
    if(pass==0){
      if(sub_up(sub_up(ONE,zl),Nl) < C_HALF_mE_lo && Nu < C_QR_mE_lo) return true;
      if(Mu < C_HALF_mE_lo && sub_up(sub_up(ONE,zl),Ml) < C_QR_mE_lo) return true;
      if(add_up(Mu,Pu) < C_HALF_mE_lo && add_up(Nu,Qu) < C_QR_mE_lo) return true;
      if(add_up(Mu,Qu) < C_HALF_mE_lo && add_up(Nu,Pu) < C_QR_mE_lo) return true;
    } else {
      Rng B1{max(0.0,sub_dn(sub_dn(ONE,zu),Nu)), max(0.0,sub_up(sub_up(ONE,zl),Nl))}, C1{Nl,Nu};
      if(ztab(Z,B1,C1)) return true;
      Rng B2{Ml,Mu}, C2{max(0.0,sub_dn(sub_dn(ONE,zu),Mu)), max(0.0,sub_up(sub_up(ONE,zl),Ml))};
      if(ztab(Z,B2,C2)) return true;
    }
  }
  return false;
}
static inline double q1_hi(double beta){ return min(beta, max(QUART, div_up(mul_up(2.0,beta),3.0))); }
static inline Rng q2_of(double alpha, double beta, Rng q1){ return { max(0.0, sub_dn(alpha,q1.hi)), min(q1.hi, sub_up(beta,q1.lo)) }; }

static bool hb_single(const vector<Rng>& P, int i, double w){
  double ai=P[i].lo, bi=P[i].hi;
  if(!(ai>C_QpE_hi)) return false;
  vector<Rng> O; for(int j=0;j<(int)P.size();j++) if(j!=i) O.push_back(P[j]);
  // (i) zeta case
  if(bi>QUART){
    vector<double> e=slices(QUART,bi,OPT_HBS);
    for(size_t k=0;k+1<e.size();k++){
      vector<pair<pair<double,double>,int>> st; st.push_back({{e[k],e[k+1]},0});
      while(!st.empty()){
        auto it=st.back(); st.pop_back();
        double zl=it.first.first, zu=it.first.second;
        if(hb_zeta_cell(O,ai,bi,zl,zu)) continue;
        if(it.second>=3) return false;
        double mid=0.5*(zl+zu);
        st.push_back({{zl,mid},it.second+1}); st.push_back({{mid,zu},it.second+1});
      }
    }
  }
  // (ii) split case
  vector<double> e=slices(ai*0.5, q1_hi(bi), OPT_HBS);
  for(size_t k=0;k+1<e.size();k++){
    vector<pair<pair<double,double>,int>> st; st.push_back({{e[k],e[k+1]},0});
    while(!st.empty()){
      auto it=st.back(); st.pop_back();
      Rng q1{it.first.first,it.first.second};
      Rng q2=q2_of(ai,bi,q1);
      if(q2.lo>q2.hi) continue;
      vector<Rng> L=O; L.push_back(q1); L.push_back(q2); drop_tiny(L);
      if(bundle(L,w)) continue;
      if(it.second>=3) return false;
      double mid=0.5*(q1.lo+q1.hi);
      st.push_back({{q1.lo,mid},it.second+1}); st.push_back({{mid,q1.hi},it.second+1});
    }
  }
  return true;
}
// two factors i (first) and j (second) at once
static bool hb_joint(const vector<Rng>& P, int i, int j, double w){
  double a1=P[i].lo, b1=P[i].hi, a2=P[j].lo, b2=P[j].hi;
  if(!(a1>C_QpE_hi) || !(a2>C_QpE_hi) || P.size()>4) return false;
  vector<Rng> rest; for(int k=0;k<(int)P.size();k++) if(k!=i&&k!=j) rest.push_back(P[k]);
  // zeta in X (alpha,beta), split in Y (ay,by)
  auto zeta_split=[&](double ax,double bx,double ay,double by)->bool{
    if(!(bx>QUART)) return true;
    vector<double> ez=slices(QUART,bx,OPT_JS), eq=slices(ay*0.5,q1_hi(by),OPT_JS);
    for(size_t a=0;a+1<ez.size();a++) for(size_t b=0;b+1<eq.size();b++){
      vector<pair<array<double,4>,int>> st; st.push_back({{ez[a],ez[a+1],eq[b],eq[b+1]},0});
      while(!st.empty()){
        auto it=st.back(); st.pop_back();
        double zl=it.first[0], zu=it.first[1]; Rng q1{it.first[2],it.first[3]};
        Rng q2=q2_of(ay,by,q1);
        if(q2.lo>q2.hi) continue;
        vector<Rng> L; L.push_back(q1); L.push_back(q2); for(auto&x:rest) L.push_back(x); drop_tiny(L);
        if(hb_zeta_cell(L,ax,bx,zl,zu)) continue;
        if(it.second>=3) return false;
        if(zu-zl >= q1.hi-q1.lo){ double m=0.5*(zl+zu); st.push_back({{zl,m,q1.lo,q1.hi},it.second+1}); st.push_back({{m,zu,q1.lo,q1.hi},it.second+1}); }
        else { double m=0.5*(q1.lo+q1.hi); st.push_back({{zl,zu,q1.lo,m},it.second+1}); st.push_back({{zl,zu,m,q1.hi},it.second+1}); }
      }
    }
    return true;
  };
  if(!zeta_split(a1,b1,a2,b2)) return false;
  if(!zeta_split(a2,b2,a1,b1)) return false;
  vector<double> e1=slices(a1*0.5,q1_hi(b1),OPT_JS), e2=slices(a2*0.5,q1_hi(b2),OPT_JS);
  for(size_t a=0;a+1<e1.size();a++) for(size_t b=0;b+1<e2.size();b++){
    vector<pair<array<double,4>,int>> st; st.push_back({{e1[a],e1[a+1],e2[b],e2[b+1]},0});
    while(!st.empty()){
      auto it=st.back(); st.pop_back();
      Rng q11{it.first[0],it.first[1]}, q21{it.first[2],it.first[3]};
      Rng q12=q2_of(a1,b1,q11), q22=q2_of(a2,b2,q21);
      if(q12.lo>q12.hi||q22.lo>q22.hi) continue;
      vector<Rng> L{q11,q12,q21,q22}; for(auto&x:rest) L.push_back(x); drop_tiny(L);
      if(bundle(L,w)) continue;
      if(it.second>=3) return false;
      if(q11.hi-q11.lo >= q21.hi-q21.lo){ double m=0.5*(q11.lo+q11.hi); st.push_back({{q11.lo,m,q21.lo,q21.hi},it.second+1}); st.push_back({{m,q11.hi,q21.lo,q21.hi},it.second+1}); }
      else { double m=0.5*(q21.lo+q21.hi); st.push_back({{q11.lo,q11.hi,q21.lo,m},it.second+1}); st.push_back({{q11.lo,q11.hi,m,q21.hi},it.second+1}); }
    }
  }
  return true;
}

// ------------------------------------------------------------ DC (spec 5.2)
static int OPT_NOHB=0;
static bool DC(const vector<Rng>& F, double w){
  double z=z71_lo(F);
  if(z>=0 && z>=w) return true;
  if(check_factors(F,w)) return true;
  if(!OPT_NOHB){
    vector<int> idx; for(int i=0;i<(int)F.size();i++) if(F[i].lo>C_QpE_hi) idx.push_back(i);
    sort(idx.begin(),idx.end(),[&](int a,int b){return F[a].lo>F[b].lo;});
    for(int i:idx) if(hb_single(F,i,w)){ g_hb_single++; return true; }
    if(F.size()<=4) for(size_t x=0;x<idx.size();x++) for(size_t y=0;y<idx.size();y++) if(x!=y && hb_joint(F,idx[x],idx[y],w)){ g_hb_joint++; return true; }
  }
  return false;
}

// ------------------------------------------------------------ PCD (spec 5.3)
static bool abc_slice_adapt(vector<Rng> base, vector<Rng> extra, int which, int depth){
  vector<Rng> it=base; for(auto&x:extra) it.push_back(x);
  if(any_abc(it,0)) return true;
  if(depth>=3) return false;
  Rng v=extra[which]; if(!(v.hi>v.lo)) return false;
  double mid=0.5*(v.lo+v.hi);
  vector<Rng> e1=extra, e2=extra; e1[which].hi=mid; e2[which].lo=mid;
  return abc_slice_adapt(base,e1,which,depth+1)&&abc_slice_adapt(base,e2,which,depth+1);
}
// mode: 0 = PCD, 2 = PCD2, 3 = PCD3 ; need3: require c_u < 3v.  v is a scaled lower bound of the level.
static bool PCD(const vector<Rng>& F, double v, int mode, bool need3){
  double sa=sum_lo_dn(F), sb=sum_hi_up(F);
  double cl=max(0.0,sub_dn(ONE,sb)), cu=sub_up(ONE,sa);
  if(mode==0){
    if(cu < v) return true;
    if(!(cu < 3.0*v)) return false;
  } else if(need3){
    if(!(cu < 3.0*v)) return false;
  }
  const double W=8.0; // 0.004
  if(mode==0){
    double ql=max(v,cl), qh=cu;
    if(ql<=qh){
      vector<double> e=slices(ql,qh,W);
      for(size_t k=0;k+1<e.size();k++) if(!abc_slice_adapt(F,{Rng{e[k],e[k+1]}},0,0)) return false;
    }
  }
  if(mode==0||mode==2){
    double q1l=v, q1h=div_up(cu,2.0);
    if(q1l<=q1h){
      vector<double> e=slices(q1l,q1h,W);
      for(size_t k=0;k+1<e.size();k++){
        Rng q1{e[k],e[k+1]};
        double q2l=max(q1.lo, sub_dn(cl,q1.hi)), q2h=sub_up(cu,q1.lo);
        if(q2l>q2h) continue;
        vector<double> e2=slices(q2l,q2h,W);
        for(size_t m=0;m+1<e2.size();m++) if(!abc_slice_adapt(F,{q1,Rng{e2[m],e2[m+1]}},1,0)) return false;
      }
    }
  }
  if(mode==3){
    double q1l=v, q1h=div_up(cu,3.0);
    if(q1l<=q1h){
      vector<double> e=slices(q1l,q1h,W);
      for(size_t k=0;k+1<e.size();k++){
        Rng q1{e[k],e[k+1]};
        double q2l=q1.lo, q2h=div_up(sub_up(cu,q1.lo),2.0);
        if(q2l>q2h) continue;
        vector<double> e2=slices(q2l,q2h,W);
        for(size_t m=0;m+1<e2.size();m++){
          Rng q2{e2[m],e2[m+1]};
          double q3l=max(q2.lo, sub_dn(sub_dn(cl,q1.hi),q2.hi)), q3h=sub_up(sub_up(cu,q1.lo),q2.lo);
          if(q3l>q3h) continue;
          if(!abc_slice_adapt(F,{q1,q2,Rng{q3l,q3h}},2,0)) return false;
        }
      }
    }
  }
  return true;
}

// ------------------------------------------------------------ exact ordered measure
// M = int_{box, a1>a2>...>an} prod_{i<n} da_i/a_i * da_n/a_n^2 ; clips internally; outputs clipped box
static double lastblock(int c, double L){ // sum_{t>=c} C(t-1,c-1) L^t / t!
  if(L<=0) return 0;
  double term=1; for(int t=1;t<=c;t++) term*=L/t;   // L^c/c!
  double s=term; int t=c;
  for(int it=0; it<400; it++){
    double ratio = L*(double)t/((double)(t-c+1)*(double)(t+1));
    double nt=term*ratio; t++;
    if(ratio<0.5 && nt < 1e-18*s){ s += nt*2.0; break; } // tail <= nt/(1-ratio) <= 2 nt
    s+=nt; term=nt;
  }
  return s;
}
static double ordmeas(int n, const double* lo, const double* hi, double* ca, double* cb){
  double a[8], b[8];
  for(int i=0;i<n;i++){a[i]=lo[i]; b[i]=hi[i];}
  for(int i=n-2;i>=0;i--) a[i]=max(a[i],a[i+1]);
  for(int i=0;i<n-1;i++) b[i+1]=min(b[i+1],b[i]);
  if(ca){ for(int i=0;i<n;i++){ca[i]=a[i]; cb[i]=b[i];} }
  for(int i=0;i<n;i++) if(!(a[i]<b[i])) return 0;
  if(a[n-1]<=0) return INFINITY;
  bool disj=true; for(int i=0;i<n-1;i++) if(b[i+1]>a[i]) { disj=false; break; }
  if(disj){
    double m=1;
    for(int i=0;i<n-1;i++) m*=log1p((b[i]-a[i])/a[i]);
    m*=(b[n-1]-a[n-1])/(a[n-1]*b[n-1]);
    return m;
  }
  double E[16]; int ne=0;
  for(int i=0;i<n;i++){E[ne++]=a[i]; E[ne++]=b[i];}
  sort(E,E+ne,greater<double>()); ne=(int)(unique(E,E+ne)-E);
  double dp[9]={0}; dp[0]=1;
  for(int k=0;k+1<ne;k++){
    double v=E[k], u=E[k+1];
    double L=log1p((v-u)/u);
    double nd2[9]; for(int i=0;i<=n;i++) nd2[i]=dp[i];
    for(int i=0;i<n;i++){
      if(dp[i]==0) continue;
      double pw=1;
      for(int c=1;i+c<=n;c++){
        int j=i+c-1;
        if(!(a[j]<=u && b[j]>=v)) break;
        pw*=L/c; // L^c/c!
        double contrib = (i+c==n) ? lastblock(c,L)/v : pw;
        nd2[i+c]+=dp[i]*contrib;
      }
    }
    for(int i=0;i<=n;i++) dp[i]=nd2[i];
  }
  return dp[n];
}

// ------------------------------------------------------------ omega envelopes
static const double U_STAR = 2.7632228343;
static const double OM_PEAK = 0.56714330; // > omega(u*) = 0.567143290...
static inline double E_at(double u){ // upper bound of omega(u) for u in [1,3]
  if(u<=2) return div_up(1.0,u);
  return div_up(add_up(1.0,log_up(u-1.0)),u);
}
static double supE(double lo, double hi){ // sup of omega over [lo,hi]
  if(hi<1) return 0;
  if(lo<1) lo=1;
  double m=0;
  if(lo<=3){ double h3=min(hi,3.0); m=max(E_at(lo),E_at(h3)); if(lo<=U_STAR+1e-9 && U_STAR-1e-9<=h3) m=max(m,OM_PEAK); }
  if(hi>3) m=max(m,0.565);
  return m*(1+1e-12);
}
static double supEC(double lo, double hi){ // sup of omega - omega_1 (=0 for u<2)
  (void)lo;
  if(hi<=2) return 0;
  double m;
  if(hi<=3) m=div_up(log_up(hi-1.0),hi);
  else m=sub_up(0.565, div_dn(1.0,hi));
  return m*(1+1e-12);
}
static double supW1(double lo,double hi){ if(hi<1) return 0; return div_up(1.0,max(1.0,lo))*(1+1e-15); }
static double supW2(double lo,double hi){ // log(u-1)/u, numerator increasing
  if(hi<=2) return 0; lo=max(lo,2.0);
  double m=0; int K=8;
  for(int k=0;k<K;k++){ double a=lo+(hi-lo)*k/K, b=(k==K-1)?hi:lo+(hi-lo)*(k+1)/K; m=max(m, div_up(log_up(b-1.0),a)); }
  return m*(1+1e-12);
}
static double N3_up(double u){ // int_2^{u-1} log(t-1)/t dt, upper bound (integrand increasing on [2,4.5])
  if(u<=3) return 0;
  double a=2, b=u-1; int K=256; double s=0, h=(b-a)/K;
  for(int k=1;k<=K;k++){ double t=a+h*k; s+=log_up(t-1.0)/t; }
  return s*h*(1+1e-9)+1e-15;
}
static double supW3(double lo,double hi){
  if(hi<=3) return 0; lo=max(lo,3.0);
  double m=0; int K=8;
  for(int k=0;k<K;k++){ double a=lo+(hi-lo)*k/K, b=(k==K-1)?hi:lo+(hi-lo)*(k+1)/K; m=max(m, N3_up(b)/a); }
  return m*(1+1e-12);
}

// ------------------------------------------------------------ disc bounds
static int KB[8]={0,0,12,0,4,0,3,0};
static double disc_bound(int n, const double* a0, const double* b0, int kind, int K){
  double a[8],b[8],ca[8],cb[8];
  if(ordmeas(n,a0,b0,a,b)==0) return 0;
  double tot=0;
  int idx[8]={0};
  double lo[8],hi[8];
  while(true){
    for(int i=0;i<n;i++){
      lo[i]= idx[i]==0? a[i] : a[i]+(b[i]-a[i])*idx[i]/K;
      hi[i]= idx[i]==K-1? b[i] : a[i]+(b[i]-a[i])*(idx[i]+1)/K;
    }
    double m=ordmeas(n,lo,hi,ca,cb);
    if(m>0){
      double sl=0, sh=0; for(int i=0;i<n;i++){ sl=add_dn(sl,ca[i]); sh=add_up(sh,cb[i]); }
      double uh=div_up(sub_up(1.0,sl),ca[n-1]);
      double ul=div_dn(sub_dn(1.0,sh),cb[n-1]);
      double s = kind==0? supE(ul,uh) : supEC(ul,uh);
      if(s>0) tot+=m*s;
    }
    int i=0; while(i<n && ++idx[i]==K){ idx[i]=0; i++; } if(i==n) break;
  }
  return tot*(1+1e-10);
}

// R-measure: m'_j = int_{F, alpha_I in J_j} D_part * alpha_I
struct RMeas { bool done=false; int K=0; vector<double> m, c, d; };
static void compute_rmeas(RMeas& RM, int n, const double* a0, const double* b0, int I, int part, int K){
  RM.done=true; RM.K=K; RM.m.assign(K,0); RM.c.assign(K,0); RM.d.assign(K,0);
  double a[8],b[8],ca[8],cb[8];
  if(ordmeas(n,a0,b0,a,b)==0){ for(int j=0;j<K;j++){RM.c[j]=a[I];RM.d[j]=b[I];} return; }
  for(int j=0;j<K;j++){ RM.c[j]= j==0? a[I]: a[I]+(b[I]-a[I])*j/K; RM.d[j]= j==K-1? b[I]: a[I]+(b[I]-a[I])*(j+1)/K; }
  int idx[8]={0}; double lo[8],hi[8];
  while(true){
    for(int i=0;i<n;i++){
      lo[i]= idx[i]==0? a[i] : a[i]+(b[i]-a[i])*idx[i]/K;
      hi[i]= idx[i]==K-1? b[i] : a[i]+(b[i]-a[i])*(idx[i]+1)/K;
    }
    double m=ordmeas(n,lo,hi,ca,cb);
    if(m>0){
      double sl=0, sh=0; for(int i=0;i<n;i++){ sl=add_dn(sl,ca[i]); sh=add_up(sh,cb[i]); }
      double uh=div_up(sub_up(1.0,sl),ca[n-1]);
      double ul=div_dn(sub_dn(1.0,sh),cb[n-1]);
      double w = part==2? supW2(ul,uh) : part==3? supW3(ul,uh) : supW1(ul,uh);
      if(w>0) RM.m[idx[I]] += m*w*cb[I];
    }
    int i=0; while(i<n && ++idx[i]==K){ idx[i]=0; i++; } if(i==n) break;
  }
  for(auto& x:RM.m) x*=(1+1e-10);
}


// ------------------------------------------------------------ certificate walking (scaled coordinates)
enum Ctx3 { M3, M5, S5, R5 };
static const char* ctxname(int c){ static const char* s[]={"M3","M5","S5","R5"}; return s[c]; }

struct Fail { int box; long line; string kind; string why; string rec; bool dead=false; };
struct GapRec { int box; string where; string touch; double lo, hi; double width; string res; bool dead=false; };
struct BoxResult { int idx=-1; double loss=0, te=0, lossFB=0; long nfail=0, ngap=0, ntiny=0, nrho=0; bool done=false; };
struct Sub { q128 orig; Cd nw; int minSlot; bool lower=false; };
struct Leaf { Cd l,u,z; double rl,ru,rz; vector<Rng> F; vector<Sub> subs; };
struct Item { Cd lo, hi; size_t start; double dloss=0, dfb=0; size_t f0=0,f1=0,g0=0,g1=0,lv0=0,lv1=0; };

static inline Rng R_of(const Cd& a, const Cd& b){ return {a.lo, b.hi}; }

struct Worker {
  vector<char*> L; size_t pos=0; int box=-1;
  vector<vector<const char*>> toks;
  double loss=0, lossFB=0; long ntiny=0, nrho=0; double rhoMax=0;
  vector<Fail> fails; vector<GapRec> gaps;
  map<string,long> cnt; map<string,double> lossBy, fbBy;
  vector<Sub> subs; int rerun=0;
  SnapCount sc;

  bool eof(){ return pos>=toks.size(); }
  const vector<const char*>& next(){ static vector<const char*> empty; if(pos>=toks.size()) return empty; return toks[pos++]; }
  const vector<const char*>& peek(){ static vector<const char*> empty; if(pos>=toks.size()) return empty; return toks[pos]; }
  static bool is(const vector<const char*>& t, const char* s){ return !t.empty() && strcmp(t[0],s)==0; }
  static double D(const char* s){ return strtod(s,nullptr); }
  Cd C(const char* s){ return cd_parse(s, rerun? nullptr : &sc); }
  void count(const string& k){ if(!rerun) cnt[k]++; }

  void failAt(size_t i, const string& kind, const string& why){
    string rec; if(i<L.size()){ for(auto t:toks[i]){ rec+=t; rec+=' '; } if(rec.size()>400) rec.resize(400); }
    fails.push_back({box,(long)i,kind,why,rec,false});
  }
  bool J(size_t li, const string& key, const string& why, bool ok){ if(!ok) failAt(li,key,why); return ok; }
  void fallback(const string& key, double Lx){ lossFB+=Lx; fbBy[key]+=Lx; }
  void addLoss(const string& key, double Lx){ loss+=Lx; lossBy[key]+=Lx; }

  // substitutions from gap widening (spec 7): list-piece upper ends, and B coordinates at slot >= minSlot
  Cd effU(Cd c){ for(auto& s:subs) if(!s.lower && c.v==s.orig) c=s.nw; return c; }
  Cd effL(Cd c){ for(auto& s:subs) if(s.lower && c.v==s.orig) c=s.nw; return c; }
  Cd effB(Cd c, int slot){ for(auto& s:subs) if(!s.lower && slot>=s.minSlot && c.v==s.orig) c=s.nw; return c; }
  Cd effBL(Cd c, int slot){ for(auto& s:subs) if(s.lower && slot>=s.minSlot && c.v==s.orig) c=s.nw; return c; }

  // ---------- coverage with widening
  // handler(item-start already set as pos) -> fills lo,hi. Rerun handler re-reads the record at pos.
  template<class H>
  void cover(const string& where, const Cd& L0, const Cd& U0, vector<Item>& items, int minSlot, vector<Leaf>* leaves, H rerunOne){
    for(int iter=0; iter<64; iter++){
      // find the first gap
      vector<int> ord(items.size()); for(size_t i=0;i<items.size();i++) ord[i]=(int)i;
      sort(ord.begin(),ord.end(),[&](int a,int b){ return items[a].lo.v<items[b].lo.v; });
      Cd cur=L0; int curIdx=-1; bool found=false; Cd glo, ghi;
      for(int i:ord){
        auto& c=items[i];
        if(c.lo.v>cur.v && cur.v<U0.v){ glo=cur; ghi= c.lo.v<U0.v? c.lo : U0; found=true; break; }
        if(c.hi.v>cur.v){ cur=c.hi; curIdx=i; }
        if(cur.v>=U0.v) break;
      }
      if(!found && cur.v<U0.v){ glo=cur; ghi=U0; found=true; }
      if(!found) return;
      double w=(double)((ghi.v-glo.v)/2000);
      bool low = curIdx<0;
      if(low){ // gap at the parent's lower end: widen the first piece down to the parent's lower end (spec 7, b9f5f1e)
        int f=-1; for(int i:ord){ if(items[i].lo.v==ghi.v){ f=i; break; } }
        if(f<0){ failAt(pos,"gap",where+": gap at the lower end with no piece touching it"); gaps.push_back({box,where,"-",(double)(glo.v/2000),(double)(ghi.v/2000),w,"UNCLOSED",false}); return; }
        curIdx=f;
      }
      Item& it=items[curIdx];
      string touch; { auto& t=toks[it.start]; touch=string(t[0]); size_t hk = !strcmp(t[0],"B")? 2+2*(size_t)atoi(t[1]) : 3; if(t.size()>hk) touch+=string(" ")+t[hk]; }
      gaps.push_back({box,where,touch,(double)(glo.v/2000),(double)(ghi.v/2000),w,low? "widened down":"widened",false});
      // undo the first reading of the piece
      for(size_t f=it.f0; f<it.f1; f++) fails[f].dead=true;
      for(size_t g=it.g0; g<it.g1; g++) gaps[g].dead=true;
      loss-=it.dloss; lossBy["widened pieces: first reading removed"]-=it.dloss;
      lossFB-=it.dfb;
      size_t savePos=pos; pos=it.start;
      if(low) subs.push_back({it.lo.v, glo, minSlot, true}); else subs.push_back({it.hi.v, ghi, minSlot, false}); rerun++;
      double l0=loss, fb0=lossFB; size_t nf0=fails.size(), ng0=gaps.size();
      vector<Leaf> tmp; Cd lo,hi;
      rerunOne(tmp, lo, hi);
      rerun--; subs.pop_back(); pos=savePos;
      it.lo=lo; it.hi=hi; it.dloss=loss-l0; it.dfb=lossFB-fb0; it.f0=nf0; it.f1=fails.size(); it.g0=ng0; it.g1=gaps.size();
      lossBy["widened pieces: second reading"]+=it.dloss;
      if(leaves){
        long delta=(long)tmp.size()-(long)(it.lv1-it.lv0);
        leaves->erase(leaves->begin()+it.lv0, leaves->begin()+it.lv1);
        leaves->insert(leaves->begin()+it.lv0, tmp.begin(), tmp.end());
        size_t old1=it.lv1; it.lv1=it.lv0+tmp.size();
        for(auto& o:items) if(&o!=&it && o.lv0>=old1){ o.lv0+=delta; o.lv1+=delta; }
      }
      if(low? !(lo.v<=glo.v) : !(hi.v>=ghi.v)){ failAt(it.start,"gap",where+": widening did not reach the end"); return; }
    }
    failAt(pos,"gap",where+": too many gaps");
  }

  // ---------- B
  static void clipC(int n, Cd* a, Cd* b){
    for(int i=n-2;i>=0;i--) a[i]=cmax(a[i],a[i+1]);
    for(int i=0;i<n-1;i++) b[i+1]=cmin(b[i+1],b[i]);
  }
  static void clipD(int n, double* a, double* b){
    for(int i=n-2;i>=0;i--) a[i]=max(a[i],a[i+1]);
    for(int i=0;i<n-1;i++) b[i+1]=min(b[i+1],b[i]);
  }
  bool boxEmptyCond(int n, const Cd* a, const Cd* b){
    for(int i=0;i<n;i++) if(a[i].v>=b[i].v) return true;
    double s=0; for(int i=0;i<n-1;i++) s=add_dn(s,a[i].lo); s=add_dn(s,mul_dn(2.0,a[n-1].lo));
    return s > add_up(ONE,EPSP);
  }
  static vector<Rng> listOf(int n, const Cd* a, const Cd* b){ vector<Rng> F(n); for(int i=0;i<n;i++) F[i]=R_of(a[i],b[i]); return F; }
  static double discB(int n, const Cd* a, const Cd* b, int kind){
    double ua[8],ub[8]; for(int i=0;i<n;i++){ ua[i]=max(0.0,UL(a[i].lo)); ub[i]=UH(b[i].hi); }
    return disc_bound(n,ua,ub,kind,KB[n]);
  }

  // B record. oa/ob: effective coordinates (unclipped); ra/rb: the record's doubles (unclipped)
  void handleB(int nexp, Cd* oa, Cd* ob, double* ra, double* rb){
    size_t li=pos; auto& t=next();
    if(!is(t,"B")){ failAt(li,"format","expected B"); return; }
    int n=atoi(t[1]);
    if(n!=nexp) failAt(li,"format","B dimension mismatch");
    if(n<1||n>7||(int)t.size()<2+2*n+1){ failAt(li,"format","short B"); return; }
    Cd a[8],b[8];
    for(int i=0;i<n;i++){ a[i]=effBL(C(t[2+2*i]),i); b[i]=effB(C(t[3+2*i]),i); if(oa){oa[i]=a[i]; ob[i]=b[i]; ra[i]=D(t[2+2*i]); rb[i]=D(t[3+2*i]);} }
    clipC(n,a,b);
    const char* how=t[2+2*n];
    string key="B"+to_string(n)+" "+how;
    count(key);
    vector<Rng> F=listOf(n,a,b);
    if(!strcmp(how,"empty")){
      if(!J(li,key,"empty condition not satisfied",boxEmptyCond(n,a,b)) && n%2==0) fallback(key,discB(n,a,b,0));
    } else if(!strcmp(how,"b1b2")){
      failAt(li,key,"b1b2 not expected (B1, B2 empty at r=0.048)");
    } else if(!strcmp(how,"dc")){
      Cd w=effB(C(t[3+2*n]),n-1);
      if(!ceq(w,b[n-1])) failAt(li,key,"w != clipped b_n");
      if(!J(li,key,"DC not verified",DC(F,max(w.hi,b[n-1].hi))) && n%2==0) fallback(key,discB(n,a,b,0));
    } else if(!strcmp(how,"pcd")){
      Cd v=effBL(C(t[3+2*n]),n-1);
      if(!ceq(v,a[n-1])) failAt(li,key,"v != clipped a_n");
      if(!J(li,key,"PCD not verified",PCD(F,min(v.lo,a[n-1].lo),0,false)) && n%2==0) fallback(key,discB(n,a,b,0));
    } else if(!strcmp(how,"disc")){
      if(n%2) failAt(li,key,"disc with odd n (negative sign)");
      addLoss("B"+to_string(n)+" disc", discB(n,a,b,0));
    } else if(!strcmp(how,"split")){
      double da[8],db[8]; for(int i=0;i<n;i++){ da[i]=D(t[2+2*i]); db[i]=D(t[3+2*i]); } clipD(n,da,db);
      int c1=0,c2=1;
      if(n==4){
        int best=-1,sec=-1; double bw=-1,sw=-1;
        for(int i=0;i<n;i++){ double w=db[i]-da[i]; if(w>bw){ sec=best; sw=bw; best=i; bw=w; } else if(w>sw){ sec=i; sw=w; } }
        c1=min(best,sec); c2=max(best,sec);
      } else if(n!=2 && n!=6){ failAt(li,key,"split for n not in {2,4}"); }
      double m1=(da[c1]+db[c1])/2, m2=(da[c2]+db[c2])/2;
      vector<array<double,16>> ex;
      for(int s1=0;s1<2;s1++) for(int s2=0;s2<2;s2++){
        double ea[8],eb[8]; for(int i=0;i<n;i++){ea[i]=da[i]; eb[i]=db[i];}
        if(s1==0) eb[c1]=m1; else ea[c1]=m1;
        if(s2==0) eb[c2]=m2; else ea[c2]=m2;
        clipD(n,ea,eb); array<double,16> x{}; for(int i=0;i<n;i++){x[2*i]=ea[i]; x[2*i+1]=eb[i];} ex.push_back(x);
      }
      vector<array<double,16>> got;
      for(int k=0;k<4;k++){
        if(!is(peek(),"B")){ failAt(pos,key,"split: missing child"); break; }
        Cd ca[8],cb[8]; double xa[8],xb[8]; handleB(n,ca,cb,xa,xb); clipD(n,xa,xb);
        array<double,16> x{}; for(int i=0;i<n;i++){x[2*i]=xa[i]; x[2*i+1]=xb[i];} got.push_back(x);
      }
      vector<bool> used(got.size(),false);
      for(auto& e:ex){
        bool fnd=false;
        for(size_t g=0; g<got.size(); g++) if(!used[g] && got[g]==e){ used[g]=true; fnd=true; break; }
        if(!fnd){ bool emp=false; for(int i=0;i<n;i++) if(e[2*i]>=e[2*i+1]) emp=true; if(!emp) failAt(li,key,"split: expected child not found"); }
      }
    } else if(!strcmp(how,"dec")){
      Cd z=C(t[3+2*n]); const char* k=t[4+2*n];
      count(key+string(" ")+k);
      bool okd=true;
      if(!strcmp(k,"L")) okd=J(li,key,"dec L: z > Z71",[&]{ double zz=z71_lo(F); return zz>=0 && z.hi<=zz; }());
      else if(!strcmp(k,"D")) okd=J(li,key,"dec D: DC(F,z) not verified",DC(F,z.hi));
      else { failAt(li,key,"unknown k"); okd=false; }
      if(!okd && n%2==0) fallback(key,discB(n,a,b,0));
      if(n!=2 && n!=4) failAt(li,key,"dec at n not in {2,4}");
      QCtx qc; qc.ctx = n==2? M3 : M5; qc.Fp=F; qc.n=n; for(int i=0;i<n;i++){ qc.ba[i]=a[i]; qc.bb[i]=b[i]; }
      vector<Leaf> leaves; runQList(qc,"dec-Q",z,b[n-1],n,leaves);
      double pra[8],prb[8]; for(int i=0;i<n;i++){ pra[i]=D(t[2+2*i]); prb[i]=D(t[3+2*i]); } clipD(n,pra,prb);
      // GB groups
      for(auto& lf:leaves){
        size_t gi=pos; auto& gt=next();
        if(!is(gt,"G")){ failAt(gi,"format","expected G"); return; }
        if(D(gt[1])!=lf.rl||D(gt[2])!=lf.ru||D(gt[3])!=lf.rz) failAt(gi,"GB","G l u z does not match Q leaf");
        vector<Sub> saveSubs=subs; subs=lf.subs;
        vector<Item> items;
        while(is(peek(),"B")){
          Item it; it.start=pos; double l0=loss, fb0=lossFB; it.f0=fails.size(); it.g0=gaps.size();
          Cd ca[8],cb[8]; double xa[8],xb[8];
          gbChild(n,pra,prb,lf,ca,cb,xa,xb);
          it.lo=ca[n+1]; it.hi=cb[n+1]; it.dloss=loss-l0; it.dfb=lossFB-fb0; it.f1=fails.size(); it.g1=gaps.size();
          items.push_back(it);
        }
        if(!is(next(),"GE")) failAt(pos-1,"format","expected GE");
        size_t endPos=pos;
        cover("GB-child",lf.z,lf.u,items,n+1,nullptr,[&](vector<Leaf>&, Cd& lo, Cd& hi){
          Cd ca[8],cb[8]; double xa[8],xb[8]; gbChild(n,pra,prb,lf,ca,cb,xa,xb); lo=ca[n+1]; hi=cb[n+1]; });
        pos=endPos;
        subs=saveSubs;
      }
      if(!is(next(),"BE")) failAt(pos-1,"format","expected BE");
    } else if(!strcmp(how,"rr4")){
      if(n!=4) failAt(li,key,"rr4 with n != 4");
      size_t ci=pos; auto& ct=next();
      if(!is(ct,"C")){ failAt(ci,"format","expected C"); return; }
      string ck=string("C ")+ct[1]; count(ck);
      if(!strcmp(ct[1],"val")){ addLoss("C val",discB(4,a,b,1)); }
      else if(!strcmp(ct[1],"pcd")){
        Cd v=C(ct[2]); if(!ceq(v,a[3])) failAt(ci,ck,"v != a_4");
        if(!J(ci,ck,"PCD2 (with c_u<3v) not verified",PCD(F,min(v.lo,a[3].lo),2,true))) fallback(ck,discB(4,a,b,1));
      }
      else failAt(ci,ck,"unknown C");
      RCtx rc; rc.part=4; rc.n=4; for(int i=0;i<4;i++){ rc.a[i]=a[i]; rc.b[i]=b[i]; }
      handleR(rc,"p4");
      if(!is(next(),"BE")) failAt(pos-1,"format","expected BE");
    } else {
      failAt(li,key,"unknown B how");
    }
  }
  // one GB child (n+2 dims) with prefix check against (parent box, leaf)
  void gbChild(int n, const double* pa, const double* pb, const Leaf& lf, Cd* ca, Cd* cb, double* xa, double* xb){
    size_t bi=pos;
    handleB(n+2,ca,cb,xa,xb);
    // structure: the record's doubles against the parent's (clipped) doubles and the leaf, as the program writes them
    double ya[8],yb[8],ea[8],eb[8]; bool same=true;
    for(int i=0;i<n+2;i++){ ya[i]=xa[i]; yb[i]=xb[i]; }
    for(int i=0;i<n;i++){ ea[i]=pa[i]; eb[i]=pb[i]; }
    ea[n]=lf.rl; eb[n]=lf.ru; ea[n+1]=xa[n+1]; eb[n+1]=xb[n+1];
    for(int i=0;i<=n;i++) if(ya[i]!=ea[i]||yb[i]!=eb[i]) same=false;
    if(!same){ clipD(n+2,ya,yb); clipD(n+2,ea,eb); bool s2=true; for(int i=0;i<n+2;i++) if(ya[i]!=ea[i]||yb[i]!=eb[i]) s2=false; if(!s2) failAt(bi,"GB","child box prefix mismatch"); }
    // meaning: slot n of the child must cover the (possibly widened) leaf
    if(!(ca[n].v<=lf.l.v && cb[n].v>=lf.u.v)) failAt(bi,"GB","child slot n does not cover the leaf [l,u]");
  }

  // ---------- Q
  struct RCtx;
  struct QCtx { int ctx; vector<Rng> Fp; int n=0; Cd ba[8], bb[8]; Cd l4, u4; double betaI_hi=0; RCtx* rc=nullptr; };
  bool qEmptyCond(const QCtx& qc, const Cd& l){
    if(qc.ctx==M3){ double s=add_dn(add_dn(qc.ba[0].lo,qc.ba[1].lo),mul_dn(2.0,l.lo)); return s>add_up(ONE,EPSP); }
    if(qc.ctx==S5){ return add_dn(qc.l4.lo,mul_dn(2.0,l.lo)) > add_up(qc.betaI_hi,EPSP); }
    return false;
  }
  void runQList(QCtx& qc, const string& where, const Cd& L0, const Cd& U0, int minSlot, vector<Leaf>& leaves){
    vector<Item> items;
    while(is(peek(),"Q")){
      Item it; it.start=pos; double l0=loss, fb0=lossFB; it.f0=fails.size(); it.g0=gaps.size(); it.lv0=leaves.size();
      handleQ(qc,leaves,&it.lo,&it.hi);
      it.dloss=loss-l0; it.dfb=lossFB-fb0; it.f1=fails.size(); it.g1=gaps.size(); it.lv1=leaves.size();
      items.push_back(it);
    }
    if(!is(next(),"QE")) failAt(pos-1,"format","expected QE");
    size_t endPos=pos;
    cover(where,L0,U0,items,minSlot,&leaves,[&](vector<Leaf>& tmp, Cd& lo, Cd& hi){ handleQ(qc,tmp,&lo,&hi); });
    pos=endPos;
  }
  void resolveTiny(const QCtx& qc, const Cd& l, const Cd& u, const string& where){
    vector<Rng> F=qc.Fp; F.push_back(R_of(l,u));
    string res;
    if(qEmptyCond(qc,l)) res="empty";
    else if(DC(F,u.hi)) res="dc";
    else if(PCD(F,l.lo,0,false)) res="pcd";
    else { res="UNRESOLVED"; failAt(pos? pos-1:0,"tiny",where+" tiny piece not certified"); }
    gaps.push_back({box,where,"Q tiny",(double)(l.v/2000),(double)(u.v/2000),(double)((u.v-l.v)/2000),"tiny "+res,false});
  }
  void handleQ(QCtx& qc, vector<Leaf>& leaves, Cd* ol, Cd* ou){
    size_t li=pos; auto& t=next();
    if(!is(t,"Q")||t.size()<4){ failAt(li,"format","expected Q"); return; }
    Cd l=effL(C(t[1])), u=effU(C(t[2])); *ol=l; *ou=u;
    const char* how=t[3];
    string key=string("Q ")+how; count(key); count(string("Q@")+ctxname(qc.ctx)+" "+how);
    vector<Rng> F=qc.Fp; F.push_back(R_of(l,u));
    if(!strcmp(how,"tiny")){
      if(!rerun) ntiny++; resolveTiny(qc,l,u,"Q-tiny");
    } else if(!strcmp(how,"empty")){
      if(qc.ctx==M5||qc.ctx==R5) failAt(li,key,"empty not allowed in this context");
      else J(li,key,"empty condition not satisfied",qEmptyCond(qc,l));
    } else if(!strcmp(how,"dc")){
      Cd w=effU(C(t[4])); if(!ceq(w,u)) failAt(li,key,"w != u");
      J(li,key,string("DC not verified [")+ctxname(qc.ctx)+"]",DC(F,max(w.hi,u.hi)));
    } else if(!strcmp(how,"pcd")){
      Cd v=effL(C(t[4])); if(!ceq(v,l)) failAt(li,key,"v != l");
      J(li,key,"PCD not verified",PCD(F,min(v.lo,l.lo),0,false));
    } else if(!strcmp(how,"dec")){
      Cd z=C(t[4]); const char* k=t[5]; count(key+" "+k);
      if(!strcmp(k,"L")) J(li,key,"dec L: z > Z71",[&]{ double zz=z71_lo(F); return zz>=0 && z.hi<=zz; }());
      else if(!strcmp(k,"D")) J(li,key,"dec D: DC not verified",DC(F,z.hi));
      else failAt(li,key,"unknown k");
      Leaf lf; lf.l=l; lf.u=u; lf.z=z; lf.rl=D(t[1]); lf.ru=D(t[2]); lf.rz=D(t[4]); lf.F=F; lf.subs=subs;
      leaves.push_back(lf);
    } else if(!strcmp(how,"bisect")){
      double rl=D(t[1]), ru=D(t[2]); double m=(rl+ru)/2;
      vector<pair<double,double>> ch;
      for(int c=0;c<2;c++){
        if(!is(peek(),"Q")){ failAt(pos,key,"missing bisect child"); break; }
        size_t ci=pos; Cd cl,cu; handleQ(qc,leaves,&cl,&cu); ch.push_back({D(toks[ci][1]),D(toks[ci][2])});
      }
      bool ok = ch.size()==2 && ((ch[0].first==rl&&ch[0].second==m&&ch[1].first==m&&ch[1].second==ru)||(ch[1].first==rl&&ch[1].second==m&&ch[0].first==m&&ch[0].second==ru));
      if(!ok) failAt(li,key,"bisect children are not [l,m],[m,u]");
    } else if(!strcmp(how,"rr3")||!strcmp(how,"rr3c")||!strcmp(how,"rr3c3")||!strcmp(how,"pcdrr3")){
      if(qc.ctx!=M3) failAt(li,key,"role reversal outside M3");
      double num=sub_up(sub_up(sub_up(ONE,qc.ba[0].lo),qc.ba[1].lo),l.lo);
      double uu3=div_up(num,l.lo);
      int lim = !strcmp(how,"rr3")?2 : !strcmp(how,"rr3c3")?4 : 3;
      if(!(uu3 < (double)lim)) failAt(li,key,"uu3 too large for the number of R parts");
      if(!strcmp(how,"pcdrr3")){ Cd v=effL(C(t[4])); if(!ceq(v,l)) failAt(li,key,"v != l"); J(li,key,"PCD2 not verified",PCD(F,min(v.lo,l.lo),2,true)); }
      RCtx rc; rc.n=3; for(int i=0;i<2;i++){ rc.a[i]=qc.ba[i]; rc.b[i]=qc.bb[i]; } rc.a[2]=l; rc.b[2]=u;
      vector<const char*> parts;
      if(!strcmp(how,"rr3")||!strcmp(how,"pcdrr3")) parts={"p"};
      else if(!strcmp(how,"rr3c")) parts={"p","c2"};
      else parts={"p","c2","c3"};
      for(auto p:parts){ RCtx r2=rc; r2.part= !strcmp(p,"p")?1: !strcmp(p,"c2")?2:3; handleR(r2,p); }
      if(!is(next(),"QR")) failAt(pos-1,"format","expected QR");
    } else {
      failAt(li,key,"unknown Q how");
    }
  }

  // ---------- R
  struct RCtx { int part=1; int n=3; Cd a[8], b[8]; int I=0; double betaI_hi=0; vector<Rng> rho; RMeas rm; };
  void ensure_rm(RCtx& rc){
    if(rc.rm.done) return;
    double a[8],b[8]; for(int i=0;i<rc.n;i++){ a[i]=max(0.0,UL(rc.a[i].lo)); b[i]=UH(rc.b[i].hi); }
    int part = rc.part==4? 1 : rc.part;
    compute_rmeas(rc.rm, rc.n, a, b, rc.I, part, rc.n==3? 8 : 5);
  }
  void handleR(RCtx& rc, const char* partExp){
    size_t li=pos; auto& t=next();
    if(!is(t,"R")){ failAt(li,"format","expected R"); return; }
    if(strcmp(t[1],partExp)) failAt(li,"format",string("R part mismatch, expected ")+partExp);
    const char* how=t[2];
    string key=string("R ")+t[1]+" "+how; count(key);
    int n=rc.n; clipC(n,rc.a,rc.b);
    Cd* a=rc.a; Cd* b=rc.b;
    double sa=0,sb=0; for(int i=0;i<n;i++){ sa=add_dn(sa,a[i].lo); sb=add_up(sb,b[i].hi); }
    double sau=0,sbl=0; for(int i=0;i<n;i++){ sau=add_up(sau,a[i].hi); sbl=add_dn(sbl,b[i].lo); }
    // cofactor exponent s: [s_l, s_u] = [max(0,1-sum b), 1-sum a]; outer enclosure [sl_lo, su_hi], inner [sl_hi, su_lo]
    double sl_lo=max(0.0,sub_dn(ONE,sb)), su_hi=sub_up(ONE,sa);
    double sl_hi=max(0.0,sub_up(ONE,sbl)), su_lo=sub_dn(ONE,sau);
    const Cd& a3=a[n-1];
    if(!strcmp(how,"empty")){
      if(rc.part!=1) failAt(li,key,"empty only for p");
      J(li,key,"empty condition not satisfied", div_up(su_hi,a3.lo) < 1.0);
      return;
    }
    if(!strcmp(how,"none")){
      double k = rc.part==2? 2.0:3.0;
      if(!(rc.part==2||rc.part==3) || !(su_hi < sub_dn(mul_dn(k,a3.lo),(double)TH15))) failAt(li,key,"none condition not satisfied");
      return;
    }
    if(!strcmp(how,"zero")){
      double k = rc.part==2? 2.0:3.0;
      if(!(rc.part==2||rc.part==3) || !(div_up(su_hi,a3.lo) <= k)) failAt(li,key,"zero condition not satisfied");
      return;
    }
    vector<Rng> F=listOf(n,a,b);
    if(!strcmp(how,"pcd")){
      Cd v=C(t[3]); if(!ceq(v,a3)) failAt(li,key,"v != a3");
      bool ok = rc.part==2? PCD(F,min(v.lo,a3.lo),2,false) : rc.part==3? PCD(F,min(v.lo,a3.lo),3,false) : false;
      J(li,key,"PCD2/PCD3 not verified",ok);
      return;
    }
    if(!strcmp(how,"zero2")){
      int I=atoi(t[3]); rc.I=I;
      ensure_rm(rc); double s=0; for(double x:rc.rm.m) s+=x;
      if(s!=0) failAt(li,key,"zero2: weight integral bound is not 0");
      return;
    }
    if(strcmp(how,"full") && strcmp(how,"rev")){ failAt(li,key,"unknown R how"); return; }
    bool rev=!strcmp(how,"rev");
    int I=atoi(t[3]); Cd z=C(t[4]); const char* k=t[5];
    int mcount = rc.part==1?3: rc.part==2?4: rc.part==3?5: 4;
    size_t off = rev? 7 : 6;
    if(t.size()<off+2*mcount){ failAt(li,"format","short R"); return; }
    int np = rc.part==4? 4 : 3;
    if(I<0||I>=np){ failAt(li,key,"bad I"); return; }
    rc.I=I; rc.betaI_hi=b[I].hi;
    if(!(2*a[I].v > b[I].v)) failAt(li,key,"2 alpha_I > beta_I fails");
    if(rc.part==4){
      if(!(sl_lo > a[I].hi)) failAt(li,key,"s4_l > alpha_I fails");
      J(li,key,"2 alpha_I > beta_I + EPS fails", mul_dn(2.0,a[I].lo) > add_up(b[I].hi,EPSP));
    }
    // true rho ranges (outer enclosures) and inner enclosures, for the containment check
    vector<Rng> tro, tri;
    for(int j=0;j<np;j++) if(j!=I){ tro.push_back(R_of(a[j],b[j])); tri.push_back({a[j].hi,b[j].lo}); }
    if(rc.part==1||rc.part==4){ tro.push_back({sl_lo,su_hi}); tri.push_back({sl_hi,su_lo}); }
    else if(rc.part==2){
      tro.push_back({a3.lo, div_up(su_hi,2.0)});                       tri.push_back({a3.hi, div_dn(su_lo,2.0)});
      tro.push_back({max(a3.lo,div_dn(sl_lo,2.0)), sub_up(su_hi,a3.lo)}); tri.push_back({max(a3.hi,div_up(sl_hi,2.0)), sub_dn(su_lo,a3.hi)});
    } else {
      tro.push_back({a3.lo, div_up(su_hi,3.0)});                        tri.push_back({a3.hi, div_dn(su_lo,3.0)});
      tro.push_back({a3.lo, div_up(sub_up(su_hi,a3.lo),2.0)});          tri.push_back({a3.hi, div_dn(sub_dn(su_lo,a3.hi),2.0)});
      tro.push_back({max(a3.lo,div_dn(sl_lo,3.0)), sub_up(su_hi,mul_dn(2.0,a3.lo))}); tri.push_back({max(a3.hi,div_up(sl_hi,3.0)), sub_dn(su_lo,mul_up(2.0,a3.hi))});
    }
    vector<Rng> rho(mcount);
    for(int j=0;j<mcount;j++){
      Cd cl=C(t[off+2*j]), ch=C(t[off+2*j+1]);
      rho[j]={min(cl.lo,tro[j].lo), max(ch.hi,tro[j].hi)};
      // how far the record's range falls short of the true range (inner enclosure: certain shortfall)
      double sh=max(0.0, max(sub_dn(cl.lo,tri[j].lo), sub_dn(tri[j].hi,ch.hi)));
      if(sh>0){ if(!rerun) nrho++; rhoMax=max(rhoMax,sh/SC); if(sh > (double)TH12) failAt(li,key,"rho does not contain the true range (by more than 1e-12)"); }
    }
    rc.rho=rho;
    Cd half=cd_half(b[I]);
    double zz=min(z.hi, half.hi);
    if(!rev && !(z.v>=half.v)){
      // spec 7 gap rule: the full term's range [.., z] leaves (z, beta_I/2] uncovered; widen it up to beta_I/2
      q128 w=half.v-z.v;
      if(w > TH12){ failAt(li,key,"full: z < beta_I/2 (by more than 1e-12)"); }
      else { if(!rerun) gaps.push_back({box,"R-full",string("R ")+t[1]+" full",(double)(z.v/2000),(double)(half.v/2000),(double)(w/2000),"widened",false}); zz=half.hi; }
    }
    if(!strcmp(k,"L")) J(li,key,"R L: z > Z71(rho)",[&]{ double q=z71_lo(rho); return q>=0 && zz<=q; }());
    else if(!strcmp(k,"D")) J(li,key,"R D: DC(rho,z) not verified",DC(rho,zz));
    else failAt(li,key,"unknown k");
    if(!rev) return;
    if(rc.part!=4){
      vector<Item> items;
      if(!is(peek(),"P")) failAt(pos,"format","expected P");
      else {
        PCtx pc; pc.rc=&rc;
        Item it; it.start=pos; double l0=loss, fb0=lossFB; it.f0=fails.size(); it.g0=gaps.size();
        handleP(pc,&it.lo,&it.hi);
        it.dloss=loss-l0; it.dfb=lossFB-fb0; it.f1=fails.size(); it.g1=gaps.size(); items.push_back(it);
        size_t endPos=pos;
        cover("P-root",z,half,items,99,nullptr,[&](vector<Leaf>&, Cd& lo, Cd& hi){ handleP(pc,&lo,&hi); });
        pos=endPos;
      }
      if(!is(next(),"RE")) failAt(pos-1,"format","expected RE");
    } else {
      QCtx qc; qc.ctx=R5; qc.Fp=rho; qc.betaI_hi=b[I].hi; qc.rc=&rc;
      vector<Leaf> leaves; runQList(qc,"R5-Q",z,half,99,leaves);
      handleGX(qc,leaves);
      if(!is(next(),"RE")) failAt(pos-1,"format","expected RE");
    }
  }

  // ---------- P
  struct PCtx { RCtx* rc; };
  double pdisc(RCtx& rc, double l, double u){ // unscaled bounds: l lower, u upper
    ensure_rm(rc);
    if(!(l>0)) return INFINITY;
    double f=sub_up(div_up(1.0,l),div_dn(1.0,u)); if(f<0) f=0;
    double s=0;
    for(int j=0;j<rc.rm.K;j++){ if(rc.rm.m[j]==0) continue;
      double uh=div_up(sub_up(rc.rm.d[j],l),l), ul=div_dn(sub_dn(rc.rm.c[j],u),u);
      s+=rc.rm.m[j]*supE(ul,uh); }
    return s*f*(1+1e-10);
  }
  double pdiscC(RCtx& rc, const Cd& l, const Cd& u){ return pdisc(rc, UL(l.lo), UH(u.hi)); }
  void handleP(PCtx& pc, Cd* ol, Cd* ou){
    size_t li=pos; auto& t=next();
    if(!is(t,"P")||t.size()<4){ failAt(li,"format","expected P"); return; }
    Cd l=effL(C(t[1])), u=effU(C(t[2])); *ol=l; *ou=u;
    const char* how=t[3]; string key=string("P ")+how; count(key);
    RCtx& rc=*pc.rc; double bI=rc.betaI_hi;
    vector<Rng> F=rc.rho; F.push_back(R_of(l,u));
    if(!strcmp(how,"tiny")){
      if(!rerun) ntiny++; addLoss("P tiny disc",pdiscC(rc,l,u));
      gaps.push_back({box,"P-tiny","P tiny",(double)(l.v/2000),(double)(u.v/2000),(double)((u.v-l.v)/2000),"tiny discarded(+)",false});
    } else if(!strcmp(how,"empty")){
      bool c1 = mul_dn(2.0,l.lo) > add_up(bI,EPSP);
      bool c2 = div_up(sub_up(bI,l.lo),l.lo) < 1.0;
      if(!J(li,key,"empty condition not satisfied",c1||c2)) fallback(key,pdiscC(rc,l,u));
    } else if(!strcmp(how,"dc")){
      Cd w=effU(C(t[4])); if(!ceq(w,u)) failAt(li,key,"w != u");
      if(!J(li,key,"DC not verified [P]",DC(F,max(w.hi,u.hi)))) fallback(key,pdiscC(rc,l,u));
    } else if(!strcmp(how,"pcd")){
      Cd v=effL(C(t[4])); if(!ceq(v,l)) failAt(li,key,"v != l");
      if(!J(li,key,"PCD not verified [P]",PCD(F,min(v.lo,l.lo),0,false))) fallback(key,pdiscC(rc,l,u));
    } else if(!strcmp(how,"disc")){
      addLoss("P disc",pdiscC(rc,l,u));
    } else if(!strcmp(how,"bisect")){
      double rl=D(t[1]), ru=D(t[2]); double m=(rl+ru)/2; vector<pair<double,double>> ch;
      for(int c=0;c<2;c++){ if(!is(peek(),"P")){ failAt(pos,key,"missing bisect child"); break; } size_t ci=pos; Cd cl,cu; handleP(pc,&cl,&cu); ch.push_back({D(toks[ci][1]),D(toks[ci][2])}); }
      bool ok = ch.size()==2 && ((ch[0].first==rl&&ch[0].second==m&&ch[1].first==m&&ch[1].second==ru)||(ch[1].first==rl&&ch[1].second==m&&ch[0].first==m&&ch[0].second==ru));
      if(!ok) failAt(li,key,"bisect children are not [l,m],[m,u]");
    } else if(!strcmp(how,"six")){
      if(rc.part!=1) failAt(li,key,"six outside part p");
      Cd z=C(t[4]); const char* k=t[5]; count(key+" "+k);
      bool oks=true;
      if(!strcmp(k,"L")) oks=J(li,key,"six L: z > Z71",[&]{ double zz=z71_lo(F); return zz>=0 && z.hi<=zz; }());
      else if(!strcmp(k,"D")) oks=J(li,key,"six D: DC not verified",DC(F,z.hi));
      else { failAt(li,key,"unknown k"); oks=false; }
      if(!oks) fallback(key,pdiscC(rc,l,u));
      QCtx qc; qc.ctx=S5; qc.Fp=F; qc.l4=l; qc.u4=u; qc.betaI_hi=bI; qc.rc=&rc;
      vector<Leaf> leaves; runQList(qc,"six-Q",z,u,99,leaves);
      handleGX(qc,leaves);
      if(!is(next(),"PE")) failAt(pos-1,"format","expected PE");
    } else failAt(li,key,"unknown P how");
  }

  // ---------- GX / X
  double xdisc(const QCtx& qc, const Cd& l5, const Cd& u5, const Cd& xl, const Cd& xu){
    RCtx& rc=*qc.rc; ensure_rm(rc);
    double L5=UL(l5.lo), U5=UH(u5.hi), XL=UL(xl.lo), XU=UH(xu.hi);
    if(!(XL>0)) return INFINITY;
    double m;
    if(qc.ctx==S5){ double lo[3]={UL(qc.l4.lo),L5,XL}, hi[3]={UH(qc.u4.hi),U5,XU}; m=ordmeas(3,lo,hi,nullptr,nullptr); }
    else { double lo[2]={L5,XL}, hi[2]={U5,XU}; m=ordmeas(2,lo,hi,nullptr,nullptr); }
    if(m==0) return 0;
    double s=0;
    for(int j=0;j<rc.rm.K;j++){ if(rc.rm.m[j]==0) continue;
      double num_hi = sub_up(sub_up(rc.rm.d[j], qc.ctx==S5? UL(qc.l4.lo):0.0), L5); num_hi=sub_up(num_hi,XL);
      double num_lo = sub_dn(sub_dn(rc.rm.c[j], qc.ctx==S5? UH(qc.u4.hi):0.0), U5); num_lo=sub_dn(num_lo,XU);
      double uh=div_up(num_hi,XL), ul=div_dn(num_lo,XU);
      s+=rc.rm.m[j]*supE(ul,uh); }
    return s*m*(1+1e-10);
  }
  void handleX(QCtx& qc, const Leaf& lf, Cd* ol, Cd* ou){
    size_t xi=pos; auto& xt=next();
    if(!is(xt,"X")||xt.size()<4){ failAt(xi,"format","expected X"); return; }
    Cd xl=effL(C(xt[1])), xu=effU(C(xt[2])); *ol=xl; *ou=xu; const char* how=xt[3];
    string key=string("X ")+how; count(key);
    vector<Rng> F6=lf.F; F6.push_back(R_of(xl,xu));
    double bI=qc.betaI_hi; const Cd& l5=lf.l;
    if(!strcmp(how,"empty")){
      bool c0 = xl.v>=lf.u.v;
      bool c1 = qc.ctx==S5? add_dn(add_dn(qc.l4.lo,l5.lo),mul_dn(2.0,xl.lo)) > add_up(bI,EPSP) : add_dn(l5.lo,mul_dn(2.0,xl.lo)) > add_up(bI,EPSP);
      double num = qc.ctx==S5? sub_up(sub_up(sub_up(bI,qc.l4.lo),l5.lo),xl.lo) : sub_up(sub_up(bI,l5.lo),xl.lo);
      bool c2 = div_up(num,xl.lo) < 1.0;
      if(!J(xi,key,"empty condition not satisfied",c0||c1||c2)) fallback(key,xdisc(qc,lf.l,lf.u,xl,xu));
    } else if(!strcmp(how,"dc")){
      Cd w=effU(C(xt[4])); if(!ceq(w,xu)) failAt(xi,key,"w != x_u");
      if(!J(xi,key,"DC not verified [X]",DC(F6,max(w.hi,xu.hi)))) fallback(key,xdisc(qc,lf.l,lf.u,xl,xu));
    } else if(!strcmp(how,"pcd")){
      Cd v=effL(C(xt[4])); if(!ceq(v,xl)) failAt(xi,key,"v != x_l");
      if(!J(xi,key,"PCD not verified [X]",PCD(F6,min(v.lo,xl.lo),0,false))) fallback(key,xdisc(qc,lf.l,lf.u,xl,xu));
    } else if(!strcmp(how,"disc")){
      addLoss(string("X disc ")+ctxname(qc.ctx),xdisc(qc,lf.l,lf.u,xl,xu));
    } else failAt(xi,key,"unknown X how");
  }
  void handleGX(QCtx& qc, vector<Leaf>& leaves){
    for(auto& lf:leaves){
      size_t gi=pos; auto& gt=next();
      if(!is(gt,"G")){ failAt(gi,"format","expected G (GX)"); return; }
      if(D(gt[1])!=lf.rl||D(gt[2])!=lf.ru||D(gt[3])!=lf.rz) failAt(gi,"GX","G l u z does not match Q leaf");
      vector<Sub> saveSubs=subs; subs=lf.subs;
      vector<Item> items;
      while(is(peek(),"X")){
        Item it; it.start=pos; double l0=loss, fb0=lossFB; it.f0=fails.size(); it.g0=gaps.size();
        handleX(qc,lf,&it.lo,&it.hi);
        it.dloss=loss-l0; it.dfb=lossFB-fb0; it.f1=fails.size(); it.g1=gaps.size(); items.push_back(it);
      }
      if(!is(next(),"GE")) failAt(pos-1,"format","expected GE (GX)");
      size_t endPos=pos;
      cover("X",lf.z,lf.u,items,99,nullptr,[&](vector<Leaf>&, Cd& lo, Cd& hi){ handleX(qc,lf,&lo,&hi); });
      pos=endPos;
      subs=saveSubs;
    }
  }

  // ---------- box
  void runBox(char* text, BoxResult& res, Cd tbox[4]){
    L.clear(); toks.clear(); pos=0; loss=0; lossFB=0; ntiny=0; nrho=0; subs.clear(); rerun=0;
    char* p=text;
    while(*p){ char* e=strchr(p,'\n'); if(e) *e=0; L.push_back(p); if(!e) break; p=e+1; }
    while(!L.empty() && L.back()[0]==0) L.pop_back();
    toks.resize(L.size());
    for(size_t i=0;i<L.size();i++){ char* s=L[i]; vector<const char*>& tk=toks[i];
      while(*s){ while(*s==' ') *s++=0; if(!*s) break; tk.push_back(s); while(*s && *s!=' ') s++; } }
    auto& t=next();
    if(!is(t,"T")){ failAt(0,"format","expected T"); res.done=true; return; }
    box=atoi(t[1]); res.idx=box;
    for(int i=0;i<4;i++) tbox[i]=C(t[2+i]);
    Cd ca[8],cb[8]; double xa[8],xb[8];
    handleB(2,ca,cb,xa,xb);
    { Cd ta[2]={tbox[0],tbox[2]}, tb[2]={tbox[1],tbox[3]}; clipC(2,ta,tb); clipC(2,ca,cb);
      if(!ceq(ta[0],ca[0])||!ceq(tb[0],cb[0])||!ceq(ta[1],ca[1])||!ceq(tb[1],cb[1])) failAt(1,"T","B(2) differs from T box after clip"); }
    size_t ei=pos; auto& te=next();
    if(!is(te,"TE")) failAt(ei,"format","expected TE");
    else { if(atoi(te[1])!=box) failAt(ei,"format","TE idx mismatch"); res.te=D(te[2]); }
    if(!eof()) failAt(pos,"format","trailing records after TE");
    long nf=0, ng=0; for(auto& f:fails) if(!f.dead && f.box==box) nf++; for(auto& g:gaps) if(!g.dead && g.box==box) ng++;
    res.loss=loss; res.lossFB=lossFB; res.nfail=nf; res.ngap=ng; res.ntiny=ntiny; res.nrho=nrho; res.done=true;
  }
};

// ------------------------------------------------------------ main: reader (digests) + workers
static string md5hex(const string& s){
  unsigned char d[EVP_MAX_MD_SIZE]; unsigned int n=0;
  EVP_Digest(s.data(), s.size(), d, &n, EVP_md5(), nullptr);
  static const char* hx="0123456789abcdef"; string o; for(unsigned i=0;i<n;i++){ o+=hx[d[i]>>4]; o+=hx[d[i]&15]; } return o;
}
struct Job { string text; };
int main(int argc, char** argv){
  if(argc<5){ fprintf(stderr,"usage: chk2 cert.gz gmtable zetatable outdir [nthreads] [boxlist]\n"); return 1; }
  auto T0=chrono::steady_clock::now();
  string cert=argv[1], gm=argv[2], zt=argv[3], out=argv[4];
  int NT = argc>5? atoi(argv[5]) : 4;
  set<int> only; if(argc>6){ FILE* f=fopen(argv[6],"r"); int x; while(fscanf(f,"%d",&x)==1) only.insert(x); fclose(f); }
  if(getenv("NOHB")) OPT_NOHB=atoi(getenv("NOHB"));
  if(getenv("DROP")) OPT_DROP=atoi(getenv("DROP"));
  if(getenv("CELLTOL")) OPT_CELLTOL=atof(getenv("CELLTOL"));
  if(!GT.load(gm)||!ZT.load(zt)){ fprintf(stderr,"table load failed\n"); return 1; }
  if(GT.N!=2000||ZT.N!=2000){ fprintf(stderr,"tables must have N=2000 (scaled indices)\n"); return 1; }
  long asym=0; for(int i=0;i<=GT.N;i++) for(int j=0;j<=GT.N;j++) if(GT.cell(i,j)!=GT.cell(j,i)) asym++;
  gzFile gz=gzopen(cert.c_str(),"rb"); if(!gz){ fprintf(stderr,"open cert failed\n"); return 1; }
  gzbuffer(gz,1<<20);
  static char buf[1<<20];
  if(!gzgets(gz,buf,sizeof buf)){ fprintf(stderr,"empty cert\n"); return 1; }
  string header=buf;
  double rH=0;
  { const char* p=strstr(buf,"r="); if(p) rH=strtod(p+2,nullptr); p=strstr(buf,"EPS="); if(p) EPS0=strtod(p+4,nullptr); }
  if(fabs(rH*2000-96)>1e-9){ fprintf(stderr,"this checker is written for r = 96/2000\n"); return 1; }
  init_consts();
  fprintf(stderr,"r=%.17g EPS=%.17g margin(scaled)=%.17g GM N=%d kit=%d asym=%ld ZT N=%d kit=%d HB=%d DROP=%d\n",rH,EPS0,EPSP,GT.N,GT.kit,asym,ZT.N,ZT.kit,!OPT_NOHB,OPT_DROP);

  deque<Job> q; mutex mu; condition_variable cv, cvp; bool fin=false; const size_t QMAX=64;
  vector<BoxResult> results; mutex rmu;
  vector<Fail> allFails; vector<GapRec> allGaps; map<string,long> allCnt; map<string,double> allLoss, allFB;
  SnapCount allSC; double rhoMax=0;
  vector<pair<int,array<Cd,4>>> tboxes;
  long nlines=1;
  auto worker=[&](){
    Worker W;
    while(true){
      Job j;
      { unique_lock<mutex> lk(mu); cv.wait(lk,[&]{return fin||!q.empty();}); if(q.empty()&&fin) break; j=move(q.front()); q.pop_front(); }
      cvp.notify_one();
      BoxResult r; Cd tb[4];
      W.fails.clear(); W.gaps.clear(); W.cnt.clear(); W.lossBy.clear(); W.fbBy.clear(); W.sc=SnapCount(); W.rhoMax=0;
      W.runBox(&j.text[0], r, tb);
      lock_guard<mutex> lk(rmu);
      results.push_back(r);
      for(auto&f:W.fails) if(!f.dead) allFails.push_back(f);
      for(auto&g:W.gaps) if(!g.dead) allGaps.push_back(g);
      for(auto&c:W.cnt) allCnt[c.first]+=c.second; for(auto&c:W.lossBy) allLoss[c.first]+=c.second; for(auto&c:W.fbBy) allFB[c.first]+=c.second;
      allSC.parsed+=W.sc.parsed; allSC.snapped+=W.sc.snapped; allSC.snappedMoved+=W.sc.snappedMoved; allSC.near+=W.sc.near;
      rhoMax=max(rhoMax,W.rhoMax);
      tboxes.push_back({r.idx,{tb[0],tb[1],tb[2],tb[3]}});
      if(results.size()%100==0){ fprintf(stderr,"boxes done %zu (%.0fs)\n",results.size(),chrono::duration<double>(chrono::steady_clock::now()-T0).count()); }
    }
  };
  vector<thread> th; for(int i=0;i<NT;i++) th.emplace_back(worker);
  string cur; bool inbox=false; int curidx=-1; bool keep=true;
  vector<pair<int,string>> boxmd5; bool orderOK=true; int lastIdx=-1;
  while(gzgets(gz,buf,sizeof buf)){
    nlines++;
    size_t len=strlen(buf);
    if(buf[0]=='T' && buf[1]==' '){ inbox=true; cur.clear(); curidx=atoi(buf+2); keep = only.empty()||only.count(curidx); }
    if(inbox) cur.append(buf,len);
    if(buf[0]=='T' && buf[1]=='E' && buf[2]==' '){
      inbox=false;
      boxmd5.push_back({curidx,md5hex(cur)});
      if(curidx<=lastIdx) orderOK=false; lastIdx=curidx;
      if(keep){ unique_lock<mutex> lk(mu); cvp.wait(lk,[&]{return q.size()<QMAX;}); q.push_back({move(cur)}); cur=string(); cv.notify_one(); }
    }
  }
  gzclose(gz);
  { lock_guard<mutex> lk(mu); fin=true; } cv.notify_all();
  for(auto&t:th) t.join();
  // content digest (spec 8): md5 of "idx boxmd5\n" lines in index order (번호 순)
  sort(boxmd5.begin(),boxmd5.end());
  string dg; for(auto&b:boxmd5){ dg+=to_string(b.first); dg+=' '; dg+=b.second; dg+='\n'; }
  string content=md5hex(dg);

  sort(results.begin(),results.end(),[](const BoxResult&a,const BoxResult&b){return a.idx<b.idx;});
  string tcov="not checked (subset run)";
  if(only.empty()){
    // T boxes must tile {r <= a2 <= a1 <= 1/2, a1 + 2 a2 <= 1}; with snapped corners this is exact integer arithmetic (units 1/2000)
    long notgrid=0; vector<array<long,5>> T;
    for(auto&t:tboxes){ array<long,5> k{}; k[0]=t.first; for(int c=0;c<4;c++){ if(!t.second[c].snap) notgrid++; k[c+1]=(long)t.second[c].v; } T.push_back(k); }
    vector<long> xs,ys; for(auto&t:T){ xs.push_back(t[1]); xs.push_back(t[2]); ys.push_back(t[3]); ys.push_back(t[4]); }
    sort(xs.begin(),xs.end()); xs.erase(unique(xs.begin(),xs.end()),xs.end()); sort(ys.begin(),ys.end()); ys.erase(unique(ys.begin(),ys.end()),ys.end());
    map<pair<int,int>,int> cov;
    for(auto&t:T){ int i0=lower_bound(xs.begin(),xs.end(),t[1])-xs.begin(), i1=lower_bound(xs.begin(),xs.end(),t[2])-xs.begin();
      int j0=lower_bound(ys.begin(),ys.end(),t[3])-ys.begin(), j1=lower_bound(ys.begin(),ys.end(),t[4])-ys.begin();
      for(int i=i0;i<i1;i++) for(int j=j0;j<j1;j++) cov[{i,j}]++; }
    long miss=0, over=0;
    for(size_t i=0;i+1<xs.size();i++) for(size_t j=0;j+1<ys.size();j++){
      long x0=xs[i],x1=xs[i+1],y0=ys[j],y1=ys[j+1];
      bool meets = x0<1000 && y0<1000 && y0<x1 && x0+2*y0<2000 && y1>96 && x1>96;
      auto it=cov.find({(int)i,(int)j});
      if(meets && it==cov.end()) miss++;
      if(it!=cov.end() && it->second>1) over++;
    }
    long outside=0; for(auto&t:T) if(!(t[3]<t[2] && t[1]+2*t[3]<2000)) outside++;
    char b2[400]; snprintf(b2,sizeof b2,"%zu boxes; corners off the grid %ld; min a2 %ld/2000, max a1 %ld/2000; uncovered cells of the region %ld; cells covered more than once %ld; boxes not meeting the region %ld",
      T.size(),notgrid,ys.empty()?0:ys[0],xs.empty()?0:xs.back(),miss,over,outside);
    tcov=b2;
  }
  double secs=chrono::duration<double>(chrono::steady_clock::now()-T0).count();
  FILE* f=fopen((out+"/perbox.tsv").c_str(),"w");
  fprintf(f,"idx\tmyloss\tTE\tratio\tnfail\tngap\tntiny\tnrho\tfallbackloss\n");
  double tot=0, tote=0, totfb=0; long nf=0, ntiny=0, nrho=0;
  for(auto&r:results){ fprintf(f,"%d\t%.12e\t%.12e\t%.6f\t%ld\t%ld\t%ld\t%ld\t%.6e\n",r.idx,r.loss,r.te,r.te>0? r.loss/r.te:0,r.nfail,r.ngap,r.ntiny,r.nrho,r.lossFB); tot+=r.loss; tote+=r.te; nf+=r.nfail; totfb+=r.lossFB; ntiny+=r.ntiny; nrho+=r.nrho; }
  fclose(f);
  f=fopen((out+"/fails.tsv").c_str(),"w");
  for(auto&x:allFails) fprintf(f,"%d\t%ld\t%s\t%s\t%s\n",x.box,x.line,x.kind.c_str(),x.why.c_str(),x.rec.c_str());
  fclose(f);
  f=fopen((out+"/gaps.tsv").c_str(),"w");
  fprintf(f,"box\twhere\ttouching_piece\tlo\thi\twidth\tresult\n");
  map<string,long> gapBy; double gmax=0;
  for(auto&g:allGaps){ fprintf(f,"%d\t%s\t%s\t%.17g\t%.17g\t%.3g\t%s\n",g.box,g.where.c_str(),g.touch.c_str(),g.lo,g.hi,g.width,g.res.c_str()); gapBy[g.where+" | "+g.touch+" | "+g.res]++; gmax=max(gmax,g.width); }
  fclose(f);
  f=fopen((out+"/boxmd5.txt").c_str(),"w"); for(auto&b:boxmd5) fprintf(f,"%d %s\n",b.first,b.second.c_str()); fclose(f);
  f=fopen((out+"/summary.txt").c_str(),"w");
  fprintf(f,"checker: chk2 (CERT_SPEC 26cd99e + b9f5f1e 7장)  HB=%d DROP=%d threads=%d time=%.1fs\n",!OPT_NOHB,OPT_DROP,NT,secs);
  fprintf(f,"header: %s",header.c_str());
  fprintf(f,"lines read: %ld\nboxes: %zu (file order ascending: %s)\nT-box grid: %s\n",nlines,results.size(),orderOK?"yes":"no",tcov.c_str());
  fprintf(f,"content digest: %s\n",content.c_str());
  fprintf(f,"total checker loss bound: %.10f\nsum of TE (program): %.10f\nfailures: %ld\nfallback loss (failed claims discarded): %.10f\n",tot,tote,nf,totfb);
  fprintf(f,"coordinates parsed: %ld, snapped to k/2000: %ld (of which not exactly k/2000 as doubles: %ld), within (1e-15, 1e-12) of the grid: %ld\n",allSC.parsed,allSC.snapped,allSC.snappedMoved,allSC.near);
  fprintf(f,"gaps after snapping: %zu (largest width %.3g)\ntiny pieces: %ld\nrho shorter than the true range: %ld (largest %.3g)\n",allGaps.size(),gmax,ntiny,nrho,rhoMax);
  fprintf(f,"GM table asymmetric cells: %ld\n",asym);
  fprintf(f,"\ngaps by place | touching piece | result:\n"); for(auto&c:gapBy) fprintf(f,"  %-50s %ld\n",c.first.c_str(),c.second);
  fprintf(f,"\nrecord counts:\n"); for(auto&c:allCnt) fprintf(f,"  %-24s %ld\n",c.first.c_str(),c.second);
  fprintf(f,"\nloss by kind:\n"); for(auto&c:allLoss) fprintf(f,"  %-44s %.10f\n",c.first.c_str(),c.second);
  fprintf(f,"\nfallback loss by kind:\n"); for(auto&c:allFB) fprintf(f,"  %-24s %.10f\n",c.first.c_str(),c.second);
  fprintf(f,"\ncheck_factors calls: %ld, DC passed by HB single: %ld, by HB joint: %ld\n",(long)g_cf_calls,(long)g_hb_single,(long)g_hb_joint);
  fprintf(f,"table queries on a segment or point (closed-cell coverage): covered %ld, not covered %ld\n",(long)g_degen[1],(long)g_degen[0]);
  if(OPT_CELLTOL>0) fprintf(f,"DIAGNOSTIC CELLTOL=%g (scaled) was on: %ld table queries passed only by it\n",OPT_CELLTOL,(long)g_flip);
  fclose(f);
  fprintf(stderr,"TOTAL %.10f TE %.10f fails %ld fallback %.10f gaps %zu digest %s time %.1fs\n",tot,tote,nf,totfb,allGaps.size(),content.c_str(),secs);
  return 0;
}
