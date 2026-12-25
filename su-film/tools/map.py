import sys, numpy as np, cv2; sys.path.insert(0,'/home/user/Runner/su-film/src')
import sheet as S; R='/tmp/claude-0/s/673020358756/scratchpad/'
s=S.Sheet(R+'assets/paper/world',R+'assets/pulp',pencil=True); st=.08; x=np.arange(-54,66,st); y=np.arange(119,-39,-st); X,Y=np.meshgrid(x,y); I=s.ink(X,Y); im=np.full(X.shape+(3,),235,np.uint8); H=s.hill(X.ravel(),Y.ravel()).reshape(X.shape); g=np.clip(235+ (np.gradient(H,axis=1)*900),120,255).astype(np.uint8); im[...]=g[...,None]; im[I>0]=(40,30,30); P=s.map(s.P,X,Y); im[P>0]=(60,60,200)
im=cv2.resize(im,None,fx=.72,fy=.72,interpolation=cv2.INTER_AREA); k=.72/st
for v in range(-50,66,10): cv2.line(im,(int((v+54)*k),0),(int((v+54)*k),im.shape[0]),(210,170,120),1); cv2.putText(im,str(v),(int((v+54)*k)+2,12),0,.42,(160,60,0),1,cv2.LINE_AA)
for v in range(-30,119,10): cv2.line(im,(0,int((119-v)*k)),(im.shape[1],int((119-v)*k)),(210,170,120),1); cv2.putText(im,str(v),(2,int((119-v)*k)-3),0,.42,(160,60,0),1,cv2.LINE_AA)
cv2.imwrite(R+'work/map.jpg',im); print(im.shape)
