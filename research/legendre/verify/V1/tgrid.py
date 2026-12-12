# check that the T boxes tile {r <= a2 <= a1 <= 1/2, a1 + 2 a2 <= 1} (exact rationals of the doubles)
import gzip, sys
# usage: python3 tgrid.py cert048.txt.gz
from fractions import Fraction as Fr
T=[]
for l in gzip.open(sys.argv[1],'rt'):
  if l.startswith('T '):
    a=l.split(); T.append((int(a[1]),)+tuple(Fr(float(x)) for x in a[2:6]))
print('T boxes',len(T), 'indices 0..', max(t[0] for t in T), 'distinct', len(set(t[0] for t in T)))
r=Fr(0.048)
xs=sorted(set([t[1] for t in T]+[t[2] for t in T])); ys=sorted(set([t[3] for t in T]+[t[4] for t in T]))
print('distinct a1 breakpoints',len(xs),'a2 breakpoints',len(ys), 'min',float(xs[0]),float(ys[0]),'max',float(xs[-1]),float(ys[-1]))
# grid cells: check each elementary cell of the breakpoint grid that meets the region is covered by >=1 T box
import bisect
cover={}
for t in T:
  i0=xs.index(t[1]); i1=xs.index(t[2]); j0=ys.index(t[3]); j1=ys.index(t[4])
  for i in range(i0,i1):
    for j in range(j0,j1):
      cover[(i,j)]=cover.get((i,j),0)+1
miss=[]; over=0
for i in range(len(xs)-1):
  for j in range(len(ys)-1):
    x0,x1,y0,y1=xs[i],xs[i+1],ys[j],ys[j+1]
    # does the open cell meet the region? region: r<=y<=x<=1/2, x+2y<=1
    # cell meets region iff exists (x,y) in open cell: y<x, x<=1/2, x+2y<1, y>=r
    if y0>=Fr(1,2) or x0>=Fr(1,2): meets=False
    else:
      # take x close to x0 from above, y close to y0: need y0 < x1 and x0+2*y0 < 1 and y1>r
      meets = (y0 < x1) and (x0 + 2*y0 < 1) and (y1 > r) and (x1>r)
    if meets and (i,j) not in cover: miss.append((float(x0),float(x1),float(y0),float(y1)))
    if (i,j) in cover and cover[(i,j)]>1: over+=1
print('uncovered cells meeting region:',len(miss), miss[:10]); print('cells covered more than once:',over)
# boxes entirely outside region
out=[t[0] for t in T if not ((t[3] < t[2]) and (t[1]+2*t[3] < 1))]
print('T boxes not meeting region:',len(out),out[:10])
print('first/last boxes', [ (t[0],float(t[1]),float(t[2]),float(t[3]),float(t[4])) for t in sorted(T)[:2]], [(t[0],float(t[1]),float(t[2]),float(t[3]),float(t[4])) for t in sorted(T)[-2:]])
# lower boundary a2 >= r exactly the min, upper a1 <= 1/2
print('min a2 = r?', ys[0]==r, ' max a1', xs[-1], xs[-1]==Fr(1,2))
# bound on the loss of the uncovered slivers if they are discarded (B2 sign +): area * sup omega/(a1 a2^2)
tot=Fr(0); maxw=0
for (x0,x1,y0,y1) in miss:
  area=Fr(x1)-Fr(x0); area*= (Fr(y1)-Fr(y0)); w=min(x1-x0,y1-y0); maxw=max(maxw,w)
  tot+= area*Fr(57,100)/(Fr(x0)*Fr(y0)**2)
print('max sliver width %.3g, discard-loss bound for all slivers %.3g'%(maxw,float(tot)))
