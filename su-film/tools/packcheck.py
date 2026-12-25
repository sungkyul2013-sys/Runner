import sys, os, glob, numpy as np; sys.path.insert(0,'/home/user/Runner/su-film/state'); import pack
S='/tmp/claude-0/s/673020358756/scratchpad/'; k,n=int(sys.argv[1]),int(sys.argv[2]); L=sorted(glob.glob(S+'packtest/**/*.xz',recursive=True))[k::n]
for p in L:
    r=os.path.relpath(p,S+'packtest')[:-3]; d=pack.read(p)
    if r.endswith('.fluid'):
        e=max(float(np.abs(np.load(S+r[:-6]+'/'+str(m))['X']-d['X'][i]).max()) for i,m in enumerate(d['names'])); print(r,'frames',len(d['names']),'largest error in the simulation unit',round(e,6)); continue
    a=pack.load(S+r); bad=[q for q in a if q not in d or a[q].shape!=d[q].shape]; e=max([float(np.abs(a[q].astype(np.float64)-d[q].astype(np.float64)).max()) for q in a if a[q].dtype.kind in 'fiub' and a[q].size] or [0]); print(r,'BAD '+str(bad) if bad else 'ok','largest error',f'{e:.2e}')
