"""polycheck.py out.jpg id...   sizes of Poly Haven props and a quick look at each"""
import sys, os, math, numpy as np, bpy, cv2
from mathutils import Matrix, Vector
S='/tmp/claude-0/s/673020358756/scratchpad/'; bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; cols=6
for i,k in enumerate(sys.argv[2:]):
    P=f'{S}assets/polyhaven/models/{k}/{k}.blend'
    with bpy.data.libraries.load(P) as (a,b): b.objects=list(a.objects)
    M=[o for o in b.objects if o and o.type=='MESH']
    for o in b.objects:
        if o: sc.collection.objects.link(o)
    bpy.context.view_layer.update(); Q=np.concatenate([np.array([o.matrix_world@Vector(c) for c in o.bound_box]) for o in M]); lo,hi=Q.min(0),Q.max(0); print(k,[ (o.name,len(o.data.vertices)) for o in M][:7],'size',(hi-lo).round(2),flush=True); s=1.7/max(hi-lo); T=Matrix.Translation(((i%cols)*2.,0,-(i//cols)*2.))@Matrix.Scale(s,4)@Matrix.Translation(-Vector((lo+hi)/2))
    for o in b.objects:
        if o and o.parent is None: o.matrix_world=T@o.matrix_world
n=len(sys.argv)-2; rows=(n+cols-1)//cols; w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.6,.62,.65,1); l=bpy.data.lights.new('s','SUN'); l.energy=3; lo=bpy.data.objects.new('s',l); sc.collection.objects.link(lo); lo.rotation_euler=(.8,-.5,0); c=bpy.data.cameras.new('c'); c.type='ORTHO'; c.ortho_scale=cols*2.; co=bpy.data.objects.new('c',c); sc.collection.objects.link(co); co.location=(cols-1,-20,-(rows-1)+3.); co.rotation_euler=(math.radians(82),0,0); sc.camera=co; sc.render.engine='CYCLES'; sc.cycles.samples=6; sc.cycles.use_denoising=True; sc.cycles.max_bounces=2; sc.render.resolution_x=1200; sc.render.resolution_y=int(200*rows*1.0); sc.render.threads_mode='FIXED'; sc.render.threads=1; sc.render.filepath=S+'work/pc.png'; bpy.ops.render.render(write_still=True); cv2.imwrite(sys.argv[1],cv2.imread(S+'work/pc.png'))
