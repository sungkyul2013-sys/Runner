# clay contact sheet of meshes in an npz (V [n,verts,3], quads) with bpy
import bpy,sys,numpy as np,math,time
a=sys.argv[sys.argv.index('--')+1:]; src,out,cols=a[0],a[1],int(a[2]); views=a[3].split(',') if len(a)>3 else ['front']
d=np.load(src); V=d['V']; Q=d['quads']
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=int(a[4]) if len(a)>4 else 24; sc.cycles.use_denoising=True; sc.view_settings.view_transform='AgX'
m=bpy.data.materials.new('clay'); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(.55,.45,.4,1); b.inputs['Roughness'].default_value=.45; b.inputs['Subsurface Weight'].default_value=.0
yaw={'front':0,'q':-35,'side':-88,'ql':35}
n=len(V); k=0; rows=0
for vi,v in enumerate(views):
    for i in range(n):
        me=bpy.data.meshes.new('h'); P=V[i].copy(); c=np.array([0,.29,.03]); P=P-c
        # y-up model -> z-up scene, facing -Y
        X=np.stack([P[:,0],-P[:,2],P[:,1]],1); r=math.radians(yaw[v]); R=np.array([[math.cos(r),-math.sin(r),0],[math.sin(r),math.cos(r),0],[0,0,1]]); X=X@R.T
        col=k%cols; row=k//cols; X=X+np.array([col*.27,0,-row*.34]); k+=1; rows=row+1
        me.from_pydata(X.tolist(),[],Q.tolist()); me.shade_smooth(); me.materials.append(m)
        o=bpy.data.objects.new('h',me); sc.collection.objects.link(o)
        s=o.modifiers.new('s','SUBSURF'); s.render_levels=1
W=cols*.27; H=rows*.34
cam=bpy.data.cameras.new('c'); cam.type='ORTHO'; cam.ortho_scale=max(W,H); co=bpy.data.objects.new('c',cam); co.location=((cols-1)*.27/2,-3,-(rows-1)*.34/2); co.rotation_euler=(math.pi/2,0,0); sc.collection.objects.link(co); sc.camera=co
def L(loc,e,s,col=(1,1,1)):
    l=bpy.data.lights.new('l','SUN'); l.energy=e; l.angle=s; l.color=col; o=bpy.data.objects.new('l',l); o.rotation_euler=loc; sc.collection.objects.link(o)
L((math.radians(55),0,math.radians(-40)),3.2,.3); L((math.radians(70),0,math.radians(75)),.8,.5,(.7,.8,1))
w=bpy.data.worlds.new('w'); w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.06,.065,.075,1); sc.world=w
sc.render.resolution_x=int(230*cols); sc.render.resolution_y=int(230*cols*H/W); sc.render.image_settings.file_format='JPEG'; sc.render.filepath=out
t=time.time(); bpy.ops.render.render(write_still=True); print('render',round(time.time()-t,1),'s',sc.render.resolution_x,sc.render.resolution_y)
