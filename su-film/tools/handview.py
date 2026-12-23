"""handview.py uid out.jpg   six sides of a scan, with axes, and its mesh saved as npz"""
import sys, math, numpy as np, bpy
from mathutils import Matrix, Vector
S='/tmp/claude-0/s/673020358756/scratchpad/'; u,out=sys.argv[1],sys.argv[2]
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; bpy.ops.import_scene.gltf(filepath=S+f'assets/objaverse/{u}.glb'); V,F,U,n=[],[],[],0
for o in [o for o in bpy.data.objects if o.type=='MESH']:
    me=o.data; v=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',v); w=np.array(o.matrix_world); v=v.reshape(-1,3)@w[:3,:3].T+w[:3,3]; me.calc_loop_triangles(); t=np.empty(len(me.loop_triangles)*3,int); me.loop_triangles.foreach_get('vertices',t); l=np.empty(len(me.loop_triangles)*3,int); me.loop_triangles.foreach_get('loops',l); uv=np.zeros(len(me.loops)*2)
    if me.uv_layers: me.uv_layers[0].data.foreach_get('uv',uv)
    V.append(v); F.append(t.reshape(-1,3)+n); U.append(uv.reshape(-1,2)[l].reshape(-1,3,2)); n+=len(v); print(o.name,len(v),len(t)//3,[ (m.name,[x.image.name for x in m.node_tree.nodes if x.type=='TEX_IMAGE' and x.image]) for m in me.materials])
V,F,U=np.concatenate(V),np.concatenate(F),np.concatenate(U); a,b=V.min(0),V.max(0); print('box',a.round(3),b.round(3)); np.savez(S+f'work/hand_{u[:6]}.npz',V=V,F=F,U=U)
c=(a+b)/2; s=1.8/(b-a).max(); objs=[o for o in bpy.data.objects if o.parent is None]; T0=Matrix.Scale(s,4)@Matrix.Translation(-Vector(c)); base={o:o.matrix_world.copy() for o in objs}
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.5,.52,.55,1); l=bpy.data.lights.new('s','SUN'); l.energy=3; lo=bpy.data.objects.new('s',l); sc.collection.objects.link(lo); lo.rotation_euler=(math.radians(50),math.radians(-30),0)
cam=bpy.data.cameras.new('c'); cam.type='ORTHO'; cam.ortho_scale=2.; co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); sc.camera=co; sc.render.engine='CYCLES'; sc.cycles.samples=6; sc.cycles.use_denoising=True; sc.cycles.max_bounces=2; sc.render.resolution_x=sc.render.resolution_y=300; sc.render.threads_mode='FIXED'; sc.render.threads=2; import cv2
for o in objs: o.matrix_world=T0@base[o]
I=[]
for k,(d,up,name) in enumerate([((0,-1,0),(0,0,1),'from -y (x right, z up)'),((0,1,0),(0,0,1),'from +y (x left, z up)'),((1,0,0),(0,0,1),'from +x (y right, z up)'),((-1,0,0),(0,0,1),'from -x (y left, z up)'),((0,0,1),(0,1,0),'from +z (x right, y up)'),((0,0,-1),(0,1,0),'from -z (x left, y up)')]):
    d=Vector(d); z=d; x=Vector(up).cross(z).normalized(); y=z.cross(x); co.matrix_world=Matrix(((x.x,y.x,z.x,d.x*20),(x.y,y.y,z.y,d.y*20),(x.z,y.z,z.z,d.z*20),(0,0,0,1))); sc.render.filepath=S+f'work/hv{u[:4]}{k}.png'; bpy.ops.render.render(write_still=True); q=cv2.imread(S+f'work/hv{u[:4]}{k}.png'); cv2.putText(q,name,(8,20),0,.55,(0,0,255),2); I.append(q)
cv2.imwrite(out,np.vstack([np.hstack(I[:3]),np.hstack(I[3:])]))
