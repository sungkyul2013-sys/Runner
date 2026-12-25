import sys, os, json, math, numpy as np, bpy; sys.path.insert(0,'/home/user/Runner/su-film/src'); import body, stage as T, acts; from actor import mesh_obj, Z, nodes, G; from body import rot, ex, ey, ez
S='/tmp/claude-0/s/673020358756/scratchpad/'; P=json.load(open(S+'paths.json')); p=body.Person(P['body'],P['h2b'],P['actors']+'/son/base.npz'); w=p.w.argmax(0); hd=np.array(['right_hand' in p.names[j] for j in w]); print([n for n in p.names if 'right_hand' in n]); q=p.quads[hd[p.quads].any(1)]; print('hand quads',len(q))
R={}; R=acts.curl(R,'right',(20,24,28,30)); G_,o=p.fk(R,np.zeros(3)); V=p.verts(G_,o); ids=np.unique(q); inv=np.full(len(V),-1); inv[ids]=np.arange(len(ids)); v=V[ids]; c=v.mean(0); print('size',np.ptp(v,0).round(3))
sc=bpy.context.scene; bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
m,t,out=nodes('s'); g=G(t); d=g.new('BsdfPrincipled',Roughness=.5); g.set(d,'Base Color',(.55,.36,.26,1)); t.links.new(d.outputs[0],out.inputs[0]); o_=mesh_obj('hand',Z(v-c),inv[q],m); s=o_.modifiers.new('s','SUBSURF'); s.render_levels=2
for dx,rz in ((0,0),(.26,180)): 
    if dx: b=o_.copy(); b.location=(dx,0,0); b.rotation_euler=(0,0,math.radians(rz)); sc.collection.objects.link(b)
T.key(sc,(-.5,-.6,.7),(0,0,0),.3,.3,9.,(1,.95,.9)); T.key(sc,(.8,-.3,.2),(0,0,0),.6,.6,4.,(.8,.9,1)); w_=bpy.data.worlds.new('w'); sc.world=w_; w_.use_nodes=True; w_.node_tree.nodes['Background'].inputs[0].default_value=(.10,.11,.12,1)
cam=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); co.location=(.13,-.62,.10); co.rotation_euler=(math.radians(81),0,0); cam.lens=50; cam.clip_start=.01; sc.camera=co
sc.render.engine='CYCLES'; sc.cycles.samples=24; sc.cycles.use_denoising=True; sc.render.resolution_x,sc.render.resolution_y=1000,560; sc.render.threads_mode='FIXED'; sc.render.threads=2; sc.render.filepath=S+'renders/check/hand0.png'; bpy.ops.render.render(write_still=True)
