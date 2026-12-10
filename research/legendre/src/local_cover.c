/* Local (mod p) barrier for Legendre.
   For given n, try to choose a_p (p prime <= n) so that for every k in [1,2n]
   some p <= n divides a_p^2 + k.  Equivalently the classes r_p = -a_p^2 mod p
   cover [1,2n].  Randomized greedy set cover with restarts.
   Usage: ./cover nmin nmax restarts seed   -> prints, per n, whether a cover was found
          ./cover -cert n restarts seed     -> prints one certificate "p a_p" lines */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static unsigned long long rs;
static unsigned rnd(void){ rs ^= rs<<13; rs ^= rs>>7; rs ^= rs<<17; return (unsigned)(rs>>11); }
static int primes[2000], np;
static int try_cover(int n, int *apick){
  int L = 2*n, i, k;
  static int cov[5000], cnt[400][2000], used[400], allowed[400][2000];
  memset(cov,0,sizeof(int)*(L+1));
  for(i=0;i<np;i++){ int p=primes[i]; used[i]=0;
    for(k=0;k<p;k++){cnt[i][k]=0; allowed[i][k]=0;}
    for(k=0;k<p;k++){ allowed[i][ ((long long)p*p - (long long)k*k % p) % p ] = 1; }
    for(k=1;k<=L;k++) cnt[i][k%p]++; }
  int left = L;
  for(int step=0; step<np && left>0; step++){
    int bi=-1, br=-1, bg=-1, ties=0;
    for(i=0;i<np;i++){ if(used[i]) continue; int p=primes[i];
      for(k=0;k<p;k++){ if(!allowed[i][k]) continue; int g=cnt[i][k];
        if(g>bg){bg=g;bi=i;br=k;ties=1;}
        else if(g==bg){ ties++; if(rnd()%ties==0){bi=i;br=k;} } } }
    if(bg<=0) break;
    used[bi]=1; int p=primes[bi];
    /* record a with -a^2 = br mod p */
    for(k=0;k<p;k++) if( ((long long)p*p - (long long)k*k % p) % p == br ){ apick[bi]=k; break; }
    for(k=(br==0?p:br); k<=L; k+=p) if(!cov[k]){ cov[k]=1; left--;
        for(int j=0;j<np;j++) cnt[j][k%primes[j]]--; }
  }
  for(i=0;i<np;i++) if(!used[i]) apick[i]=0;  /* unused primes: any a */
  return left;
}
static void setprimes(int n){ np=0; for(int p=2;p<=n;p++){int q=1; for(int d=2;d*d<=p;d++) if(p%d==0){q=0;break;} if(q) primes[np++]=p;} }
static int verify(int n,int *a){ for(int k=1;k<=2*n;k++){ int ok=0;
    for(int i=0;i<np;i++){ long long p=primes[i]; if( ((long long)a[i]*a[i] + k) % p == 0 ){ok=1;break;} }
    if(!ok) return 0; } return 1; }
int main(int argc,char**argv){
  static int a[400];
  if(argc>=2 && strcmp(argv[1],"-cert")==0){ int n=atoi(argv[2]), R=atoi(argv[3]); rs=strtoull(argv[4],0,10)|1;
    setprimes(n); for(int t=0;t<R;t++){ if(try_cover(n,a)==0 && verify(n,a)){
        printf("# n=%d primes<=n: %d  cover found at restart %d, verified\n",n,np,t);
        for(int i=0;i<np;i++) printf("%d %d\n",primes[i],a[i]); return 0; } }
    printf("# n=%d no cover in %d restarts\n",n,R); return 1; }
  int n0=atoi(argv[1]), n1=atoi(argv[2]), R=atoi(argv[3]); rs=strtoull(argv[4],0,10)|1;
  for(int n=n0;n<=n1;n++){ setprimes(n); int best=1<<30, found=-1;
    for(int t=0;t<R;t++){ int l=try_cover(n,a); if(l<best) best=l; if(l==0 && verify(n,a)){found=t;break;} }
    printf("%d %d %d\n",n,found>=0,best); fflush(stdout); }
  return 0; }
