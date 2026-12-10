// Numerical study for the RH/Legendre note.
// (a) For each n with (n+1)^2 <= NMAX: c_n = #primes in (n^2,(n+1)^2).
// (b) Moments of D_H(x) = theta(x+H) - theta(x) - H over integers x in [X,2X), for several H.
// Segmented sieve of Eratosthenes; streaming window sums with a ring buffer.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <stdint.h>
typedef unsigned long long u64;
int main(int argc,char**argv){
  u64 NMAX = strtoull(argv[1],0,10);       // sieve limit
  u64 X = strtoull(argv[2],0,10);          // moment range [X,2X)
  int nh = argc-3; u64 H[8]; for(int i=0;i<nh;i++) H[i]=strtoull(argv[3+i],0,10);
  u64 Hmax=0; for(int i=0;i<nh;i++) if(H[i]>Hmax) Hmax=H[i];
  if (2*X + Hmax + 2 > NMAX) { fprintf(stderr,"NMAX too small\n"); return 1; }
  u64 R = (u64)sqrtl((long double)NMAX)+2;
  // base primes
  char *bs = calloc(R+1,1); u64 nb=0; u64 *bp = malloc(sizeof(u64)*(R/2+10));
  for(u64 i=2;i<=R;i++){ if(!bs[i]){ bp[nb++]=i; for(u64 j=i*i;j<=R;j+=i) bs[j]=1; } }
  // Legendre counts
  u64 NL = (u64)sqrtl((long double)NMAX); while((NL+1)*(NL+1) > NMAX) NL--; // need (n+1)^2<=NMAX
  unsigned *cnt = calloc(NL+2,sizeof(unsigned));
  // ring buffer of primality for the last Hmax+1 integers
  u64 RB = Hmax+1; unsigned char *ring = calloc(RB,1);
  double W[8]={0}; long double S2[8]={0},S4[8]={0},S1[8]={0},S3[8]={0}; long double mn[8],mx[8];
  for(int i=0;i<nh;i++){mn[i]=1e300;mx[i]=-1e300;}
  const u64 SEG = 1<<22; unsigned char *seg = malloc(SEG);
  u64 sq_n = 1; // current n with n^2 < m <= (n+1)^2 ...
  for(u64 lo=0; lo<=NMAX; lo+=SEG){
    u64 hi = lo+SEG; if(hi>NMAX+1) hi=NMAX+1; u64 len=hi-lo;
    memset(seg,1,len);
    for(u64 k=0;k<nb;k++){ u64 p=bp[k]; if(p*p>=hi) break;
      u64 st = p*p; if(st<lo){ st = ((lo+p-1)/p)*p; }
      for(u64 j=st;j<hi;j+=p) seg[j-lo]=0; }
    if(lo==0){ seg[0]=0; if(len>1) seg[1]=0; }
    for(u64 m=lo;m<hi;m++){
      unsigned char pr = seg[m-lo];
      double lm = pr? log((double)m) : 0.0;
      // Legendre count: m in ((n)^2,(n+1)^2)
      if(pr && m>=2){ u64 n=(u64)sqrtl((long double)m); while(n*n>m) n--; while((n+1)*(n+1)<=m) n++; if(n<=NL) cnt[n]++; }
      // windows: W_H(m) = sum_{m-H < p <= m} log p ; x = m-H
      u64 slot = m % RB;
      for(int i=0;i<nh;i++){
        W[i] += lm;
        if(m>=H[i]){ u64 t=m-H[i]; unsigned char pt = ring[t%RB]; if(pt) W[i]-=log((double)t); 
          u64 x=t; if(x>=X && x<2*X){ long double d = (long double)W[i] - (long double)H[i];
            S1[i]+=d; S2[i]+=d*d; S3[i]+=d*d*d; S4[i]+=d*d*d*d; if(d<mn[i])mn[i]=d; if(d>mx[i])mx[i]=d; } }
      }
      ring[slot]=pr;
    }
  }
  // output moments
  for(int i=0;i<nh;i++){
    printf("H=%llu X=%llu  sum1=%.6Le sum2=%.6Le sum3=%.6Le sum4=%.6Le min=%.3Lf max=%.3Lf\n",
      H[i],X,S1[i],S2[i],S3[i],S4[i],mn[i],mx[i]);
  }
  // Legendre counts to file
  FILE*f=fopen("legendre_counts.txt","w"); for(u64 n=1;n<=NL;n++) fprintf(f,"%llu %u\n",n,cnt[n]); fclose(f);
  return 0;
}
