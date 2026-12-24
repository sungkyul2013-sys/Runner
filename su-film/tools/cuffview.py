import sys, json, numpy as np, cv2
sys.path.insert(0, '/home/user/Runner/su-film/src'); sys.path.insert(0, '/tmp/claude-0/s/673020358756/scratchpad/scripts'); import body, clothview as cv
R='/tmp/claude-0/s/673020358756/scratchpad/'; Q=json.load(open(R+'paths.json')); p=body.Person(Q['body'],Q['h2b'],Q['actors']+'/son/base.npz'); bf=cv.tri(p.quads); I=[]; J=sys.argv[3] if len(sys.argv)>3 else 'north_o:right_hand'
for f in sys.argv[1].split(','):
    d=np.load(R+f'work/uni3/{f}.npz'); P=[];F=[];C=[];n=0
    for k,t,c in (('south_V',bf,(.35,.48,.70)),('north_V',bf,(.35,.48,.70)),('south_jacket_X',d['south_jacket_T'],(.30,.45,.40)),('north_jacket_X',d['north_jacket_T'],(.42,.58,.66)),('north_trousers_X',d['north_trousers_T'],(.42,.58,.66)),('south_trousers_X',d['south_trousers_T'],(.30,.45,.40))): P.append(d[k].astype(float)); F.append(np.asarray(t).astype(int)+n); C.append(np.tile(c,(len(t),1))); n+=len(d[k])
    P,F,C=np.vstack(P),np.vstack(F),np.vstack(C).astype(float); a,b=J.split(':'); o=d[a][p.j(b)]
    for az,el in ((147,6),(110,10),(190,10),(60,15)): I.append(cv.shade(P,F,C,az,el,W=430,H=430,c=tuple(o+[0,-.02,0]),span=.46))
cv2.imwrite(sys.argv[2],(np.clip(np.vstack([np.hstack(I[i:i+4]) for i in range(0,len(I),4)]),0,1)**(1/2.2)*255).astype(np.uint8),[1,92])
