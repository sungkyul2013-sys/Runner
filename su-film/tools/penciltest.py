import bpy, sys, math, numpy as np; sys.path.insert(0,'/home/user/Runner/su-film/src'); import stage as T, props, sheet as Sh, scene2 as Q, finish as F
S='/tmp/claude-0/s/673020358756/scratchpad/'; sc=T.fresh(); o=props.pencil((0,0,0),lean=0,tilt=0,k=1.)
import mathutils; o.matrix_world=mathutils.Matrix.Rotation(math.radians(68),4,'Y')
for m in bpy.data.materials:
    for n in m.node_tree.nodes:
        if n.type=='BUMP': n.inputs['Distance'].default_value=.030
        if n.type=='BSDF_PRINCIPLED': n.inputs['Subsurface Radius'].default_value=(.2,.09,.045)
T.key(sc,(-6,-16,16),(8,0,4),7,7,5200,(1,.93,.82),120); T.key(sc,(26,8,12),(8,0,4),5,14,2600,(.75,.87,1),120)
Q.hdri(sc,'kloofendal_overcast',.35); cam=T.camera(sc,(9.,-34.,7.),(9.4,0,3.6),62,0); T.settings(sc,900,24,aspect=2.0,threads=2); T.shoot(sc,S+'work/exr/pt.exr'); F.save(F.finish(F.load(S+'work/exr/pt.exr'),exposure=0.,white=7),S+'renders/check/pencil.jpg')
