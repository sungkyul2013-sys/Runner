# clay preview: garment on the posed person (body shown only where uncovered: head, neck, hands)
import bpy,sys,os,json,numpy as np,math
sys.path.insert(0,'/home/user/Runner/su-film/src'); import body as bd, poses
a=json.loads(sys.argv[sys.argv.index('--')+1]); A=a['actor']; bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=a.get('spp',12); sc.view_settings.view_transform='AgX'
Z=lambda p: np.stack([p[...,0],-p[...,2],p[...,1]],-1); P=bd.Person(A['body'],A['h2b'],A['base'],np.load(A['shape'])); d=np.load(a['wear']); R=poses.POSES[str(d['pose'])](P); G,o=P.fk(R); V=P.verts(G,o)
def mat(n,c,r=.5): m=bpy.data.materials.new(n); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*c,1); b.inputs['Roughness'].default_value=r; return m
def obj(n,V,q,m,sub=1):
    me=bpy.data.meshes.new(n); me.from_pydata(Z(V).tolist(),[],q.tolist()); me.shade_smooth(); me.materials.append(m); ob=bpy.data.objects.new(n,me); sc.collection.objects.link(ob); s=ob.modifiers.new('s','SUBSURF'); s.render_levels=s.levels=sub; return ob
vis=(P.isHead&(P.V[:,1]>P.J[P.j('neck')][1]-.045))|(P.g['left_hand']>.5)|(P.g['right_hand']>.5)|(P.w[[P.j('left_hand'),P.j('right_hand')]].sum(0)>.4); obj('b',V,P.quads[vis[P.quads].all(1)],mat('skin',(.55,.42,.36)),1); obj('g',d['V'],d['quads'],mat('knit',(.42,.40,.36),.8),2)
t=a.get('target',[0,1.32,.1]); c=bpy.data.cameras.new('c'); c.lens=50; co=bpy.data.objects.new('c',c); y=math.radians(a.get('yaw',-25)); D=a.get('dist',2.0); from mathutils import Vector
co.location=(t[0]+D*math.sin(y),-t[2]-D*math.cos(y),t[1]+a.get('up',.1)); co.rotation_euler=(Vector((t[0],-t[2],t[1]))-co.location).to_track_quat('-Z','Y').to_euler(); sc.collection.objects.link(co); sc.camera=co
for ro,e in (((.9,0,-.8),3.4),((1.2,0,1.3),.7)): l=bpy.data.lights.new('l','SUN'); l.energy=e; l.angle=.2; ob=bpy.data.objects.new('l',l); ob.rotation_euler=ro; sc.collection.objects.link(ob)
w=bpy.data.worlds.new('w'); w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.06,.065,.075,1); sc.world=w; sc.render.resolution_x,sc.render.resolution_y=a.get('res',[700,700]); sc.render.image_settings.file_format='JPEG'; sc.render.filepath=a['out']; bpy.ops.render.render(write_still=True)
