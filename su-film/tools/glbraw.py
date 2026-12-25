"""glbraw.py uid ...   read a .glb without Blender: merged mesh in work/raw_<4>.npz (V, F, U, part) and its colour pictures"""
import sys, json, struct, os, numpy as np
S='/tmp/claude-0/s/673020358756/scratchpad/'
CT={5120:np.int8,5121:np.uint8,5122:np.int16,5123:np.uint16,5125:np.uint32,5126:np.float32}; NC=dict(SCALAR=1,VEC2=2,VEC3=3,VEC4=4,MAT4=16)
def mat(n):
    if 'matrix' in n: return np.array(n['matrix'],float).reshape(4,4).T
    M=np.eye(4); 
    if 'scale' in n: M=np.diag([*n['scale'],1.])@M
    if 'rotation' in n: x,y,z,w=n['rotation']; R=np.eye(4); R[:3,:3]=[[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]]; M=R@M
    if 'translation' in n: T=np.eye(4); T[:3,3]=n['translation']; M=T@M
    return M
for u in sys.argv[1:]:
    b=open(S+f'assets/objaverse/{u}.glb','rb').read(); at=12; J=None; B=b''
    while at<len(b): n,t=struct.unpack('<II',b[at:at+8]); q=b[at+8:at+8+n]; J=json.loads(q) if t==0x4E4F534A else J; B=q if t==0x004E4942 else B; at+=8+n
    def acc(i):
        a=J['accessors'][i]; v=J['bufferViews'][a['bufferView']]; d=CT[a['componentType']]; c=NC[a['type']]; o=v.get('byteOffset',0)+a.get('byteOffset',0); st=v.get('byteStride',0) or d().itemsize*c; n=a['count']
        if st==d().itemsize*c: return np.frombuffer(B,d,n*c,o).reshape(n,c)
        return np.lib.stride_tricks.as_strided(np.frombuffer(B,np.uint8,offset=o),(n,st),(st,st))[:,:d().itemsize*c].copy().view(d).reshape(n,c)
    V,F,U,K,m=[],[],[],[],0; names=[]
    def walk(i,M):
        global m
        n=J['nodes'][i]; M=M@mat(n)
        if 'mesh' in n:
            for p in J['meshes'][n['mesh']]['primitives']:
                v=acc(p['attributes']['POSITION']).astype(float)@M[:3,:3].T+M[:3,3]; f=(acc(p['indices']).astype(np.int64).ravel() if 'indices' in p else np.arange(len(v))).reshape(-1,3); uv=acc(p['attributes']['TEXCOORD_0']).astype(float) if 'TEXCOORD_0' in p['attributes'] else np.zeros((len(v),2)); V.append(v); F.append(f+m); U.append(uv); K.append(np.full(len(f),len(names))); names.append((n.get('name'),J['meshes'][n['mesh']].get('name'),p.get('material'))); m+=len(v)
        [walk(c,M) for c in n.get('children',[])]
    [walk(i,np.eye(4)) for i in J['scenes'][J.get('scene',0)]['nodes']]; V,F,U,K=map(np.concatenate,(V,F,U,K)); V=np.c_[V[:,0],-V[:,2],V[:,1]]; np.savez(S+f'work/raw_{u[:4]}.npz',V=V,F=F,U=U,K=K); print(u[:4],len(V),len(F),'size',np.ptp(V,axis=0).round(3),names[:6],[ (i.get('mimeType'),i.get('name')) for i in J.get('images',[])][:4])
    for k,i in enumerate(J.get('images',[])[:4]):
        if 'bufferView' in i: v=J['bufferViews'][i['bufferView']]; open(S+f"work/raw_{u[:4]}_{k}.{'png' if 'png' in i.get('mimeType','') else 'jpg'}",'wb').write(B[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']])
