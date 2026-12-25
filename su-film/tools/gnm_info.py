import sys; sys.path.insert(0,'/home/user/google/gnm')
import numpy as np
raw=sys.argv[1]
for n in ('gnm_head','gnm_body'):
    d=np.load(f'{raw}/{n}.npz',allow_pickle=False)
    print('\n#####',n)
    for k in d.files:
        a=d[k]; print(f'{k:42s}',a.dtype,a.shape, (a.reshape(-1)[:3] if a.dtype.kind in 'fi' and a.size<8 else ''))
