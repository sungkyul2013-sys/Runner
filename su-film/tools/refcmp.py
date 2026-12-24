"""refcmp.py picture   brightness and colour of matching places in the reference photo and in a render"""
import cv2, sys, numpy as np
def st(im,n,b):
    h,w=im.shape[:2]; x0,y0,x1,y1=b; c=im[int(y0*h):int(y1*h),int(x0*w):int(x1*w)].reshape(-1,3)[:,::-1].astype(float); q=np.percentile(c.mean(1),[2,10,50,90,98]).round(0).astype(int); m=c.mean(0).round(0).astype(int); print(f'{n:14s} rgb {m}  2/10/50/90/98 {q}  sat {((c.max(1)-c.min(1))/np.maximum(c.max(1),1)).mean():.2f}')
r=cv2.imread('/root/.claude/uploads/81034998-e33a-525f-9622-6d84287aef15/aa6f7ce9-image.jpg'); t=cv2.imread(sys.argv[1])
print('reference')
for n,b in (('bags left',(.02,.12,.20,.26)),('wall left',(.02,.32,.12,.52)),('right wood',(.70,.25,.90,.60)),('wall right',(.88,.40,.99,.60)),('floor',(.55,.85,.70,.98)),('bags back',(.56,.09,.72,.13)),('step',(.12,.82,.30,.98)),('whole',(0,.08,1,1))): st(r,n,b)
print('ours')
for n,b in (('bags left',(.02,.22,.20,.42)),('wall left',(.02,.55,.20,.85)),('right wood',(.68,.45,.76,.85)),('wall right',(.88,.55,.99,.85)),('floor',(.45,.85,.65,.98)),('bags back',(.45,.24,.64,.33)),('step',(.31,.80,.40,.90)),('whole',(0,.2,1,1))): st(t,n,b)
