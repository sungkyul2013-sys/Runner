import numpy as np, cv2, sys
S='/tmp/claude-0/s/673020358756/scratchpad/'; out=[]
for k in sys.argv[2:]:
    z=np.load(S+f'work/plume/{k}.npz'); bg=np.array([.62,.50,.42])[::-1]; c=z['S'][...,None]*np.array([1.,.72,.45])[::-1]*.30+z['A'][...,None]*np.array([.20,.21,.24])[::-1]*.55; im=c*np.array([.5,.55,.6])*1.2+bg*(1-z['O'][...,None]); im=np.clip(im,0,1)**(1/2.2); im=(im[::-1]*255).astype(np.uint8); out.append(cv2.resize(im,(int(im.shape[1]*640/im.shape[0]),640),interpolation=cv2.INTER_AREA))
cv2.imwrite(sys.argv[1],np.hstack(out))
