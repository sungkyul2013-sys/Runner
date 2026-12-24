"""Which curl of the two free fingers and which lean of the pencil lets the hand rest on the paper like a writer's hand?"""
import sys, io, contextlib, itertools, numpy as np, json, math; sys.path.insert(0,'/home/user/Runner/su-film/src')
import closeup as C
C.true_size(); I=np.eye(3); out=[]
for ring,little in (([4,0,34,14],[2,0,20,8]),([8,0,52,24],[6,0,44,20]),([14,2,60,30],[12,0,56,30]),([2,4,60,30],[0,2,60,34])):
    h=C.writer(dict(ring=ring,little=little))
    for tilt,lean in itertools.product((26,34,42,50),(-62,-42,-22)):
        ln,tl=math.radians(lean),math.radians(tilt); u=np.array([math.cos(ln)*math.sin(tl),math.sin(ln)*math.sin(tl),math.cos(tl)]); b=io.StringIO()
        with contextlib.redirect_stdout(b): h.settle(np.zeros(3),u,I,-55.,rolls=np.arange(-90,91,6.),grips=(.030,.034))
        v=json.loads(b.getvalue().split('direction')[1]); out.append((v[0],tilt,lean,ring,little,v[1:]))
out.sort(key=lambda t:t[0]); [print(o) for o in out[:9]]
