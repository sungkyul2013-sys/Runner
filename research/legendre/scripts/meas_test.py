import math, itertools
from scipy import integrate
def code_meas(al, be):
    n=len(al)
    sep=all(be[i+1]<=al[i]+1e-15 for i in range(n-1))
    if sep:
        m=1.0
        for i in range(n-1): m*=math.log(be[i]/al[i])
        return m*(1/al[n-1]-1/be[n-1])
    pts=sorted(set(al+be)); K=len(pts)-1
    dp=[0.0]*(n+1); dp[0]=1.0
    for k in range(K-1,-1,-1):
        u,v=pts[k],pts[k+1]; L=math.log(v/u); ndp=[0.0]*(n+1)
        for i in range(n+1):
            if dp[i]==0: continue
            ndp[i]+=dp[i]; fp=1.0
            for j in range(i+1,n+1):
                vi=j-1
                if al[vi]>u+1e-15 or be[vi]<v-1e-15: break
                c=j-i
                if j<n:
                    fp*=L/c; ndp[j]+=dp[i]*fp
                else:
                    p=c-1; term=1.0
                    for t in range(1,p+2): term*=L/t
                    s=term
                    for t in range(p+2,p+26):
                        term*=L/t; s+=term
                    ndp[n]+=dp[i]*(s/v)
        dp=ndp
    return dp[n]
def fixed_meas(al,be):
    # same DP but with correct last-variable factor sum_{t>=c} C(t-1,c-1) L^t/t!
    n=len(al)
    pts=sorted(set(al+be)); K=len(pts)-1
    dp=[0.0]*(n+1); dp[0]=1.0
    for k in range(K-1,-1,-1):
        u,v=pts[k],pts[k+1]; L=math.log(v/u); ndp=[0.0]*(n+1)
        for i in range(n+1):
            if dp[i]==0: continue
            ndp[i]+=dp[i]; fp=1.0
            for j in range(i+1,n+1):
                vi=j-1
                if al[vi]>u+1e-15 or be[vi]<v-1e-15: break
                c=j-i
                if j<n:
                    fp*=L/c; ndp[j]+=dp[i]*fp
                else:
                    s=sum(math.comb(t-1,c-1)*L**t/math.factorial(t) for t in range(c,c+40))
                    ndp[n]+=dp[i]*(s/v)
        dp=ndp
    return dp[n]
def num_meas(al,be):
    n=len(al)
    def f(*a):
        a=a[::-1]  # nquad passes innermost first
        for i in range(n-1):
            if not a[i]>a[i+1]: return 0.0
        p=1.0
        for i in range(n-1): p*=a[i]
        return 1.0/(p*a[n-1]**2)
    ranges=[(al[i],be[i]) for i in range(n)][::-1]
    return integrate.nquad(f, ranges, opts={'limit':200,'epsabs':1e-13,'epsrel':1e-10})[0]
tests=[([0.20,0.15],[0.25,0.22]),([0.30,0.10],[0.32,0.30]),([0.4,0.3,0.1],[0.42,0.32,0.31]),([0.30,0.25,0.20],[0.35,0.35,0.35]),([0.2,0.1,0.1,0.05],[0.22,0.2,0.2,0.2])]
for al,be in tests:
    c=code_meas(al,be); fx=fixed_meas(al,be)
    try: nm=num_meas(al,be)
    except Exception as e: nm=float('nan')
    print(al,be,'code=%.8g fixed=%.8g numeric=%.8g  code/num=%.5f'%(c,fx,nm,c/nm))
