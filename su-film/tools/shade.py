"""shade.py out.jpg '{sheet}' ...   the relief of the letter under a low sun, straight from above (x -24..24 m, y -6..24 m)"""
import sys, json, numpy as np, cv2, math; sys.path.insert(0, '/home/user/Runner/su-film/src'); import sheet as S
A='/tmp/claude-0/s/673020358756/scratchpad/assets'; L=[]
for c in sys.argv[2:]:
    s = S.Sheet(A+'/paper/world', A+'/pulp', **json.loads(c)); st=.05; X,Y=np.meshgrid(np.arange(-24,24,st),np.arange(24,-6,-st)); z=s.hill(X,Y); gx=np.gradient(z,st,axis=1); gy=-np.gradient(z,st,axis=0); n=np.stack([-gx,-gy,np.ones_like(z)],-1); n/=np.linalg.norm(n,axis=-1,keepdims=True); az,el=math.radians(127),math.radians(24); l=np.array([math.cos(az)*math.cos(el),math.sin(az)*math.cos(el),math.sin(el)]); q=np.clip(n@l,0,1); im=np.clip(q*1.5,0,1)**(1/2.2)*235; im[s.ink(X,Y)>0]=20; print(c,'slope 50/90/99 %',(np.percentile(np.hypot(gx,gy),[50,90,99])*100).round(0)); L.append(cv2.resize(im.astype(np.uint8),None,fx=.9,fy=.9,interpolation=cv2.INTER_AREA))
cv2.imwrite(sys.argv[1],np.vstack([np.hstack(L[i:i+2]) for i in range(0,len(L),2)]),[1,90])
