import bpy, sys, math, numpy as np; sys.path.insert(0,'/home/user/Runner/su-film/src'); import stage as T; from actor import nodes, G
S='/tmp/claude-0/s/673020358756/scratchpad/'; P=S+'assets/hbm/x/human-base-meshes-bundle-v1.4.1/human_base_meshes_bundle.blend'
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
with bpy.data.libraries.load(P) as (a,b): n=[k for k in a.objects if 'hand' in k.lower()]; print(n); b.objects=['Hand  - Realistic']
L=[o for o in b.objects if o]; print([(o.name,len(o.data.vertices),[(m.type,getattr(m,'total_levels',None),getattr(m,'render_levels',None)) for m in o.modifiers],[a.name for a in o.data.attributes]) for o in L])
o=L[0]; sc.collection.objects.link(o); o.matrix_world.identity(); m,t,out=nodes('s'); g=G(t); d=g.new('BsdfPrincipled',Roughness=.45); g.set(d,'Base Color',(.50,.33,.24,1)); t.links.new(d.outputs[0],out.inputs[0]); o.data.materials.clear(); o.data.materials.append(m)
for q in o.modifiers: 
    if q.type=='MULTIRES': q.render_levels=q.total_levels; q.levels=q.total_levels
bpy.context.view_layer.update(); e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me=e.to_mesh(); V=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',V); V=V.reshape(-1,3); c=(V.min(0)+V.max(0))/2; print('eval verts',len(V),'min',V.min(0).round(3),'max',V.max(0).round(3)); np.save(S+'work/hbmhand_eval.npy',V); o.location=(-c[0]-.13,-c[1],-c[2]); b=o.copy(); sc.collection.objects.link(b); b.rotation_euler=(0,0,math.pi); b.location=(c[0]+.13,c[1],-c[2])
T.key(sc,(-.5,-.6,.7),(0,0,0),.12,.12,6.,(1,.95,.9)); T.key(sc,(.8,-.3,.2),(0,0,0),.5,.5,2.,(.8,.9,1)); w_=bpy.data.worlds.new('w'); sc.world=w_; w_.use_nodes=True; w_.node_tree.nodes['Background'].inputs[0].default_value=(.06,.07,.08,1)
cam=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); co.location=(0,-.80,.10); co.rotation_euler=(math.radians(83),0,0); cam.lens=50; cam.clip_start=.01; sc.camera=co
sc.render.engine='CYCLES'; sc.cycles.samples=20; sc.cycles.use_denoising=True; sc.render.resolution_x,sc.render.resolution_y=1100,620; sc.render.threads_mode='FIXED'; sc.render.threads=2; sc.render.filepath=S+'renders/check/hand1.png'; bpy.ops.render.render(write_still=True)
