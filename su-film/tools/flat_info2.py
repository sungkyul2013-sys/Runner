import bpy,sys,numpy as np
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=sys.argv[-1],load_ui=False,use_scripts=False); sc=bpy.context.scene; dg=bpy.context.evaluated_depsgraph_get()
for c in ('Dinner','Chair','Kitchen','Spot','Lamp'):
    print('##',c)
    for o in bpy.data.collections[c].all_objects:
        if o.type!='MESH' and o.type!='EMPTY': continue
        cs=np.array([list(o.matrix_world@Vector(b)) for b in o.bound_box]); a,b=cs.min(0).round(2),cs.max(0).round(2)
        if (b-a).max()>.25 or o.type=='EMPTY': print(repr(o.name),o.type,a,b,'loc',np.array(o.matrix_world.translation).round(2),(o.instance_collection.name if o.instance_collection else ''),[m.name for m in o.data.materials][:3] if o.type=='MESH' else '')
for n in ('Door Entrance','Door Double','Fridge'): o=bpy.data.objects[n]; print(n,o.type,np.array(o.matrix_world.translation).round(2),[ (k.name,np.array(k.matrix_world.translation).round(2)) for k in o.children][:6], np.array([list(o.matrix_world@Vector(b)) for b in o.bound_box]).round(2).tolist()[::6])
