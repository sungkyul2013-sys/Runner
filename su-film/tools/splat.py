"""union of everything the splash ever touched, over time -> picture and npz"""
import numpy as np, cv2, glob, sys
fs=sorted(glob.glob('/tmp/claude-0/s/673020358756/scratchpad/work/blood/%s/0*.npz'%sys.argv[1])); st=.03; z=np.load(fs[-1]); lo=np.array([-14.,-14.]); n=int(28/st); U=np.zeros((n,n),np.float32); T0=[]
for f in fs:
    z=np.load(f); X,d=z['X'],float(z['d']); k=X[:,2]<1.6*d; i=((X[k,:2]-lo)/st).astype(int); g=(i>=0).all(1)&(i<n).all(1); A=np.zeros((n,n),np.float32); np.add.at(A,(i[g,1],i[g,0]),d**3/st**2); A=cv2.GaussianBlur(A,(0,0),.55*d/st); U=np.maximum(U,A); T0.append((float(z['t']),(A>.25*d).mean()*28*28))
print('d',d,'area by time',[(round(a,2),round(b,1)) for a,b in T0]); A=np.zeros((n,n),np.float32); X=z['X']; i=((X[:,:2]-lo)/st).astype(int); g=(i>=0).all(1)&(i<n).all(1); np.add.at(A,(i[g,1],i[g,0]),d**3/st**2); A=cv2.GaussianBlur(A,(0,0),.55*d/st)
m=(U>.25*d); f=(A>.25*d); im=np.full((n,n,3),235,np.uint8); im[m]=(60,60,190); im[f]=(30,20,110); cv2.imwrite('/tmp/claude-0/s/673020358756/scratchpad/renders/check/splat_%s.jpg'%sys.argv[1],im[::-1]); print('final thickness mm',np.percentile(A[f],[5,50,95,99.5]).round(2),'volume',len(X)*d**3)
