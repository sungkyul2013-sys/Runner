import sys
from math import prod
lines=[l.split() for l in open(sys.argv[1]) if not l.startswith('#')]
pa=[(int(p),int(a)) for p,a in lines]
n=int(sys.argv[2]); P=prod(p for p,_ in pa)
# CRT
A=0
for p,a in pa:
    M=P//p; A=(A + a*M*pow(M,-1,p))%P
A+=P   # make A large so A^2+k is certainly composite
bad=[k for k in range(1,2*n+1) if all((A*A+k)%p for p,_ in pa)]
print("n=%d  #primes=%d  A has %d digits  uncovered k: %s"%(n,len(pa),len(str(A)),bad))
print("A =",A)
# sanity: the real n has primes in its interval
def isp(m):
    if m<2: return False
    d=2
    while d*d<=m:
        if m%d==0: return False
        d+=1
    return True
print("real interval (%d^2,%d^2) has %d primes"%(n,n+1,sum(isp(m) for m in range(n*n+1,(n+1)**2))))
