import sys; sys.path.insert(0,'/tmp/claude-0/s/673020358756/scratchpad/scripts'); sys.argv=['x','y']
import cry5 as C5, numpy as np
from cry5 import *
V=fast(cry(a=.0068,pinch=.0042,c=.0030,wide=.0036,cheek=.0040,squeeze=.0036,part=.0022)); old=np.load(S+'work/uni2/faces4.npz'); np.savez(S+'work/uni2/faces5.npz',north=V.astype(np.float32),south=old['south'],north0=N0.astype(np.float32),south0=M.verts(ID['south'].astype(float), ex[0] * 0, I4, I0).astype(np.float32)); print('saved', np.round(G.gaps(V),2))
