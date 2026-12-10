import math, sys
sys.path.insert(0,'/tmp/claude-0/s/085044399474/scratchpad/work')
from scipy import integrate
exec(open('/tmp/claude-0/s/085044399474/scratchpad/work/meas_test.py').read().split('def num_meas')[0])
def nested(al,be,i=0,upper=None):
    n=len(al)
    lo=al[i]; hi=be[i] if upper is None else min(be[i],upper)
    if hi<=lo: return 0.0
    if i==n-1:
        return 1.0/lo-1.0/hi
    f=lambda a: nested(al,be,i+1,a)/a
    return integrate.quad(f,lo,hi,epsabs=1e-14,epsrel=1e-12,limit=200)[0]
tests=[([0.20,0.15],[0.25,0.22]),([0.30,0.10],[0.32,0.30]),([0.4,0.3,0.1],[0.42,0.32,0.31]),([0.30,0.25,0.20],[0.35,0.35,0.35]),([0.2,0.1,0.1,0.05],[0.22,0.2,0.2,0.2]),([0.3,0.2,0.15,0.12],[0.31,0.21,0.2,0.2])]
for al,be in tests:
    c=code_meas(al,be); fx=fixed_meas(al,be); nm=nested(al,be)
    print(al,be,'code=%.8g fixed=%.8g numeric=%.8g  code/num=%.5f fixed/num=%.6f'%(c,fx,nm,c/nm,fx/nm))
