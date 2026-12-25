import sys,numpy as np; sys.path.insert(0,'/home/user/Runner/su-film/src'); import face_design as fd
S='/tmp/claude-0/s/673020358756/scratchpad'; z=np.load(S+'/assets/gnm/raw/gnm_head.npz',allow_pickle=True); d={k:z[k] for k in ('template_vertex_positions','vertex_identity_basis','vertex_groups','vertex_group_names','quads')}
D=np.load(S+'/assets/gnm/design2.npz'); t=list(D['tag']); X={k:D['ids'][t.index(k)].astype(np.float64) for k in ('mean_f','mean_m','f5','m5')}
mom=X['f5']; young=dict(face_l=.965,nose_l=.965,eye_h=1.03,jaw=.985,chin=.97,neck=.97,neck_lo=.95,brow_eye=1.03,lip_up=1.03)
son,rep=fd.design(d,.62*X['m5']+.38*(X['mean_m']*.6+X['mean_f']*.4+(mom-X['mean_f'])),young); print({k:tuple(float(x) for x in v) for k,v in rep.items()})
b=dict(np.load(S+'/assets/gnm/mother_base.npz')); np.savez_compressed(S+'/assets/gnm/canon_base.npz',**b)
for nm,x in (('mother',mom),('son',son)):
    V=d['template_vertex_positions']+np.tensordot(x,d['vertex_identity_basis'],1); b['V']=V.astype(np.float32); b['ids']=x.astype(np.float32); np.savez_compressed(f'{S}/actors/{nm}/base.npz' if __import__('os').makedirs(f'{S}/actors/{nm}',exist_ok=True) is None else '',**b); np.savez_compressed(f'/home/user/Runner/su-film/actors/{nm}_identity.npz',identity=x.astype(np.float32))
