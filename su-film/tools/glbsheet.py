"""glbsheet.py out.png cols uid...   quick turntable sheet of downloaded scans (front + back)"""
import sys, os, math, numpy as np, bpy
from mathutils import Matrix, Vector
S='/tmp/claude-0/s/673020358756/scratchpad/'; out=sys.argv[1]; cols=int(sys.argv[2]); L=sys.argv[3:]
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
for i,u in enumerate(L):
    before=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=S+f'assets/objaverse/{u}.glb'); new=[o for o in bpy.data.objects if o not in before]
    M=[o for o in new if o.type=='MESH']; P=[]
    for o in M:
        v=np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co',v); v=v.reshape(-1,3); w=np.array(o.matrix_world); P.append(v@w[:3,:3].T+w[:3,3])
    P=np.concatenate(P); a,b=P.min(0),P.max(0); s=1.7/max(b-a); c=(a+b)/2
    tex=[(im.name[:20],tuple(im.size)) for im in bpy.data.images if im.users]
    print(u[:8],'verts',len(P),'faces',sum(len(o.data.polygons) for o in M),'size',(b-a).round(3),'tex',tex[-3:],flush=True)
    for im in list(bpy.data.images): im.name='used'
    x,y=(i%cols)*2.0,-(i//cols)*2.0; T=Matrix.Translation((x,0,y))@Matrix.Scale(s,4)@Matrix.Translation(-Vector(c))
    for o in new:
        if o.parent is None: o.matrix_world=T@o.matrix_world
rows=(len(L)+cols-1)//cols
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.5,.52,.55,1)
l=bpy.data.lights.new('s','SUN'); l.energy=3; lo=bpy.data.objects.new('s',l); sc.collection.objects.link(lo); lo.rotation_euler=(math.radians(50),math.radians(-30),0)
cam=bpy.data.cameras.new('c'); cam.type='ORTHO'; cam.ortho_scale=2.0*max(cols,rows*1.0); co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); co.location=((cols-1),-30,-(rows-1)); co.rotation_euler=(math.radians(90),0,0); sc.camera=co
sc.render.engine='CYCLES'; sc.cycles.samples=8; sc.cycles.use_denoising=True; sc.cycles.max_bounces=2; W=300*cols; sc.render.resolution_x,sc.render.resolution_y=W,300*rows; sc.render.threads_mode='FIXED'; sc.render.threads=2; sc.render.filepath=out; bpy.ops.render.render(write_still=True)
