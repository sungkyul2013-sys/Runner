import sys,numpy as np,cv2
S='/tmp/claude-0/-home-user-Runner/2fda49e3-f685-5feb-9761-a14bd043c267/scratchpad/n/src/'
x0,z0,x1,z1,w=map(float,sys.argv[2:7]); w=int(w); h=int(w*(z1-z0)/(x1-x0)); im=np.full((h,w,3),24,np.uint8); mx=int(sys.argv[7]) if len(sys.argv)>7 else 3
C=[(80,120,255),(60,200,255),(120,255,120),(255,200,90),(150,150,150),(90,90,90),(70,70,70)]
import cv2
for p in ('bay','fuji','seoul'):
    d=np.load(S+f'road_{p}.npz'); E=d['E']; V=d['V']
    P=((V[:,:2]-[x0*1000,z0*1000])/[(x1-x0)*1000,(z1-z0)*1000]*[w,h]*16).astype(np.int32)
    for c in range(mx,-1,-1):
        for e in E[E[:,0]==c]:
            q=P[e[3]:e[3]+e[4]]
            if q[:,0].max()<0 or q[:,0].min()>w*16 or q[:,1].max()<0 or q[:,1].min()>h*16: continue
            cv2.polylines(im,[q],False,C[c],2 if c<2 else 1,cv2.LINE_AA,4)
for k in range(int(np.ceil(x0/5)*5),int(x1)+1,5): X=int((k-x0)/(x1-x0)*w); cv2.putText(im,str(k),(X,12),0,.4,(255,255,255),1); cv2.line(im,(X,0),(X,h),(50,50,50),1)
for k in range(int(np.ceil(z0/5)*5),int(z1)+1,5): Y=int((k-z0)/(z1-z0)*h); cv2.putText(im,str(k),(2,Y),0,.4,(255,255,255),1); cv2.line(im,(0,Y),(w,Y),(50,50,50),1)
cv2.imwrite(sys.argv[1],im)
