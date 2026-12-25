import bpy,sys,numpy as np,math
a=sys.argv[sys.argv.index('--')+1:]; d=np.load(a[0]); V=d['V']; Q=d['quads']; bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=12; sc.view_settings.view_transform='AgX'
m=bpy.data.materials.new('c'); m.use_nodes=True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.55,.45,.4,1)
k=0
for v in V:
    for yaw in (0,-40):
        X=np.stack([v[:,0],-v[:,2],v[:,1]],1); r=math.radians(yaw); X=X@np.array([[math.cos(r),-math.sin(r),0],[math.sin(r),math.cos(r),0],[0,0,1]]).T+np.array([k*1.0,0,0]); me=bpy.data.meshes.new('b'); me.from_pydata(X.tolist(),[],Q.tolist()); me.shade_smooth(); me.materials.append(m); o=bpy.data.objects.new('b',me); sc.collection.objects.link(o); k+=1
c=bpy.data.cameras.new('c'); c.type='ORTHO'; c.ortho_scale=k*1.0; co=bpy.data.objects.new('c',c); co.location=((k-1)*.5,-5,.88); co.rotation_euler=(math.pi/2,0,0); sc.collection.objects.link(co); sc.camera=co
for ro,e in (((.9,0,-.7),3.2),((1.2,0,1.3),.8)): l=bpy.data.lights.new('l','SUN'); l.energy=e; l.angle=.3; o=bpy.data.objects.new('l',l); o.rotation_euler=ro; sc.collection.objects.link(o)
w=bpy.data.worlds.new('w'); w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.06,.065,.075,1); sc.world=w; sc.render.resolution_x=1100; sc.render.resolution_y=int(1100*1.9/k); sc.render.image_settings.file_format='JPEG'; sc.render.filepath=a[1]; bpy.ops.render.render(write_still=True)
