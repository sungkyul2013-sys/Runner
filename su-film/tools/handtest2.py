import sys; sys.path.insert(0,'/tmp/claude-0/s/673020358756/scratchpad/scripts'); from handtest import *
out=[]; h=H.Hand('grip'); V=[(0,10),(60,20),(120,20),(180,10),(240,20)]
a=h.pinch({},gap=.0003); out+=draw(h,h.pose(a),V)
b=h.pinch({},fingers=('thumb','index','middle'),gap=.0006); out+=draw(h,h.pose(b),V)
h=H.Hand('open'); V=[(0,10),(60,20),(120,20),(180,10),(300,20)]
c=h.pinch(dict(index=[25,0,22,10],middle=[36,0,30,14],ring=[48,0,36,18],little=[52,0,34,16],thumb=[20,12,6,8]),gap=.0003); out+=draw(h,h.pose(c),V)
cv2.imwrite('/tmp/claude-0/s/673020358756/scratchpad/renders/check/ht2.jpg',np.vstack([np.hstack(out[i:i+5]) for i in (0,5,10)]),[1,90])
