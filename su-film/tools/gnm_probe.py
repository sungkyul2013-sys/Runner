import sys; sys.path.insert(0,'/home/user/google/gnm')
import numpy as np
from gnm.shape import gnm_numpy
from gnm.prediction import gnm_loader
raw,S=sys.argv[1:]
g=gnm_numpy.GNM.from_custom_file(raw+'/gnm_head.npz'); gnm_loader.register_fitter_vertex_groups(g)
ids=np.load(S+'/assets/gnm/id_candidates.npz')['ids'][8]; V=g(identity=ids); Q=g.quads
G={n:g.vertex_groups[i] for i,n in enumerate(g.vertex_group_names)}
print('quad tiles',np.unique(g.quad_udim_tiles,return_counts=True))
for n in ('left_eye','eye_interiors','eye_exteriors','scleras','irises','pupils','corneas','sclera_exteriors','eyelid_shrinkwrap','eyelid_keepabove','eyelid_thickness','mouth_sock','eye_sockets','skin_exterior','upper_lip','lower_lip'):
    w=G[n]; k=w>.5; p=V[k]; print(f'{n:20s} n={k.sum():5d} w[{w.min():.2f},{w.max():.2f}]',p.min(0).round(4),p.max(0).round(4))
# eyeball geometry
for side in ('left_eye','right_eye'):
    for part in ('eye_interiors','eye_exteriors'):
        k=(G[side]>.5)&(G[part]>.5); p=V[k]; j=g(identity=ids,return_joints=True) if False else None
        c=p.mean(0); A=np.c_[2*p,np.ones(len(p))]; x=np.linalg.lstsq(A,(p**2).sum(1),rcond=None)[0]; r=np.sqrt(x[3]+(x[:3]**2).sum()); d=np.linalg.norm(p-x[:3],axis=1); print(side,part,len(p),'center',x[:3].round(4),'r',r.round(5),'d',d.min().round(5),d.max().round(5))
print('eye y extents skin opening:'); 
# boundary edges per component
from collections import Counter
E=Counter(); 
for q in Q:
    for a,b in zip(q,np.roll(q,-1)): E[(min(a,b),max(a,b))]+=1
bd=[e for e,c in E.items() if c==1]; vb=np.unique(bd); print('boundary verts',len(vb))
sk=G['skin']>.5; print('boundary on skin',(sk[vb]).sum(), V[vb[sk[vb]]].min(0).round(3),V[vb[sk[vb]]].max(0).round(3))
np.savez(S+'/assets/gnm/mother_base.npz',V=V,quads=Q,uv=g.quad_uvs_udim,tile=g.quad_udim_tiles,ids=ids,names=np.array(list(G)),groups=np.stack([G[n] for n in G]).astype(np.float32),mirror=g.mirror_indices,comp=np.array(list(g.mesh_component_names)))
