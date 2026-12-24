import sys; sys.path.insert(0,'/home/user/Runner/orbit/tools')
import numpy as np, cv2; from world import *
res=128; n=2048; ax=(np.arange(n)+.5)*res-n*res/2
X,Z=np.meshgrid(ax,ax); out=np.zeros((n,n,3)); H=np.zeros((n,n)); best=np.full((n,n),-1e9)
for p in PIECES:
    try: rgb=p.read('s2',ax,ax,res); h=p.read('dem',ax,ax,res)[0]; lc=p.read('lc',ax,ax,res)[0]
    except FileNotFoundError as e: print('skip',p.name,e); continue
    d=dom(p,X,Z,res); m=(d>0)&(d>best)&(rgb.sum(0)>0)&(lc!=80)&(lc!=0)
    best=np.where(m,d,best); out[m]=rgb.transpose(1,2,0)[m]; H[m]=h[m]
x=np.clip(out/1e4*3.2,0,None); x=x/(1+x*.35); im=(np.clip(x,0,1)**(1/2.2)*255).astype(np.uint8); im[best<-1e8]=(28,52,74)
gz,gx=np.gradient(H,res); sh=np.clip(1+(gx*.6-gz*-.6)*-1.2,.5,1.5)[...,None]; im=np.clip(im*sh,0,255).astype(np.uint8)
cv2.imwrite('p_world.jpg',im[300:1500,150:2000,::-1])
print('max h',H.max(), 'peak at', ax[np.unravel_index(H.argmax(),H.shape)[1]], ax[np.unravel_index(H.argmax(),H.shape)[0]])
