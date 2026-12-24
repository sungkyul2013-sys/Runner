"""skyview.py out.jpg sunaz sunel   every sky photograph as the trench camera would see it (35 mm, lowest nine degrees above the horizon in the upper third)"""
import sys, glob, os, numpy as np, cv2; os.environ['OPENCV_IO_ENABLE_OPENEXR']='1'
S='/tmp/claude-0/s/673020358756/scratchpad/'; out=sys.argv[1]; W,H=560,236; rows=[]
import importlib.util
src=open('/home/user/Runner/su-film/src/scene2.py').read(); i=src.index('SUNAZ = dict('); SUN=eval(src[i+8:src.index(')',i)+1])
def look(f,name,saz):
    im=cv2.imread(f,cv2.IMREAD_UNCHANGED).astype(np.float32); h,w=im.shape[:2]; a0=SUN.get(name,next((v for k,v in SUN.items() if k.startswith(name)),0.))
    y,x=np.mgrid[0:H,0:W]; u=(x-W/2)/(W*35/36); v=-(y-H/2)/(W*35/36); p=np.radians(-3.4); d=np.stack([u,np.cos(p)-v*np.sin(p),np.sin(p)+v*np.cos(p)],-1); d/=np.linalg.norm(d,axis=-1,keepdims=True)
    el=np.arcsin(d[...,2]); az=np.degrees(np.arctan2(d[...,1],d[...,0])); q=im[::max(1,h//512),::max(1,w//1024)]; l=q.mean(-1); k=np.unravel_index(np.argmax(cv2.GaussianBlur(l,(0,0),2)),l.shape); sunel=90-(k[0]+.5)/l.shape[0]*180; sx=(k[1]+.5)/l.shape[1]
    # image column of the sun is known from the pixels themselves; east-west handedness: longitude falls to the right in Blender's equirect
    lon=(sx-(az-saz)*(-1)*-1/360.)%1.; mx=(lon*w).astype(np.float32); my=((.5-el/np.pi)*h).astype(np.float32); r=cv2.remap(im,mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP); m=np.median(r[el>.01]); t=r/(m*2.2); t=t/(1+t)*1.25; t=np.clip(t,0,1)**(1/2.2); t[el<0]*=.25; t=(t*255).astype(np.uint8).copy(); cv2.putText(t,f'{name[:26]} sun el {sunel:.0f} med {m:.2f}',(6,H-8),0,.42,(255,255,255),1,cv2.LINE_AA); return t
saz=float(sys.argv[2]); L=[]
for f in sorted(glob.glob(S+'assets/polyhaven/hdri/*_1k.hdr')): n=os.path.basename(f)[:-7]; L.append(look(f,n,saz))
while len(L)%3: L.append(np.zeros_like(L[0]))
cv2.imwrite(out,np.vstack([np.hstack(L[i:i+3]) for i in range(0,len(L),3)]),[1,88])
