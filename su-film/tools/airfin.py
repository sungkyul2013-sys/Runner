"""airfin.py name[_0000] out.jpg '{air}' '{finish}' ['{motes}']   walk the light through the smoke, add the lit dust, then finish the picture"""
import sys, json, time; sys.path.insert(0,'/home/user/Runner/su-film/src'); import air, finish as F, numpy as np
S='/tmp/claude-0/s/673020358756/scratchpad/work/exr/s3_'; n=sys.argv[1]; t=time.time(); A=air.gather(S+n+'.exr',S+n+'_sun.exr',S+n+'_where.npz',**json.loads(sys.argv[3])); print('air',round(time.time()-t,1),'s; light gathered',A[0].mean((0,1)).round(3),'let through',A[1].mean().round(3)); b=F.load(S+n+'.exr')
if len(sys.argv)>5: k=json.loads(sys.argv[5]); M=F.load(S+n+'_sun.exr')['z']; A=(A[0]+air.motes(b,S+n+'_where.npz',np.where(M>1e4,1e4,M),**k),A[1])
F.save(F.finish(b,air=A,**json.loads(sys.argv[4])),sys.argv[2])
