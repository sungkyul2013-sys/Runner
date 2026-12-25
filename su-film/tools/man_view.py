import sys, json, time, math, numpy as np, bpy; sys.path.insert(0,'/home/user/Runner/su-film/src')
from mathutils import Matrix; import stage as T, manview, inkman, paperworld as W
S='/tmp/claude-0/s/673020358756/scratchpad/'; a=json.loads(sys.argv[-1]); z=np.load(a['npz']); sc=T.fresh(); m=inkman.Man(S+'paths.json')
f=a.get('f',-1); views=a.get('yaw',[0,60,120,180,300]); w=1.35
fs=a.get('fs')
if fs: views=[a.get('yaw',45) if not isinstance(a.get('yaw',45),list) else 45]*len(fs)
for i,y in enumerate(views):
    if fs: f=fs[i]
    r=z['o'][f][0]; M=Matrix.Translation(((i-(len(views)-1)/2)*w,0,0))@Matrix.Rotation(math.radians(y),4,'Z')@Matrix.Translation((-r[0],r[2],0)); v=manview.View(m,M,sub=a.get('sub',1),fuzz=a.get('fuzz',0),power=a.get('power',.4)); v.set(z['X'][f],z['G'][f],z['o'][f])
me=bpy.data.meshes.new('f'); me.from_pydata([(-60,-60,0),(60,-60,0),(60,60,0),(-60,60,0)],[],[(0,1,2,3)]); fm,t,o=W.nodes('fl'); g=W.G(t); p=g.new('BsdfPrincipled',Roughness=.9); g.set(p,'Base Color',(.55,.54,.5,1)); t.links.new(p.outputs[0],o.inputs[0]); me.materials.append(fm); ob=bpy.data.objects.new('f',me); sc.collection.objects.link(ob)
T.sky(sc,top=(.35,.40,.48),low=(.75,.76,.78),strength=.8); T.sun(sc,-60,38,3.2,size=3); n=len(views); T.camera(sc,(0,-9.5,1.25),(0,0,.98),a.get('lens',36*9.5/(n*w+.1))); T.settings(sc,a.get('w',1100),a.get('spp',24),aspect=n*w/2.15); print('render',round(T.shoot(sc,a['out']),1))
