import sys; sys.path.insert(0,'/home/user/Runner/orbit/tools')
import numpy as np, cv2; from world import *
name,x0,z0,n,res=sys.argv[1],*map(float,sys.argv[2:6]); n=int(n)
r=sample(x0,z0,n,res); x=np.clip(r['rgb']*3.4,0,None); x=x/(1+x*.35); im=np.clip(x,0,1)**(1/2.2)*255
gz,gx=np.gradient(r['h'],res); sh=np.clip(1-(gx*.6+gz*.6)*1.3,.45,1.6)[...,None]; im=im*sh
im[r['sdf']<0]=im[r['sdf']<0]*.5+np.array([14,40,60])*.5
cv2.imwrite(f'p_{name}.jpg',np.clip(im,0,255).astype(np.uint8)[...,::-1],[1,88]); print(name,'h',r['h'].min(),r['h'].max())
