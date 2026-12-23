"""tips.py uid out.jpg [az,el ...]   find fingertips of a scanned hand (geodesic extremes from the wrist), mark them, save a clean mesh in millimetres"""
import sys, math, numpy as np, bpy, cv2
from mathutils import Matrix, Vector
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra, connected_components
S='/tmp/claude-0/s/673020358756/scratchpad/'; u,out=sys.argv[1:3]; views=[tuple(map(float,v.split(','))) for v in sys.argv[3:]]
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; bpy.ops.import_scene.gltf(filepath=S+f'assets/objaverse/{u}.glb'); P,F,b=[],[],0
for o in [o for o in bpy.data.objects if o.type=='MESH']:
    me=o.data; v=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',v); w=np.array(o.matrix_world); P.append(v.reshape(-1,3)@w[:3,:3].T+w[:3,3]); me.calc_loop_triangles(); t=np.empty(len(me.loop_triangles)*3,np.int64); me.loop_triangles.foreach_get('vertices',t); F.append(t.reshape(-1,3)+b); b+=len(v)//3
P,F=np.concatenate(P),np.concatenate(F); q=np.round(P/np.ptp(P,axis=0).max()*2e5).astype(np.int64); _,i,inv=np.unique(q,axis=0,return_index=True,return_inverse=True); P=P[i]; F=inv.ravel()[F]; F=F[(F[:,0]!=F[:,1])&(F[:,1]!=F[:,2])&(F[:,0]!=F[:,2])]
E=np.unique(np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1),axis=0); L=np.linalg.norm(P[E[:,0]]-P[E[:,1]],axis=1); A=coo_matrix((np.r_[L,L],(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),(len(P),)*2).tocsr(); nc,lab=connected_components(A,directed=False); big=np.bincount(lab).argmax(); keep=lab==big; print('verts',len(P),'faces',len(F),'parts',nc,'main',int(keep.sum()))
r0=np.nonzero(keep)[0]; far=lambda s: dijkstra(A,indices=s,directed=False)
c=P[keep].mean(0); d=far(r0[np.argmax(np.linalg.norm(P[r0]-c,axis=1))]); d[~np.isfinite(d)]=-1; a=int(np.argmax(d)); tips=[a]; D=far(a); 
for k in range(6): D[~np.isfinite(D)]=-1; n=int(np.argmax(D)); tips.append(n); D=np.minimum(D,np.where(np.isfinite(e:=far(n)),e,-1))
np.set_printoptions(precision=3,suppress=True); print('extremes',P[tips]); size=np.ptp(P,axis=0); print('size',size)
np.savez(S+f'work/hand_{u[:4]}.npz',V=P,F=F,tips=np.array(tips))
me=bpy.data.meshes.new('h'); me.from_pydata(P.tolist(),[],F.tolist()); me.polygons.foreach_set('use_smooth',np.ones(len(F),bool))
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
o=bpy.data.objects.new('h',me); sc.collection.objects.link(o); m=bpy.data.materials.new('m'); m.use_nodes=True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.5,.45,.42,1); me.materials.append(m); s=size.max(); cols=[(1,0,0),(0,.8,0),(0,.2,1),(1,.8,0),(1,0,1),(0,.9,.9),(1,1,1)]
for k,t in enumerate(tips): bpy.ops.mesh.primitive_uv_sphere_add(radius=s*.02,location=P[t]); b=bpy.context.object; mm=bpy.data.materials.new(f'c{k}'); mm.use_nodes=True; pp=mm.node_tree.nodes['Principled BSDF']; pp.inputs['Emission Color'].default_value=(*cols[k],1); pp.inputs['Emission Strength'].default_value=1.; pp.inputs['Base Color'].default_value=(0,0,0,1); b.data.materials.append(mm)
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.35,.36,.38,1); l=bpy.data.lights.new('s','SUN'); l.energy=2.6; lo=bpy.data.objects.new('s',l); sc.collection.objects.link(lo); cam=bpy.data.cameras.new('c'); cam.type='ORTHO'; cam.ortho_scale=s*1.25; co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); sc.camera=co; sc.render.engine='CYCLES'; sc.cycles.samples=8; sc.cycles.use_denoising=True; sc.cycles.max_bounces=2; sc.render.resolution_x=sc.render.resolution_y=360; sc.render.threads_mode='FIXED'; sc.render.threads=1; I=[]; cc=Vector((P.min(0)+P.max(0))/2)
for az,el in views:
    a_,e=math.radians(az),math.radians(el); d_=Vector((math.cos(a_)*math.cos(e),math.sin(a_)*math.cos(e),math.sin(e))); q=d_.to_track_quat('Z','Y').to_matrix().to_4x4(); co.matrix_world=Matrix.Translation(cc+d_*s*4)@q; lo.matrix_world=q@Matrix.Rotation(.7,4,'Y')@Matrix.Rotation(-.5,4,'X'); sc.render.filepath=S+'work/tips.png'; bpy.ops.render.render(write_still=True); im=cv2.imread(S+'work/tips.png'); cv2.putText(im,f'az{az:.0f} el{el:.0f}',(6,20),0,.6,(0,0,255),2); I.append(im)
cv2.imwrite(out,np.hstack(I))
