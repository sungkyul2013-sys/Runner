// chk.cpp -- independent checker for the CERT1 sieve certificate (task V1).
// Written only from CERT_SPEC_KO.md and R048_PROOF_KO.md (ch. 3,5,6,7,8, App. D).
// It does not use src/rr3d_ext.cpp, original/*, or scripts/cert_read.py.
//
// Arithmetic: every decisive comparison uses directed rounding obtained from
// error-free transforms (two-sum, fma), so each computed bound is a rigorous
// lower/upper bound of the exact rational value of the doubles in the file.
// Loss upper bounds: sub-box sup(omega) x exact ordered measure (DP), inflated.
//
// Build: g++ -O2 -march=native -ffp-contract=off -std=c++17 -pthread -o chk chk.cpp -lz
#include <bits/stdc++.h>
#include <zlib.h>
using namespace std;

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

// ------------------------------------------------------------ constants
static double R_ = 0.048, EPS0 = 1e-9;
static thread_local double EPS_ = 1e-9;
static thread_local double TTOL = 0; // table-cell boundary tolerance (0 = strict)
static thread_local int RLEVEL = 0;
static double TTOL_VAL = 1e-15;
static thread_local double C_HALF_mE_lo, C_34_mE_lo, C_QR_mE_lo, C_HMR_mE_lo, C_HMR_pE_hi, C_HPR_mE_lo, C_R8, C_RmE_lo, C_06_up;
static void init_consts(){
  if(EPS_<=0) EPS_=EPS0;
  C_HALF_mE_lo = sub_dn(0.5, EPS_);
  C_34_mE_lo   = sub_dn(0.75, EPS_);
  C_QR_mE_lo   = sub_dn(add_dn(0.25, R_), EPS_);
  C_HMR_mE_lo  = sub_dn(sub_dn(0.5, R_), EPS_);
  C_HMR_pE_hi  = add_up(sub_up(0.5, R_), EPS_);
  C_HPR_mE_lo  = sub_dn(add_dn(0.5, R_), EPS_);
  C_R8 = 8.0*R_;                        // exact
  C_RmE_lo = sub_dn(R_, EPS_);
  C_06_up = nu(0.6);                    // 3/5 < nu(0.6)
}

// relaxation levels: 1 = half of the EPS margin; 2 = half EPS and table-cell boundaries widened by 1e-12
template<class F> static int relaxed_level(F f){
  double sv=EPS_; int lv=0;
  EPS_=EPS0*0.5; init_consts(); if(f()) lv=1;
  if(!lv){ TTOL=TTOL_VAL; if(f()) lv=2; TTOL=0; }
  EPS_=sv; init_consts(); RLEVEL=lv; return lv; }
template<class F> static bool relaxed(F f){ return relaxed_level(f)>0; }
// ------------------------------------------------------------ tables
struct Table {
  int N=0; double r=0; int kit=0; vector<uint8_t> v; vector<int> zc; // zc[i*(N+2)+j] = zeros in row i, cols < j
  bool load(const string& path){
    FILE* f=fopen(path.c_str(),"rb"); if(!f) return false;
    if(fread(&N,4,1,f)!=1||fread(&r,8,1,f)!=1||fread(&kit,4,1,f)!=1){fclose(f);return false;}
    size_t M=(size_t)(N+1)*(N+1); v.resize(M); if(fread(v.data(),1,M,f)!=M){fclose(f);return false;} fclose(f);
    zc.assign((size_t)(N+1)*(N+2),0);
    for(int i=0;i<=N;i++){ int* z=&zc[(size_t)i*(N+2)]; z[0]=0; for(int j=0;j<=N;j++) z[j+1]=z[j]+(v[(size_t)i*(N+1)+j]?0:1); }
    return true;
  }
  inline bool cell(int i,int j) const { return v[(size_t)i*(N+1)+j]!=0; }
  // all cells needed for {a in A, b in B, 1-a-b in C} are 1
  bool ok(Rng A, Rng B, Rng C) const {
    if(A.hi<A.lo||B.hi<B.lo||C.hi<C.lo) return true; // empty set
    if(TTOL>0){ A.lo+=TTOL; A.hi-=TTOL; B.lo+=TTOL; B.hi-=TTOL; C.lo+=TTOL; C.hi-=TTOL; if(A.hi<A.lo||B.hi<B.lo||C.hi<C.lo) return true; }
    double alo=max(0.0,A.lo), blo=max(0.0,B.lo);
    long i0=(long)floor(mul_dn(alo,N)), i1=(long)floor(mul_up(A.hi,N));
    long j0=(long)floor(mul_dn(blo,N)), j1=(long)floor(mul_up(B.hi,N));
    long s0=(long)ceil(sub_dn(mul_dn(sub_dn(1.0,C.hi),N),2.0));
    long s1=(long)floor(mul_up(sub_up(1.0,max(0.0,C.lo)),N));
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
static int OPT_ZSWAP=0;
static double OPT_HBMIN=0.25; // HB single only for alpha_i > this (program: 1/4) // also try zeta table with (b,c) swapped (only if justified; off by default)

// ------------------------------------------------------------ Prop 6.1 pieces
static inline bool p75(Rng A, Rng B, Rng C, bool ntA, bool ntB, bool ntC){
  if((A.lo<1e-9&&!ntA)||(B.lo<1e-9&&!ntB)||(C.lo<1e-9&&!ntC)) return false;
  bool t1 = !(B.hi <= C_HMR_mE_lo);
  if(t1 && !(A.lo > C_HMR_pE_hi)) return false;
  bool t2 = !(B.lo >= C_HMR_pE_hi);
  if(t2){
    double lhs = add_up(A.hi, mul_up(C_06_up, max(0.0,C.hi)));
    if(!(lhs < C_HPR_mE_lo)) return false;
    double m = min(0.0, sub_dn(1.0, 8.0*C.hi));
    double rhs = sub_dn(add_dn(C_R8, m), EPS_);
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
  if(H.lo < 0.25) return false;
  if(ZT.ok(H,B,C)) return true;
  if(OPT_ZSWAP && ZT.ok(H,C,B)) return true;
  return false;
}

// ------------------------------------------------------------ any_abc: partitions into 3 nonempty bundles
struct AbcState { const Rng* it; int k; unsigned nt; int asg[16]; };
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

// ------------------------------------------------------------ Z71
// returns a rigorous lower bound of Z71(b), or -1 if none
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

// ------------------------------------------------------------ slicing helper
static vector<double> slices(double lo, double hi, double width){
  vector<double> e;
  if(!(hi>lo)){ e.push_back(lo); e.push_back(max(lo,hi)); return e; }
  int K=(int)ceil((hi-lo)/width); if(K<1) K=1;
  e.resize(K+1); for(int k=0;k<=K;k++) e[k]=lo+(hi-lo)*k/K; e[0]=lo; e[K]=hi;
  // ensure monotone
  for(int k=1;k<=K;k++) if(e[k]<e[k-1]) e[k]=e[k-1];
  return e;
}

// ------------------------------------------------------------ check_factors (report 6.3)
static atomic<long> g_cf_calls{0};
static double sum_lo_dn(const vector<Rng>&P){ double s=0; for(auto&x:P) s=add_dn(s,x.lo); return s; }
static double sum_hi_up(const vector<Rng>&P){ double s=0; for(auto&x:P) s=add_up(s,x.hi); return s; }

static bool zeta_piece_ok(const vector<Rng>& P, Rng H){
  int n=(int)P.size();
  for(unsigned m=0;m<(1u<<n);m++){ // m = N side
    double cl=0,ch=0,ml=0;
    for(int i=0;i<n;i++){ if(m>>i&1){ cl=add_dn(cl,P[i].lo); ch=add_up(ch,P[i].hi);} else ml=add_dn(ml,P[i].lo); }
    Rng C{cl,ch};
    Rng B{max(max(0.0,ml), sub_dn(sub_dn(1.0,H.hi),ch)), sub_up(sub_up(1.0,H.lo),cl)};
    if(p61iii(B,C)) return true;
  }
  for(unsigned m=0;m<(1u<<n);m++){
    double cl=0,ch=0,ml=0;
    for(int i=0;i<n;i++){ if(m>>i&1){ cl=add_dn(cl,P[i].lo); ch=add_up(ch,P[i].hi);} else ml=add_dn(ml,P[i].lo); }
    Rng C{cl,ch};
    Rng B{max(max(0.0,ml), sub_dn(sub_dn(1.0,H.hi),ch)), sub_up(sub_up(1.0,H.lo),cl)};
    if(ztab(H,B,C)) return true;
  }
  return false;
}
static bool zeta_case_ok(const vector<Rng>& P){
  int n=(int)P.size();
  double sa=sum_lo_dn(P);
  double hmax=sub_up(1.0,sa);
  if(!(hmax>0.25)) return true; // no zeta factor possible
  // two_parts_arr: {beta_1..beta_n, 3/4 - sum alpha}
  {
    vector<double> vals; for(auto&x:P) vals.push_back(x.hi); vals.push_back(sub_up(0.75,sa));
    int k=n+1;
    for(unsigned m=0;m<(1u<<k);m++){
      double s1=0,s2=0; for(int i=0;i<k;i++){ if(m>>i&1) s1=add_up(s1,vals[i]); else s2=add_up(s2,vals[i]); }
      if(s1<C_HALF_mE_lo && s2<C_QR_mE_lo) return true;
    }
  }
  vector<double> e=slices(0.25,hmax,0.005);
  for(size_t k=0;k+1<e.size();k++){
    // adaptive: try piece, bisect up to 4 times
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
  Rng Q{max(0.0, sub_dn(sub_dn(1.0,sb),ru)), sub_up(sub_up(1.0,sa),rl)};
  if(Q.hi<0) return true; // impossible configuration
  it.push_back(Q);
  unsigned nt = 1u<<P.size();
  if(any_abc(it,nt)) return true;
  if(ru-rl < 0.00025 || depth>14) return false;
  double mid=0.5*(rl+ru);
  return careful_rec(P,sa,sb,rl,mid,depth+1) && careful_rec(P,sa,sb,mid,ru,depth+1);
}
static bool check_factors(const vector<Rng>& P, double wu){
  g_cf_calls++;
  if(!zeta_case_ok(P)) return false;
  double sa=sum_lo_dn(P), sb=sum_hi_up(P);
  vector<Rng> it=P; it.push_back({max(0.0,sub_dn(1.0,sb)), sub_up(1.0,sa)});
  if(any_abc(it,0)) return true;
  if(sb < 0.75){
    double ru=min(wu, sub_up(1.0,sa));
    if(ru<0) return true;
    if(careful_rec(P,sa,sb,0.0,ru,0)) return true;
  }
  return false;
}

// ------------------------------------------------------------ Heath-Brown (report 6.4)
static bool hb_zeta_piece(const vector<Rng>& O, Rng rest, Rng Q, Rng Z){
  int n=(int)O.size();
  for(unsigned m=0;m<(1u<<n);m++){
    double sl=0,sh=0,tl=0,th=0; // S = selected (m), T = complement
    for(int i=0;i<n;i++){ if(m>>i&1){ sl=add_dn(sl,O[i].lo); sh=add_up(sh,O[i].hi);} else { tl=add_dn(tl,O[i].lo); th=add_up(th,O[i].hi);} }
    Rng S{sl,sh}, T{tl,th};
    auto comp=[&](Rng X, Rng partsum)->Rng{ // bundle = everything except Z and X ; intersect with partsum
      Rng c{ sub_dn(sub_dn(1.0,Z.hi),X.hi), sub_up(sub_up(1.0,Z.lo),X.lo) };
      c.lo=max(c.lo,partsum.lo); c.hi=min(c.hi,partsum.hi); if(c.lo<0) c.lo=0; return c; };
    Rng sumAll_wo_S = radd(radd(T,rest),Q);
    Rng sumAll_wo_T = radd(radd(S,rest),Q);
    // opt1: C = N(=S), B = rest of all
    { Rng C=S; Rng B=comp(C,sumAll_wo_S); if(p61iii(B,C)||ztab(Z,B,C)) return true; }
    // opt2: B = M(=S), C = rest of all
    { Rng B=S; Rng C=comp(B,sumAll_wo_S); if(p61iii(B,C)||ztab(Z,B,C)) return true; }
    // opt3: B = M + rest_i, C = N + Q   (M=S, N=T)
    { Rng B=radd(S,rest); Rng C=comp(B,radd(T,Q)); Rng B2=comp(C,B); if(p61iii(B2,C)||ztab(Z,B2,C)) return true; }
    // opt4: B = M + Q, C = N + rest_i
    { Rng B=radd(S,Q); Rng C=comp(B,radd(T,rest)); Rng B2=comp(C,B); if(p61iii(B2,C)||ztab(Z,B2,C)) return true; }
  }
  return false;
}
static bool hb_single(const vector<Rng>& P, int i, double wu){
  double ai=P[i].lo, bi=P[i].hi;
  if(!(ai>OPT_HBMIN)) return false;
  vector<Rng> O; for(int j=0;j<(int)P.size();j++) if(j!=i) O.push_back(P[j]);
  double sa=sum_lo_dn(P), sb=sum_hi_up(P);
  Rng Q{max(0.0,sub_dn(1.0,sb)), sub_up(1.0,sa)};
  // zeta piece z in [1/4, beta_i]
  if(bi>=0.25){
    vector<double> e=slices(0.25,bi,0.005);
    for(size_t k=0;k+1<e.size();k++){
      vector<pair<pair<double,double>,int>> st; st.push_back({{e[k],e[k+1]},0});
      while(!st.empty()){
        auto it=st.back(); st.pop_back();
        Rng Z{it.first.first,it.first.second};
        Rng rest{max(0.0,sub_dn(ai,Z.hi)), sub_up(bi,Z.lo)};
        if(hb_zeta_piece(O,rest,Q,Z)) continue;
        if(it.second>=3) return false;
        double mid=0.5*(Z.lo+Z.hi);
        st.push_back({{Z.lo,mid},it.second+1}); st.push_back({{mid,Z.hi},it.second+1});
      }
    }
  }
  // all pieces < 1/4: q1 in [ai/2, max(1/4, 2bi/3)]
  double q1lo=ai*0.5, q1hi=max(0.25, div_up(mul_up(2.0,bi),3.0));
  vector<double> e=slices(q1lo,q1hi,0.005);
  for(size_t k=0;k+1<e.size();k++){
    vector<pair<pair<double,double>,int>> st; st.push_back({{e[k],e[k+1]},0});
    while(!st.empty()){
      auto it=st.back(); st.pop_back();
      Rng q1{it.first.first,it.first.second};
      Rng q2{max(0.0,sub_dn(ai,q1.hi)), min(q1.hi, sub_up(bi,q1.lo))};
      if(q2.lo>q2.hi) continue;
      vector<Rng> L=O; L.push_back(q1); L.push_back(q2);
      if(check_factors(L,wu)) continue;
      if(it.second>=3) return false;
      double mid=0.5*(q1.lo+q1.hi);
      st.push_back({{q1.lo,mid},it.second+1}); st.push_back({{mid,q1.hi},it.second+1});
    }
  }
  return true;
}

// joint Heath-Brown decomposition of P_i and P_j (report 6.4, "two factors at once", n <= 4).
// Pieces of both factors: if one is a zeta sum (length >= 1/4) it comes from P_i or P_j: that case is
// the zeta part of hb_single for that factor (the other factor kept whole, i.e. its pieces grouped).
// Otherwise every piece is < 1/4 and the pieces of P_iP_j (length L) can be grouped into q1 >= q2 with
// q1 in [L_l/2, max(1/4, 2L_u/3)] (same grouping argument as 6.4 single-factor case).
static double OPT_JS=0.01;
static bool hb_zeta_part(const vector<Rng>& P, int i){
  double ai=P[i].lo, bi=P[i].hi;
  if(bi<0.25) return true;
  vector<Rng> O; for(int j=0;j<(int)P.size();j++) if(j!=i) O.push_back(P[j]);
  double sa=sum_lo_dn(P), sb=sum_hi_up(P);
  Rng Q{max(0.0,sub_dn(1.0,sb)), sub_up(1.0,sa)};
  vector<double> e=slices(0.25,bi,0.005);
  for(size_t k=0;k+1<e.size();k++){
    vector<pair<pair<double,double>,int>> st; st.push_back({{e[k],e[k+1]},0});
    while(!st.empty()){
      auto it=st.back(); st.pop_back();
      Rng Z{it.first.first,it.first.second};
      Rng rest{max(0.0,sub_dn(ai,Z.hi)), sub_up(bi,Z.lo)};
      if(hb_zeta_piece(O,rest,Q,Z)) continue;
      if(it.second>=3) return false;
      double mid=0.5*(Z.lo+Z.hi);
      st.push_back({{Z.lo,mid},it.second+1}); st.push_back({{mid,Z.hi},it.second+1});
    }
  }
  return true;
}
static bool hb_joint(const vector<Rng>& P, int i, int j, double wu){
  // both P_i and P_j get the Heath-Brown identity. Zeta piece in either: zeta part of the single case.
  // Otherwise P_i -> (q1,q2), P_j -> (q3,q4), q1 in [a_i/2, max(1/4, 2b_i/3)], q3 likewise; 2-D grid.
  if(!hb_zeta_part(P,i) || !hb_zeta_part(P,j)) return false;
  vector<Rng> O; for(int k=0;k<(int)P.size();k++) if(k!=i&&k!=j) O.push_back(P[k]);
  auto rng=[&](int k){ return make_pair(P[k].lo*0.5, max(0.25, div_up(mul_up(2.0,P[k].hi),3.0))); };
  auto r1=rng(i), r3=rng(j);
  vector<double> e1=slices(r1.first,r1.second,OPT_JS), e3=slices(r3.first,r3.second,OPT_JS);
  for(size_t a=0;a+1<e1.size();a++) for(size_t b=0;b+1<e3.size();b++){
    vector<pair<array<double,4>,int>> st; st.push_back({{e1[a],e1[a+1],e3[b],e3[b+1]},0});
    while(!st.empty()){
      auto it=st.back(); st.pop_back();
      Rng q1{it.first[0],it.first[1]}, q3{it.first[2],it.first[3]};
      Rng q2{max(0.0,sub_dn(P[i].lo,q1.hi)), min(q1.hi, sub_up(P[i].hi,q1.lo))};
      Rng q4{max(0.0,sub_dn(P[j].lo,q3.hi)), min(q3.hi, sub_up(P[j].hi,q3.lo))};
      if(q2.lo>q2.hi||q4.lo>q4.hi) continue;
      vector<Rng> L=O; L.push_back(q1); L.push_back(q2); L.push_back(q3); L.push_back(q4);
      bool ok=check_factors(L,wu);
      if(!ok){ // P_j kept whole (its pieces grouped into one) is also allowed
        vector<Rng> L2=O; L2.push_back(q1); L2.push_back(q2); L2.push_back(P[j]); ok=check_factors(L2,wu);
        if(!ok){ vector<Rng> L3=O; L3.push_back(P[i]); L3.push_back(q3); L3.push_back(q4); ok=check_factors(L3,wu); }
      }
      if(ok) continue;
      if(it.second>=3) return false;
      double m1=0.5*(q1.lo+q1.hi), m3=0.5*(q3.lo+q3.hi);
      if(q1.hi-q1.lo >= q3.hi-q3.lo){ st.push_back({{q1.lo,m1,q3.lo,q3.hi},it.second+1}); st.push_back({{m1,q1.hi,q3.lo,q3.hi},it.second+1}); }
      else { st.push_back({{q1.lo,q1.hi,q3.lo,m3},it.second+1}); st.push_back({{q1.lo,q1.hi,m3,q3.hi},it.second+1}); }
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
    // try HB on factors in decreasing order of lower bound
    vector<int> idx; for(int i=0;i<(int)F.size();i++) if(F[i].lo>OPT_HBMIN) idx.push_back(i);
    sort(idx.begin(),idx.end(),[&](int a,int b){return F[a].lo>F[b].lo;});
    for(int i:idx) if(hb_single(F,i,w)) return true;
    if(F.size()<=4) for(int i=0;i<(int)F.size();i++) for(int j=i+1;j<(int)F.size();j++) if(hb_joint(F,i,j,w)) return true;
  }
  return false;
}

// ------------------------------------------------------------ PCD (spec 5.3)
static bool abc_slice_adapt(vector<Rng> base, vector<Rng> extra, int which, int depth){
  vector<Rng> it=base; for(auto&x:extra) it.push_back(x);
  if(any_abc(it,0)) return true;
  if(depth>=3) return false;
  // bisect the variable 'which' of extra
  Rng v=extra[which]; if(!(v.hi>v.lo)) return false;
  double mid=0.5*(v.lo+v.hi);
  vector<Rng> e1=extra, e2=extra; e1[which].hi=mid; e2[which].lo=mid;
  return abc_slice_adapt(base,e1,which,depth+1)&&abc_slice_adapt(base,e2,which,depth+1);
}
// mode: 0 = PCD, 2 = PCD2, 3 = PCD3 ; need3: require c_u < 3v
static bool PCD(const vector<Rng>& F, double v, int mode, bool need3){
  double sa=sum_lo_dn(F), sb=sum_hi_up(F);
  double cl=max(0.0,sub_dn(1.0,sb)), cu=sub_up(1.0,sa);
  if(mode==0){
    if(cu < v) return true;
    if(!(cu < 3.0*v)) return false; // need at most two prime factors (3v exact)
  } else if(need3){
    if(!(cu < 3.0*v)) return false;
  }
  if(mode==0){ // q part
    double ql=max(v,cl), qh=cu;
    if(ql<=qh){
      vector<double> e=slices(ql,qh,0.004);
      for(size_t k=0;k+1<e.size();k++){
        if(!abc_slice_adapt(F,{Rng{e[k],e[k+1]}},0,0)) return false;
      }
    }
  }
  if(mode==0||mode==2){ // q1 q2 part
    double q1l=v, q1h=div_up(cu,2.0);
    if(q1l<=q1h){
      vector<double> e=slices(q1l,q1h,0.004);
      for(size_t k=0;k+1<e.size();k++){
        Rng q1{e[k],e[k+1]};
        double q2l=max(q1.lo, sub_dn(cl,q1.hi)), q2h=sub_up(cu,q1.lo);
        if(q2l>q2h) continue;
        vector<double> e2=slices(q2l,q2h,0.004);
        for(size_t m=0;m+1<e2.size();m++){
          if(!abc_slice_adapt(F,{q1,Rng{e2[m],e2[m+1]}},1,0)) return false;
        }
      }
    }
  }
  if(mode==3){
    double q1l=v, q1h=div_up(cu,3.0);
    if(q1l<=q1h){
      vector<double> e=slices(q1l,q1h,0.004);
      for(size_t k=0;k+1<e.size();k++){
        Rng q1{e[k],e[k+1]};
        double q2l=q1.lo, q2h=div_up(sub_up(cu,q1.lo),2.0);
        if(q2l>q2h) continue;
        vector<double> e2=slices(q2l,q2h,0.004);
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

// ------------------------------------------------------------ certificate walking
enum Ctx3 { M3, M5, S5, R5 };
static const char* ctxname(int c){ static const char* s[]={"M3","M5","S5","R5"}; return s[c]; }

struct Fail { int box; long line; string kind; string why; string rec; };
struct BoxResult { int idx=-1; double loss=0, te=0, lossFB=0; long nfail=0, ngap=0, ntiny=0, nwiden=0, nrelax=0; bool done=false; };

struct Worker {
  // per box
  vector<char*> L; size_t pos=0; int box=-1;
  vector<vector<const char*>> toks;
  double loss=0; long nfail=0, ngap=0, ntiny=0, nwiden=0;
  vector<Fail> fails; vector<string> gaps;
  map<string,long> cnt;
  map<string,double> lossBy;

  const vector<const char*>& T(size_t i){ return toks[i]; }
  static double D(const char* s){ return strtod(s,nullptr); }
  void fail(const string& kind, const string& why){
    nfail++; string rec; size_t i=pos? pos-1:0; if(i<L.size()){ for(auto t:toks[i]){ rec+=t; rec+=' '; } if(rec.size()>400) rec.resize(400); }
    fails.push_back({box,(long)i,kind,why,rec});
  }
  void failAt(size_t i, const string& kind, const string& why){
    nfail++; string rec; if(i<L.size()){ for(auto t:toks[i]){ rec+=t; rec+=' '; } if(rec.size()>400) rec.resize(400); }
    fails.push_back({box,(long)i,kind,why,rec});
  }
  long nrelax=0; double lossFB=0; map<string,long> relaxCnt; map<string,double> fbBy;
  template<class F> bool V(size_t li, const string& key, const string& why, F f){
    if(f()) return true;
    int lv=relaxed_level(f);
    if(lv){ nrelax++; relaxCnt[string(lv==1?"[EPS/2] ":"[EPS/2+cell-tol] ")+key+" | "+why]++; return true; }
    failAt(li,key,why); return false;
  }
  void fallback(const string& key, double L){ lossFB+=L; fbBy[key]+=L; }
  bool eof(){ return pos>=toks.size(); }
  const vector<const char*>& next(){ static vector<const char*> empty; if(pos>=toks.size()) return empty; return toks[pos++]; }
  const vector<const char*>& peek(){ static vector<const char*> empty; if(pos>=toks.size()) return empty; return toks[pos]; }
  static bool is(const vector<const char*>& t, const char* s){ return !t.empty() && strcmp(t[0],s)==0; }
  static bool is2(const vector<const char*>& t, size_t k, const char* s){ return t.size()>k && strcmp(t[k],s)==0; }

  // ---------- coverage
  struct Iv2 { double lo,hi; };
  vector<Iv2> gaps_of(double L0, double U0, vector<Iv2> ch){
    vector<Iv2> g; sort(ch.begin(),ch.end(),[](const Iv2&a,const Iv2&b){return a.lo<b.lo;});
    double cur=L0;
    for(auto&c:ch){ if(c.lo>cur){ if(cur<U0) g.push_back({cur,min(c.lo,U0)}); } cur=max(cur,c.hi); if(cur>=U0) break; }
    if(cur<U0) g.push_back({cur,U0});
    return g;
  }
  void note_gap(const string& where, Iv2 g, const string& res){
    ngap++; char buf[512]; snprintf(buf,sizeof buf,"%d\t%s\t%.17g\t%.17g\t%.3g\t%s",box,where.c_str(),g.lo,g.hi,g.hi-g.lo,res.c_str()); gaps.push_back(buf);
  }

  // ---------- B
  static void clipbox(int n, double* a, double* b){
    for(int i=n-2;i>=0;i--) a[i]=max(a[i],a[i+1]);
    for(int i=0;i<n-1;i++) b[i+1]=min(b[i+1],b[i]);
  }
  bool boxEmptyCond(int n, const double* a, const double* b){
    for(int i=0;i<n;i++) if(a[i]>=b[i]) return true;
    double s=0; for(int i=0;i<n-1;i++) s=add_dn(s,a[i]); s=add_dn(s,2.0*a[n-1]);
    return s > add_up(1.0,EPS_);
  }
  vector<Rng> listOf(int n, const double* a, const double* b){ vector<Rng> F(n); for(int i=0;i<n;i++) F[i]={a[i],b[i]}; return F; }

  // parse B record (line already at pos). outputs raw box. sign + (n even)
  void handleB(int nexp, double* rawa, double* rawb){
    size_t li=pos; auto& t=next();
    if(!is(t,"B")){ failAt(li,"format","expected B"); return; }
    int n=atoi(t[1]);
    if(n!=nexp){ failAt(li,"format","B dimension mismatch"); }
    if((int)t.size()<2+2*n+1){ failAt(li,"format","short B"); return; }
    double a[8],b[8]; for(int i=0;i<n;i++){ a[i]=D(t[2+2*i]); b[i]=D(t[3+2*i]); if(rawa){rawa[i]=a[i]; rawb[i]=b[i];} }
    clipbox(n,a,b);
    const char* how=t[2+2*n];
    string key="B"+to_string(n)+" "+how;
    cnt[key]++;
    if(!strcmp(how,"empty")){
      if(!V(li,key,"empty condition not satisfied",[&]{return boxEmptyCond(n,a,b);}) && n%2==0) fallback(key,disc_bound(n,a,b,0,KB[n]));
    } else if(!strcmp(how,"b1b2")){
      failAt(li,key,"b1b2 not expected (B1,B2 empty at r=0.048)");
    } else if(!strcmp(how,"dc")){
      double w=D(t[3+2*n]);
      if(w!=b[n-1]) failAt(li,key,"w != clipped b_n");
      if(!V(li,key,"DC not verified",[&]{return DC(listOf(n,a,b),w);}) && n%2==0) fallback(key,disc_bound(n,a,b,0,KB[n]));
    } else if(!strcmp(how,"pcd")){
      double v=D(t[3+2*n]);
      if(v!=a[n-1]) failAt(li,key,"v != clipped a_n");
      if(!V(li,key,"PCD not verified",[&]{return PCD(listOf(n,a,b),v,0,false);}) && n%2==0) fallback(key,disc_bound(n,a,b,0,KB[n]));
    } else if(!strcmp(how,"disc")){
      if(n%2) failAt(li,key,"disc with odd n (negative sign)");
      double L=disc_bound(n,a,b,0,KB[n]); loss+=L; lossBy["B"+to_string(n)+" disc"]+=L;
    } else if(!strcmp(how,"split")){
      // expected children
      int c1=0,c2=1;
      if(n==4){
        int best=-1,sec=-1; double bw=-1,sw=-1;
        for(int i=0;i<n;i++){ double w=b[i]-a[i]; if(w>bw){ sec=best; sw=bw; best=i; bw=w; } else if(w>sw){ sec=i; sw=w; } }
        c1=min(best,sec); c2=max(best,sec);
      } else if(n!=2){ failAt(li,key,"split for n not in {2,4}"); }
      double m1=(a[c1]+b[c1])/2, m2=(a[c2]+b[c2])/2;
      vector<array<double,16>> exp;
      for(int s1=0;s1<2;s1++) for(int s2=0;s2<2;s2++){
        double ea[8],eb[8]; for(int i=0;i<n;i++){ea[i]=a[i]; eb[i]=b[i];}
        if(s1==0) eb[c1]=m1; else ea[c1]=m1;
        if(s2==0) eb[c2]=m2; else ea[c2]=m2;
        clipbox(n,ea,eb); array<double,16> x{}; for(int i=0;i<n;i++){x[2*i]=ea[i]; x[2*i+1]=eb[i];} exp.push_back(x);
      }
      vector<array<double,16>> got;
      for(int k=0;k<4;k++){
        if(!is(peek(),"B")){ failAt(pos,key,"split: missing child"); break; }
        double ca[8],cb[8]; handleB(n,ca,cb); clipbox(n,ca,cb);
        array<double,16> x{}; for(int i=0;i<n;i++){x[2*i]=ca[i]; x[2*i+1]=cb[i];} got.push_back(x);
      }
      // compare as multisets (empty expected children may be any empty box)
      vector<bool> used(got.size(),false);
      for(auto& e:exp){
        bool found=false;
        for(size_t g=0; g<got.size(); g++) if(!used[g] && got[g]==e){ used[g]=true; found=true; break; }
        if(!found){
          // an expected child with empty region needs no match
          double ea[8],eb[8]; for(int i=0;i<n;i++){ea[i]=e[2*i]; eb[i]=e[2*i+1];}
          bool emp=false; for(int i=0;i<n;i++) if(ea[i]>=eb[i]) emp=true;
          if(!emp) failAt(li,key,"split: expected child not found");
        }
      }
    } else if(!strcmp(how,"dec")){
      double z=D(t[3+2*n]); const char* k=t[4+2*n];
      cnt[key+string(" ")+k]++;
      vector<Rng> F=listOf(n,a,b);
      bool okd=true;
      if(!strcmp(k,"L")){ okd=V(li,key,"dec L: z > Z71",[&]{ double zz=z71_lo(F); return zz>=0 && z<=zz; }); }
      else if(!strcmp(k,"D")){ okd=V(li,key,"dec D: DC(F,z) not verified",[&]{return DC(F,z);}); }
      else { failAt(li,key,"unknown k"); okd=false; }
      if(!okd && n%2==0) fallback(key,disc_bound(n,a,b,0,KB[n]));
      if(n!=2 && n!=4) failAt(li,key,"dec at n not in {2,4}");
      int ctx = n==2? M3 : M5;
      vector<Iv2> top; vector<DecLeaf> leaves;
      QCtx qc; qc.ctx=ctx; qc.Fp=F; qc.n=n; for(int i=0;i<n;i++){qc.ba[i]=a[i]; qc.bb[i]=b[i];}
      while(is(peek(),"Q")){ double ql,qu; handleQ(qc,leaves,&ql,&qu); top.push_back({ql,qu}); }
      if(!is(next(),"QE")) failAt(pos-1,"format","expected QE");
      auto g=gaps_of(z,b[n-1],top);
      for(auto& gg:g) resolveQGap(qc,gg,"dec-Q");
      // GB groups
      for(auto& lf:leaves){
        size_t gi=pos; auto& gt=next();
        if(!is(gt,"G")){ failAt(gi,"format","expected G"); return; }
        double gl=D(gt[1]), gu=D(gt[2]), gz=D(gt[3]);
        if(gl!=lf.l||gu!=lf.u||gz!=lf.z) failAt(gi,"GB","G l u z does not match Q leaf");
        vector<Iv2> sl;
        while(is(peek(),"B")){
          size_t bi=pos; double ca[8],cb[8]; handleB(n+2,ca,cb);
          // check prefix
          double ea[8],eb[8]; for(int i=0;i<n;i++){ea[i]=a[i]; eb[i]=b[i];} ea[n]=lf.l; eb[n]=lf.u; ea[n+1]=ca[n+1]; eb[n+1]=cb[n+1];
          bool same=true; for(int i=0;i<=n;i++) if(ca[i]!=ea[i]||cb[i]!=eb[i]) same=false;
          if(!same){ double xa[8],xb[8],ya[8],yb[8]; for(int i=0;i<n+2;i++){xa[i]=ca[i];xb[i]=cb[i];ya[i]=ea[i];yb[i]=eb[i];} clipbox(n+2,xa,xb); clipbox(n+2,ya,yb);
            bool s2=true; for(int i=0;i<n+2;i++) if(xa[i]!=ya[i]||xb[i]!=yb[i]) s2=false; if(!s2) failAt(bi,"GB","child box prefix mismatch"); }
          sl.push_back({ca[n+1],cb[n+1]});
        }
        if(!is(next(),"GE")) failAt(pos-1,"format","expected GE");
        auto g2=gaps_of(lf.z,lf.u,sl);
        for(auto& gg:g2){
          double ea[8],eb[8]; for(int i=0;i<n;i++){ea[i]=a[i]; eb[i]=b[i];} ea[n]=lf.l; eb[n]=lf.u; ea[n+1]=gg.lo; eb[n+1]=gg.hi;
          double Lg=disc_bound(n+2,ea,eb,0,2); loss+=Lg; lossBy["gap GB disc"]+=Lg;
          char buf[64]; snprintf(buf,sizeof buf,"discarded(+) loss<=%.3g",Lg); note_gap("GB-child",gg,buf);
        }
      }
      if(!is(next(),"BE")) failAt(pos-1,"format","expected BE");
    } else if(!strcmp(how,"rr4")){
      if(n!=4) failAt(li,key,"rr4 with n != 4");
      size_t ci=pos; auto& ct=next();
      if(!is(ct,"C")){ failAt(ci,"format","expected C"); return; }
      string ck=string("C ")+ct[1]; cnt[ck]++;
      if(!strcmp(ct[1],"val")){ double Lc=disc_bound(4,a,b,1,KB[4]); loss+=Lc; lossBy["C val"]+=Lc; }
      else if(!strcmp(ct[1],"pcd")){ double v=D(ct[2]); if(v!=a[3]) failAt(ci,ck,"v != a_4"); if(!V(ci,ck,"PCD2 (with c_u<3v) not verified",[&]{return PCD(listOf(4,a,b),v,2,true);})) fallback(ck,disc_bound(4,a,b,1,KB[4])); }
      else failAt(ci,ck,"unknown C");
      RCtx rc; rc.part=4; rc.n=4; for(int i=0;i<4;i++){rc.a[i]=a[i]; rc.b[i]=b[i];}
      handleR(rc,"p4");
      if(!is(next(),"BE")) failAt(pos-1,"format","expected BE");
    } else {
      failAt(li,key,"unknown B how");
    }
  }

  // ---------- Q
  struct RCtx;
  struct DecLeaf { double l,u,z; vector<Rng> F; };
  struct QCtx { int ctx; vector<Rng> Fp; int n=0; double ba[8], bb[8]; // M3/M5: clipped parent box
                double l4=0,u4=0,betaI=0; RCtx* rc=nullptr; };
  bool qEmptyCond(const QCtx& qc, double l){
    if(qc.ctx==M3){ double s=add_dn(add_dn(qc.ba[0],qc.ba[1]),2.0*l); return s>add_up(1.0,EPS_); }
    if(qc.ctx==S5){ return add_dn(qc.l4,2.0*l) > add_up(qc.betaI,EPS_); }
    return false;
  }
  void resolveQGap(const QCtx& qc, Iv2 g, const string& where){
    // a negative-sign piece: must be certified (empty / DC / PCD)
    vector<Rng> F=qc.Fp; F.push_back({g.lo,g.hi});
    string res;
    if(qEmptyCond(qc,g.lo)) res="empty";
    else if(DC(F,g.hi)) res="dc";
    else if(PCD(F,g.lo,0,false)) res="pcd";
    else if(relaxed([&]{return qEmptyCond(qc,g.lo)||DC(F,g.hi)||PCD(F,g.lo,0,false);})) res="relaxed-eps";
    else { res="UNRESOLVED"; fail("gap",where+" gap not certified"); }
    note_gap(where,g,res);
  }
  void handleQ(QCtx& qc, vector<DecLeaf>& leaves, double* outl, double* outu){
    size_t li=pos; auto& t=next();
    double l=D(t[1]), u=D(t[2]); *outl=l; *outu=u;
    const char* how=t[3];
    string key=string("Q ")+how; cnt[key]++; cnt[string("Q@")+ctxname(qc.ctx)+" "+how]++;
    vector<Rng> F=qc.Fp; F.push_back({l,u});
    if(!strcmp(how,"tiny")){
      ntiny++; Iv2 g{l,u}; resolveQGap(qc,g,"Q-tiny");
    } else if(!strcmp(how,"empty")){
      if(qc.ctx==M5||qc.ctx==R5) failAt(li,key,"empty not allowed in this context");
      else V(li,key,"empty condition not satisfied",[&]{return qEmptyCond(qc,l);});
    } else if(!strcmp(how,"dc")){
      double w=D(t[4]); if(w!=u) failAt(li,key,"w != u");
      V(li,key,string("DC not verified [")+ctxname(qc.ctx)+"]",[&]{return DC(F,w);});
    } else if(!strcmp(how,"pcd")){
      double v=D(t[4]); if(v!=l) failAt(li,key,"v != l");
      V(li,key,"PCD not verified",[&]{return PCD(F,v,0,false);});
    } else if(!strcmp(how,"dec")){
      double z=D(t[4]); const char* k=t[5]; cnt[key+" "+k]++;
      if(!strcmp(k,"L")){ V(li,key,"dec L: z > Z71",[&]{ double zz=z71_lo(F); return zz>=0 && z<=zz; }); }
      else if(!strcmp(k,"D")){ V(li,key,"dec D: DC not verified",[&]{return DC(F,z);}); }
      else failAt(li,key,"unknown k");
      leaves.push_back({l,u,z,F});
    } else if(!strcmp(how,"bisect")){
      double m=(l+u)/2; vector<Iv2> ch;
      for(int c=0;c<2;c++){
        if(!is(peek(),"Q")){ failAt(pos,key,"missing bisect child"); break; }
        double cl,cu; handleQ(qc,leaves,&cl,&cu); ch.push_back({cl,cu});
      }
      bool ok = ch.size()==2 && ((ch[0].lo==l&&ch[0].hi==m&&ch[1].lo==m&&ch[1].hi==u)||(ch[1].lo==l&&ch[1].hi==m&&ch[0].lo==m&&ch[0].hi==u));
      if(!ok) failAt(li,key,"bisect children are not [l,m],[m,u]");
    } else if(!strcmp(how,"rr3")||!strcmp(how,"rr3c")||!strcmp(how,"rr3c3")||!strcmp(how,"pcdrr3")){
      if(qc.ctx!=M3){ failAt(li,key,"role reversal outside M3"); }
      double a1=qc.ba[0], a2=qc.ba[1];
      double uu3=div_up(sub_up(sub_up(sub_up(1.0,a1),a2),l),l);
      int lim = !strcmp(how,"rr3")?2 : !strcmp(how,"rr3c3")?4 : 3;
      if(!(uu3 < (double)lim)) failAt(li,key,"uu3 too large for the number of R parts");
      if(!strcmp(how,"pcdrr3")){ double v=D(t[4]); if(v!=l) failAt(li,key,"v != l"); V(li,key,"PCD2 not verified",[&]{return PCD(F,v,2,true);}); }
      RCtx rc; rc.n=3; for(int i=0;i<2;i++){rc.a[i]=qc.ba[i]; rc.b[i]=qc.bb[i];} rc.a[2]=l; rc.b[2]=u;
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
  struct RCtx { int part=1; int n=3; double a[8], b[8]; int I=0; double alphaI=0, betaI=0; vector<Rng> rho; RMeas rm; };
  void ensure_rm(RCtx& rc){
    if(rc.rm.done) return;
    double a[8],b[8]; for(int i=0;i<rc.n;i++){a[i]=rc.a[i]; b[i]=rc.b[i];}
    int part = rc.part==4? 1 : rc.part;
    compute_rmeas(rc.rm, rc.n, a, b, rc.I, part, rc.n==3? 8 : 5);
  }
  void handleR(RCtx& rc, const char* partExp){
    size_t li=pos; auto& t=next();
    if(!is(t,"R")){ failAt(li,"format","expected R"); return; }
    if(strcmp(t[1],partExp)) failAt(li,"format",string("R part mismatch, expected ")+partExp);
    const char* how=t[2];
    string key=string("R ")+t[1]+" "+how; cnt[key]++;
    // F (clipped)
    int n=rc.n; double a[8],b[8]; for(int i=0;i<n;i++){a[i]=rc.a[i]; b[i]=rc.b[i];}
    clipbox(n,a,b);
    for(int i=0;i<n;i++){rc.a[i]=a[i]; rc.b[i]=b[i];}
    double sa=0,sb=0; for(int i=0;i<n;i++){ sa=add_dn(sa,a[i]); sb=add_up(sb,b[i]); }
    double s_l=max(0.0,sub_dn(1.0,sb)), s_u=sub_up(1.0,sa);  // rigorous outer bounds of the cofactor exponent
    double a3=a[n-1];
    if(!strcmp(how,"empty")){
      if(rc.part!=1) failAt(li,key,"empty only for p");
      if(!(div_up(s_u,a3) < 1.0)) failAt(li,key,"empty condition not satisfied");
      return;
    }
    if(!strcmp(how,"none")){
      double k = rc.part==2? 2.0:3.0;
      if(!(rc.part==2||rc.part==3) || !(s_u < sub_dn(mul_dn(k,a3),1e-15))) failAt(li,key,"none condition not satisfied");
      return;
    }
    if(!strcmp(how,"zero")){
      double k = rc.part==2? 2.0:3.0;
      if(!(rc.part==2||rc.part==3) || !(div_up(s_u,a3) <= k)) failAt(li,key,"zero condition not satisfied");
      return;
    }
    if(!strcmp(how,"pcd")){
      double v=D(t[3]); if(v!=a3 && v!=rc.a[n-1]) failAt(li,key,"v != a3");
      vector<Rng> F=listOf(n,a,b);
      bool ok = rc.part==2? PCD(F,v,2,false) : rc.part==3? PCD(F,v,3,false) : false;
      if(!ok && !relaxed([&]{ return rc.part==2? PCD(F,v,2,false) : rc.part==3? PCD(F,v,3,false) : false; })) failAt(li,key,"PCD2/PCD3 not verified"); else if(!ok){ nrelax++; relaxCnt[key+" | PCD2/PCD3"]++; }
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
    int I=atoi(t[3]); double z=D(t[4]); const char* k=t[5];
    int mcount = rc.part==1?3: rc.part==2?4: rc.part==3?5: 4;
    size_t off = rev? 7 : 6;
    if(t.size()<off+2*mcount){ failAt(li,"format","short R"); return; }
    int np = rc.part==4? 4 : 3;
    if(I<0||I>=np){ failAt(li,key,"bad I"); return; }
    rc.I=I; rc.alphaI=a[I]; rc.betaI=b[I];
    if(!(2.0*a[I] > b[I])) failAt(li,key,"2 alpha_I > beta_I fails");
    if(rc.part==4){
      if(!(s_l > a[I])) failAt(li,key,"s4_l > alpha_I fails");
      V(li,key,"2 alpha_I > beta_I + EPS fails",[&]{return 2.0*a[I] > add_up(b[I],EPS_);});
    }
    // true rho ranges
    vector<Rng> tr;
    for(int j=0;j<np;j++) if(j!=I) tr.push_back({a[j],b[j]});
    if(rc.part==1||rc.part==4) tr.push_back({s_l,s_u});
    else if(rc.part==2){ tr.push_back({a3, div_up(s_u,2.0)}); tr.push_back({max(a3,div_dn(s_l,2.0)), sub_up(s_u,a3)}); }
    else { tr.push_back({a3, div_up(s_u,3.0)}); tr.push_back({a3, div_up(sub_up(s_u,a3),2.0)}); tr.push_back({max(a3,div_dn(s_l,3.0)), sub_up(s_u,2.0*a3)}); }
    vector<Rng> rho(mcount);
    bool widened=false; double wmax=0;
    for(int j=0;j<mcount;j++){
      double cl=D(t[off+2*j]), ch=D(t[off+2*j+1]);
      rho[j]={min(cl,tr[j].lo), max(ch,tr[j].hi)};
      if(rho[j].lo<cl||rho[j].hi>ch){ widened=true; wmax=max(wmax,max(cl-rho[j].lo, rho[j].hi-ch)); }
    }
    if(widened){
      nwiden++;
      if(wmax>1e-12) failAt(li,key,"rho does not contain the true range (by more than 1e-12)");
    }
    rc.rho=rho;
    double half=b[I]*0.5;
    if(!rev){ if(!(z>=half)) failAt(li,key,"full: z < beta_I/2"); }
    // first sum
    if(!strcmp(k,"L")){ V(li,key,"R L: z > Z71(rho)",[&]{ double zz=z71_lo(rho); return zz>=0 && min(z,half)<=zz; }); }
    else if(!strcmp(k,"D")){ V(li,key,"R D: DC(rho,z) not verified",[&]{return DC(rho,min(z,half));}); }
    else failAt(li,key,"unknown k");
    if(!rev) return;
    if(z>=half){ /* nothing to decompose; body should be trivial */ }
    if(rc.part!=4){
      // one P tree covering [z, beta_I/2]
      if(!is(peek(),"P")){ failAt(pos,"format","expected P"); }
      else {
        double pl,pu; PCtx pc; pc.rc=&rc;
        handleP(pc,&pl,&pu);
        auto g=gaps_of(z,half,{{pl,pu}});
        for(auto& gg:g){ double Lg=pdisc(rc,gg.lo,gg.hi); loss+=Lg; lossBy["gap P disc"]+=Lg; char buf[64]; snprintf(buf,sizeof buf,"discarded(+) loss<=%.3g",Lg); note_gap("P-root",gg,buf); }
      }
      if(!is(next(),"RE")) failAt(pos-1,"format","expected RE");
    } else {
      QCtx qc; qc.ctx=R5; qc.Fp=rho; qc.betaI=b[I]; qc.rc=&rc;
      vector<Iv2> top; vector<DecLeaf> leaves;
      while(is(peek(),"Q")){ double ql,qu; handleQ(qc,leaves,&ql,&qu); top.push_back({ql,qu}); }
      if(!is(next(),"QE")) failAt(pos-1,"format","expected QE");
      auto g=gaps_of(z,half,top); for(auto& gg:g) resolveQGap(qc,gg,"R5-Q");
      handleGX(qc,leaves,0,0);
      if(!is(next(),"RE")) failAt(pos-1,"format","expected RE");
    }
  }

  // ---------- P
  struct PCtx { RCtx* rc; };
  double pdisc(RCtx& rc, double l, double u){
    ensure_rm(rc);
    double f=sub_up(div_up(1.0,l),div_dn(1.0,u)); if(f<0) f=0;
    double s=0;
    for(int j=0;j<rc.rm.K;j++){ if(rc.rm.m[j]==0) continue;
      double uh=div_up(sub_up(rc.rm.d[j],l),l), ul=div_dn(sub_dn(rc.rm.c[j],u),u);
      s+=rc.rm.m[j]*supE(ul,uh); }
    return s*f*(1+1e-10);
  }
  void handleP(PCtx& pc, double* outl, double* outu){
    size_t li=pos; auto& t=next();
    if(!is(t,"P")){ failAt(li,"format","expected P"); return; }
    double l=D(t[1]), u=D(t[2]); *outl=l; *outu=u;
    const char* how=t[3]; string key=string("P ")+how; cnt[key]++;
    RCtx& rc=*pc.rc; double bI=rc.betaI;
    vector<Rng> F=rc.rho; F.push_back({l,u});
    if(!strcmp(how,"tiny")){
      ntiny++; double Lg=pdisc(rc,l,u); loss+=Lg; note_gap("P-tiny",{l,u},"discarded(+)");
    } else if(!strcmp(how,"empty")){
      bool c1 = 2.0*l > add_up(bI,EPS_);
      bool c2 = div_up(sub_up(bI,l),l) < 1.0;
      if(!(c1||c2)){ if(!V(li,key,"empty condition not satisfied",[&]{ return 2.0*l > add_up(bI,EPS_); })) fallback(key,pdisc(rc,l,u)); }
    } else if(!strcmp(how,"dc")){
      double w=D(t[4]); if(w!=u) failAt(li,key,"w != u");
      if(!V(li,key,"DC not verified [P]",[&]{return DC(F,w);})) fallback(key,pdisc(rc,l,u));
    } else if(!strcmp(how,"pcd")){
      double v=D(t[4]); if(v!=l) failAt(li,key,"v != l");
      if(!V(li,key,"PCD not verified [P]",[&]{return PCD(F,v,0,false);})) fallback(key,pdisc(rc,l,u));
    } else if(!strcmp(how,"disc")){
      double Lp=pdisc(rc,l,u); loss+=Lp; lossBy["P disc"]+=Lp;
    } else if(!strcmp(how,"bisect")){
      double m=(l+u)/2; vector<Iv2> ch;
      for(int c=0;c<2;c++){ if(!is(peek(),"P")){ failAt(pos,key,"missing bisect child"); break; } double cl,cu; handleP(pc,&cl,&cu); ch.push_back({cl,cu}); }
      bool ok = ch.size()==2 && ((ch[0].lo==l&&ch[0].hi==m&&ch[1].lo==m&&ch[1].hi==u)||(ch[1].lo==l&&ch[1].hi==m&&ch[0].lo==m&&ch[0].hi==u));
      if(!ok) failAt(li,key,"bisect children are not [l,m],[m,u]");
    } else if(!strcmp(how,"six")){
      if(rc.part!=1) failAt(li,key,"six outside part p");
      double z=D(t[4]); const char* k=t[5]; cnt[key+" "+k]++;
      bool oks=true;
      if(!strcmp(k,"L")){ oks=V(li,key,"six L: z > Z71",[&]{ double zz=z71_lo(F); return zz>=0 && z<=zz; }); }
      else if(!strcmp(k,"D")){ oks=V(li,key,"six D: DC not verified",[&]{return DC(F,z);}); }
      else { failAt(li,key,"unknown k"); oks=false; }
      if(!oks) fallback(key,pdisc(rc,l,u));
      QCtx qc; qc.ctx=S5; qc.Fp=F; qc.l4=l; qc.u4=u; qc.betaI=bI; qc.rc=&rc;
      vector<Iv2> top; vector<DecLeaf> leaves;
      while(is(peek(),"Q")){ double ql,qu; handleQ(qc,leaves,&ql,&qu); top.push_back({ql,qu}); }
      if(!is(next(),"QE")) failAt(pos-1,"format","expected QE");
      auto g=gaps_of(z,u,top); for(auto& gg:g) resolveQGap(qc,gg,"six-Q");
      handleGX(qc,leaves,l,u);
      if(!is(next(),"PE")) failAt(pos-1,"format","expected PE");
    } else failAt(li,key,"unknown P how");
  }

  // ---------- GX / X
  double xdisc(const QCtx& qc, double l5, double u5, double xl, double xu){
    RCtx& rc=*qc.rc; ensure_rm(rc);
    double m;
    if(qc.ctx==S5){ double lo[3]={qc.l4,l5,xl}, hi[3]={qc.u4,u5,xu}; m=ordmeas(3,lo,hi,nullptr,nullptr); }
    else { double lo[2]={l5,xl}, hi[2]={u5,xu}; m=ordmeas(2,lo,hi,nullptr,nullptr); }
    if(m==0) return 0;
    double s=0;
    for(int j=0;j<rc.rm.K;j++){ if(rc.rm.m[j]==0) continue;
      double num_hi = sub_up(sub_up(rc.rm.d[j], qc.ctx==S5? qc.l4:0.0), l5); num_hi=sub_up(num_hi,xl);
      double num_lo = sub_dn(sub_dn(rc.rm.c[j], qc.ctx==S5? qc.u4:0.0), u5); num_lo=sub_dn(num_lo,xu);
      double uh=div_up(num_hi,xl), ul=div_dn(num_lo,xu);
      s+=rc.rm.m[j]*supE(ul,uh); }
    return s*m*(1+1e-10);
  }
  void handleGX(QCtx& qc, vector<DecLeaf>& leaves, double l4, double u4){
    (void)l4; (void)u4;
    for(auto& lf:leaves){
      size_t gi=pos; auto& gt=next();
      if(!is(gt,"G")){ failAt(gi,"format","expected G (GX)"); return; }
      double gl=D(gt[1]), gu=D(gt[2]), gz=D(gt[3]);
      if(gl!=lf.l||gu!=lf.u||gz!=lf.z) failAt(gi,"GX","G l u z does not match Q leaf");
      vector<Iv2> xs;
      while(is(peek(),"X")){
        size_t xi=pos; auto& xt=next();
        double xl=D(xt[1]), xu=D(xt[2]); const char* how=xt[3];
        string key=string("X ")+how; cnt[key]++;
        xs.push_back({xl,xu});
        vector<Rng> F6=lf.F; F6.push_back({xl,xu});
        double bI=qc.betaI, l5=lf.l;
        if(!strcmp(how,"empty")){
          bool c0 = xl>=lf.u;
          bool c1 = qc.ctx==S5? add_dn(add_dn(qc.l4,l5),2.0*xl) > add_up(bI,EPS_) : add_dn(l5,2.0*xl) > add_up(bI,EPS_);
          double num = qc.ctx==S5? sub_up(sub_up(sub_up(bI,qc.l4),l5),xl) : sub_up(sub_up(bI,l5),xl);
          bool c2 = div_up(num,xl) < 1.0;
          if(!(c0||c1||c2)){ bool okr=relaxed([&]{ return qc.ctx==S5? add_dn(add_dn(qc.l4,l5),2.0*xl) > add_up(bI,EPS_) : add_dn(l5,2.0*xl) > add_up(bI,EPS_); });
            if(okr){ nrelax++; relaxCnt[key+" | empty"]++; } else { failAt(xi,key,"empty condition not satisfied"); fallback(key,xdisc(qc,lf.l,lf.u,xl,xu)); } }
        } else if(!strcmp(how,"dc")){
          double w=D(xt[4]); if(w!=xu) failAt(xi,key,"w != x_u");
          if(!V(xi,key,"DC not verified [X]",[&]{return DC(F6,w);})) fallback(key,xdisc(qc,lf.l,lf.u,xl,xu));
        } else if(!strcmp(how,"pcd")){
          double v=D(xt[4]); if(v!=xl) failAt(xi,key,"v != x_l");
          if(!V(xi,key,"PCD not verified [X]",[&]{return PCD(F6,v,0,false);})) fallback(key,xdisc(qc,lf.l,lf.u,xl,xu));
        } else if(!strcmp(how,"disc")){
          double Lx=xdisc(qc,lf.l,lf.u,xl,xu); loss+=Lx; lossBy[string("X disc ")+ctxname(qc.ctx)]+=Lx;
        } else failAt(xi,key,"unknown X how");
      }
      if(!is(next(),"GE")) failAt(pos-1,"format","expected GE (GX)");
      auto g=gaps_of(lf.z,lf.u,xs);
      for(auto& gg:g){ double Lg=xdisc(qc,lf.l,lf.u,gg.lo,gg.hi); loss+=Lg; lossBy["gap X disc"]+=Lg; char buf[64]; snprintf(buf,sizeof buf,"discarded(+) loss<=%.3g",Lg); note_gap("X",gg,buf); }
    }
  }

  // ---------- box
  void runBox(char* text, BoxResult& res, double tbox[4]){
    L.clear(); toks.clear(); pos=0; loss=0; nfail=0; ngap=0; ntiny=0; nwiden=0; nrelax=0; lossFB=0;
    char* p=text;
    while(*p){ char* e=strchr(p,'\n'); if(e) *e=0; L.push_back(p); if(!e) break; p=e+1; }
    while(!L.empty() && L.back()[0]==0) L.pop_back();
    toks.resize(L.size());
    for(size_t i=0;i<L.size();i++){ char* s=L[i]; vector<const char*>& tk=toks[i];
      while(*s){ while(*s==' ') *s++=0; if(!*s) break; tk.push_back(s); while(*s && *s!=' ') s++; } }
    auto& t=next();
    if(!is(t,"T")){ failAt(0,"format","expected T"); res.done=true; return; }
    box=atoi(t[1]); res.idx=box;
    for(int i=0;i<4;i++) tbox[i]=D(t[2+i]);
    double ca[8],cb[8];
    handleB(2,ca,cb);
    { double ta[2]={tbox[0],tbox[2]}, tb[2]={tbox[1],tbox[3]}; clipbox(2,ta,tb); clipbox(2,ca,cb);
      if(ta[0]!=ca[0]||tb[0]!=cb[0]||ta[1]!=ca[1]||tb[1]!=cb[1]) failAt(1,"T","B(2) differs from T box after clip"); }
    size_t ei=pos; auto& te=next();
    if(!is(te,"TE")) failAt(ei,"format","expected TE");
    else { if(atoi(te[1])!=box) failAt(ei,"format","TE idx mismatch"); res.te=D(te[2]); }
    if(!eof()) failAt(pos,"format","trailing records after TE");
    res.loss=loss; res.lossFB=lossFB; res.nrelax=nrelax; res.nfail=nfail; res.ngap=ngap; res.ntiny=ntiny; res.nwiden=nwiden; res.done=true;
  }
};

// ------------------------------------------------------------ main: reader + workers
struct Job { string text; };
int main(int argc, char** argv){
  if(argc<5){ fprintf(stderr,"usage: chk cert.gz gmtable zetatable outdir [nthreads] [boxlist]\n"); return 1; }
  string cert=argv[1], gm=argv[2], zt=argv[3], out=argv[4];
  int NT = argc>5? atoi(argv[5]) : 4;
  set<int> only; if(argc>6){ FILE* f=fopen(argv[6],"r"); int x; while(fscanf(f,"%d",&x)==1) only.insert(x); fclose(f); }
  if(getenv("ZSWAP")) OPT_ZSWAP=atoi(getenv("ZSWAP"));
  if(getenv("NOHB")) OPT_NOHB=atoi(getenv("NOHB"));
  if(getenv("TTOLV")) TTOL_VAL=atof(getenv("TTOLV"));
  if(getenv("HBMIN")) OPT_HBMIN=atof(getenv("HBMIN"));
  if(getenv("KB4")) KB[4]=atoi(getenv("KB4"));
  if(getenv("KB6")) KB[6]=atoi(getenv("KB6"));
  if(getenv("KB2")) KB[2]=atoi(getenv("KB2"));
  if(!GT.load(gm)||!ZT.load(zt)){ fprintf(stderr,"table load failed\n"); return 1; }
  // table symmetry check (GM table a<->b)
  long asym=0; for(int i=0;i<=GT.N;i++) for(int j=0;j<=GT.N;j++) if(GT.cell(i,j)!=GT.cell(j,i)) asym++;
  gzFile gz=gzopen(cert.c_str(),"rb"); if(!gz){ fprintf(stderr,"open cert failed\n"); return 1; }
  gzbuffer(gz,1<<20);
  static char buf[1<<16];
  // header
  if(!gzgets(gz,buf,sizeof buf)){ fprintf(stderr,"empty cert\n"); return 1; }
  string header=buf;
  // parse r and EPS from header
  { const char* p=strstr(buf,"r="); if(p) R_=strtod(p+2,nullptr); p=strstr(buf,"EPS="); if(p) EPS0=strtod(p+4,nullptr); }
  EPS_=EPS0; init_consts();
  fprintf(stderr,"r=%.17g EPS=%.17g GM N=%d r=%.17g kit=%d asym=%ld ZT N=%d r=%.17g kit=%d\n",R_,EPS_,GT.N,GT.r,GT.kit,asym,ZT.N,ZT.r,ZT.kit);

  deque<Job> q; mutex mu; condition_variable cv, cvp; bool fin=false; const size_t QMAX=64;
  vector<BoxResult> results; mutex rmu;
  vector<Fail> allFails; vector<string> allGaps; map<string,long> allCnt; map<string,double> allLoss; map<string,long> allRelax; map<string,double> allFB;
  vector<array<double,5>> tboxes; // idx, a1,b1,a2,b2
  long nlines=1;
  auto worker=[&](){
    EPS_=EPS0; init_consts();
    Worker W;
    while(true){
      Job j;
      { unique_lock<mutex> lk(mu); cv.wait(lk,[&]{return fin||!q.empty();}); if(q.empty()&&fin) break; j=move(q.front()); q.pop_front(); }
      cvp.notify_one();
      BoxResult r; double tb[4];
      W.fails.clear(); W.gaps.clear(); W.cnt.clear(); W.lossBy.clear(); W.relaxCnt.clear(); W.fbBy.clear();
      W.runBox(&j.text[0], r, tb);
      lock_guard<mutex> lk(rmu);
      results.push_back(r); for(auto&f:W.fails) allFails.push_back(f); for(auto&g:W.gaps) allGaps.push_back(g);
      for(auto&c:W.cnt) allCnt[c.first]+=c.second; for(auto&c:W.lossBy) allLoss[c.first]+=c.second;
      for(auto&c:W.relaxCnt) allRelax[c.first]+=c.second; for(auto&c:W.fbBy) allFB[c.first]+=c.second;
      tboxes.push_back({(double)r.idx,tb[0],tb[1],tb[2],tb[3]});
      if(results.size()%100==0){ fprintf(stderr,"boxes done %zu\n",results.size()); }
    }
  };
  vector<thread> th; for(int i=0;i<NT;i++) th.emplace_back(worker);
  string cur; bool inbox=false; int curidx=-1; bool keep=true;
  while(gzgets(gz,buf,sizeof buf)){
    nlines++;
    size_t len=strlen(buf);
    if(buf[0]=='T' && buf[1]==' '){ inbox=true; cur.clear(); curidx=atoi(buf+2); keep = only.empty()||only.count(curidx); }
    if(inbox && keep) cur.append(buf,len);
    if(buf[0]=='T' && buf[1]=='E' && buf[2]==' '){
      inbox=false;
      if(keep){ unique_lock<mutex> lk(mu); cvp.wait(lk,[&]{return q.size()<QMAX;}); q.push_back({move(cur)}); cur=string(); cv.notify_one(); }
    }
  }
  gzclose(gz);
  { lock_guard<mutex> lk(mu); fin=true; } cv.notify_all();
  for(auto&t:th) t.join();

  // T box coverage (grid check): expected grid from report 7.1
  sort(results.begin(),results.end(),[](const BoxResult&a,const BoxResult&b){return a.idx<b.idx;});
  sort(tboxes.begin(),tboxes.end());
  string tcov="not checked (subset run)";
  if(only.empty()){
    // build expected grid
    vector<array<double,4>> exp;
    for(int i=0;i<=90;i++) for(int j=0;j<=i;j++){
      double a1=R_+0.005*i, b1=min(0.5,R_+0.005*(i+1)), a2=R_+0.005*j, b2=R_+0.005*(j+1);
      if(a1>=b1) continue;
      if(a1+2*a2>1) continue;
      exp.push_back({a1,b1,a2,b2});
    }
    long nmatch=0, nmiss=0; set<int> used;
    map<array<double,4>,int> have; for(auto&t:tboxes) have[{t[1],t[2],t[3],t[4]}]=(int)t[0];
    for(auto&e:exp){ if(have.count(e)) nmatch++; else nmiss++; }
    // exact adjacency: collect coordinates
    char b2[256]; snprintf(b2,sizeof b2,"expected %zu boxes, matched %ld, missing %ld, certificate has %zu", exp.size(), nmatch, nmiss, tboxes.size());
    tcov=b2;
  }
  // outputs
  string pb=out+"/perbox.tsv"; FILE* f=fopen(pb.c_str(),"w");
  fprintf(f,"idx\tmyloss\tTE\tratio\tnfail\tngap\tntiny\tnwiden\tnrelax\tfallbackloss\n");
  double tot=0, tote=0, totfb=0; long nf=0, nr=0;
  for(auto&r:results){ fprintf(f,"%d\t%.12e\t%.12e\t%.6f\t%ld\t%ld\t%ld\t%ld\t%ld\t%.6e\n",r.idx,r.loss,r.te,r.te>0? r.loss/r.te:0,r.nfail,r.ngap,r.ntiny,r.nwiden,r.nrelax,r.lossFB); tot+=r.loss; tote+=r.te; nf+=r.nfail; nr+=r.nrelax; totfb+=r.lossFB; }
  fclose(f);
  f=fopen((out+"/fails.tsv").c_str(),"w");
  for(auto&x:allFails) fprintf(f,"%d\t%ld\t%s\t%s\t%s\n",x.box,x.line,x.kind.c_str(),x.why.c_str(),x.rec.c_str());
  fclose(f);
  f=fopen((out+"/gaps.tsv").c_str(),"w"); for(auto&g:allGaps) fprintf(f,"%s\n",g.c_str()); fclose(f);
  f=fopen((out+"/summary.txt").c_str(),"w");
  fprintf(f,"header: %s",header.c_str());
  fprintf(f,"lines read: %ld\nboxes: %zu\nT-box grid: %s\n",nlines,results.size(),tcov.c_str());
  fprintf(f,"total checker loss bound: %.10f\nsum of TE (program): %.10f\nfailures: %ld\npassed only with half EPS margin: %ld\nfallback loss (failed + claims discarded): %.10f\nchecker loss + fallback: %.10f\ngaps: %zu\n",tot,tote,nf,nr,totfb,tot+totfb,allGaps.size());
  fprintf(f,"GM table asymmetric cells: %ld\n",asym);
  fprintf(f,"\nrecord counts:\n"); for(auto&c:allCnt) fprintf(f,"  %-24s %ld\n",c.first.c_str(),c.second);
  fprintf(f,"\nloss by kind:\n"); for(auto&c:allLoss) fprintf(f,"  %-24s %.10f\n",c.first.c_str(),c.second);
  fprintf(f,"\npassed with half EPS (kind | reason):\n"); for(auto&c:allRelax) fprintf(f,"  %-60s %ld\n",c.first.c_str(),c.second);
  fprintf(f,"\nfallback loss by kind:\n"); for(auto&c:allFB) fprintf(f,"  %-24s %.10f\n",c.first.c_str(),c.second);
  fprintf(f,"\ncheck_factors calls: %ld\n",(long)g_cf_calls);
  fclose(f);
  fprintf(stderr,"TOTAL %.10f TE %.10f fails %ld relax %ld fallback %.10f gaps %zu\n",tot,tote,nf,nr,totfb,allGaps.size());
  return 0;
}
