#include "iv.h"
#include <cstdio>
int main(){ iv_init(); I a=rat(1,3), b=rat(6,125), c=rat(18,5); I d=a*b+c; I e=a-b; I f=rat(2,7)*rat(-3,11);
 printf("%.20g %.20g\n%.20g %.20g\n%.20g %.20g\n%.20g %.20g\n%.20g %.20g\n",a.lo,a.hi,b.lo,b.hi,d.lo,d.hi,e.lo,e.hi,f.lo,f.hi);
 printf("ok=%d\n", a.lo<a.hi && b.lo<b.hi && d.lo<d.hi && f.lo<f.hi);}
