import gzip,hashlib,sys
# usage: python3 fp.py results/cert048_perbox.txt.gz cert048.txt.gz   (writes mine_perbox.txt)
ref={}
for l in gzip.open(sys.argv[1],'rt'):
  a=l.split(); ref[int(a[0])]=(a[1],a[2])
lines=0; nbytes=0; cur=None; h=None; mine={}; content=hashlib.md5(); tes={}
with gzip.open(sys.argv[2],'rb') as f:
  for l in f:
    lines+=1; nbytes+=len(l)
    if l.startswith(b'T '):
      cur=int(l.split()[1]); h=hashlib.md5()
    if h is not None: h.update(l)
    if l.startswith(b'TE '):
      a=l.split(); mine[cur]=h.hexdigest(); tes[cur]=a[2].decode(); h=None
print('lines',lines,'bytes',nbytes,'boxes',len(mine))
same=sum(1 for k in ref if k in mine and mine[k]==ref[k][0])
tesame=sum(1 for k in ref if k in tes and tes[k]==ref[k][1])
print('perbox md5 equal',same,'of',len(ref),' TE string equal',tesame)
diff=[k for k in ref if k in mine and mine[k]!=ref[k][0]]
print('md5 differ (first 20):',diff[:20])
import math
s=sum(float(tes[k]) for k in tes); print('TE sum %.10f'%s)
# content digest attempts: md5 of concatenated per-box md5 in index order
c=hashlib.md5(''.join(mine[k] for k in sorted(mine)).encode()).hexdigest(); print('digest(concat md5 sorted)',c)
c2=hashlib.md5(''.join(mine[k]+'\n' for k in sorted(mine)).encode()).hexdigest(); print('digest(concat md5+nl)',c2)
open('mine_perbox.txt','w').write(''.join('%d %s %s\n'%(k,mine[k],tes[k]) for k in sorted(mine)))
