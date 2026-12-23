"""handclose.py uid out.jpg az el roll [size]   one scan as skin in raking light, orthographic, white-balanced: is it good enough for a close-up?"""
import sys, math, numpy as np, bpy
from mathutils import Matrix, Vector
S='/tmp/claude-0/s/673020358756/scratchpad/'; u,out,az,el,roll=sys.argv[1],sys.argv[2],*map(float,sys.argv[3:6]); W=int(sys.argv[6]) if len(sys.argv)>6 else 640
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; bpy.ops.import_scene.gltf(filepath=S+f'assets/objaverse/{u}.glb'); M=[o for o in bpy.data.objects if o.type=='MESH']; P=[]
for o in M: v=np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co',v); w=np.array(o.matrix_world); P.append(v.reshape(-1,3)@w[:3,:3].T+w[:3,3])
P=np.concatenate(P); a,b=P.min(0),P.max(0); c=(a+b)/2; s=2./np.linalg.norm(b-a); T=Matrix.Scale(s,4)@Matrix.Translation(-Vector(c)); print('verts',len(P),'objs',len(M),'box',(b-a).round(2))
m=bpy.data.materials.new('sk'); m.use_nodes=True; p=m.node_tree.nodes['Principled BSDF']; p.inputs['Base Color'].default_value=(.46,.27,.19,1); p.inputs['Roughness'].default_value=.46; p.inputs['Subsurface Weight'].default_value=.6; p.inputs['Subsurface Radius'].default_value=(.02,.008,.004)
for o in [o for o in bpy.data.objects if o.parent is None]: o.matrix_world=T@o.matrix_world
for o in M:
    if not any(x.type=='TEX_IMAGE' for mm in o.data.materials if mm for x in mm.node_tree.nodes): o.data.materials.clear(); o.data.materials.append(m)
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.25,.27,.31,1)
A,E=math.radians(az),math.radians(el); d=Vector((math.cos(A)*math.cos(E),math.sin(A)*math.cos(E),math.sin(E))); q=d.to_track_quat('Z','Y')
l=bpy.data.lights.new('s','SUN'); l.energy=3.5; l.angle=.05; lo=bpy.data.objects.new('s',l); sc.collection.objects.link(lo); lo.rotation_euler=(q.to_matrix().to_4x4()@Matrix.Rotation(math.radians(58),4,'Y')@Matrix.Rotation(math.radians(-25),4,'X')).to_euler()
cam=bpy.data.cameras.new('c'); cam.type='ORTHO'; cam.ortho_scale=1.75; co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); co.matrix_world=Matrix.Translation(d*10)@q.to_matrix().to_4x4()@Matrix.Rotation(math.radians(roll),4,'Z'); sc.camera=co
sc.render.engine='CYCLES'; sc.cycles.samples=24; sc.cycles.use_denoising=True; sc.cycles.max_bounces=4; sc.render.resolution_x=sc.render.resolution_y=W; sc.render.threads_mode='FIXED'; sc.render.threads=2; sc.render.image_settings.file_format='JPEG'; sc.render.filepath=out; bpy.ops.render.render(write_still=True)
