# sample adult Asian female identities and save meshes for a clay contact sheet
import sys; sys.path.insert(0,'/home/user/google/gnm')
import numpy as np, time
from gnm.shape import gnm_numpy, semantic_sampler as ss
raw,out=sys.argv[1:]
g=gnm_numpy.GNM.from_custom_file(raw+'/gnm_head.npz')
print('groups',list(g.vertex_group_names))
print('joints',list(g.joint_names)); t=g.template_vertex_positions; print('bbox',t.min(0),t.max(0)); print('joint pos',g.template_joint_positions)
s=ss.IdentitySampler(); print(s.explain_classes())
import inspect; print(inspect.signature(s.sample_identity))
np.random.seed(7)
ids=s.sample_identity(ss.Gender.FEMALE, ss.Ethnicity.ASIAN, num_samples=12)
ids=np.asarray(ids); print(ids.shape, np.abs(ids).max(1))
V=np.stack([g(identity=i) for i in ids])
np.savez(out,V=V,quads=g.quads,ids=ids)
