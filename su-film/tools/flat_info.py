import bpy,sys,numpy as np
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=sys.argv[-1],load_ui=False,use_scripts=False); sc=bpy.context.scene
def bb(o): c=[o.matrix_world@Vector(b) for b in o.bound_box]; a=np.array([list(v) for v in c]); return a.min(0).round(2),a.max(0).round(2)
for o in sc.objects:
    n=o.name.lower()
    if o.type in('LIGHT','CAMERA'): print(o.type,repr(o.name),np.array(o.location).round(2),(o.data.type,round(o.data.energy,2),tuple(round(c,2) for c in o.data.color)) if o.type=='LIGHT' else (round(o.data.lens),),'hide' if o.hide_render else '')
    elif any(k in n for k in('table','chair','window','glass','door','fridge','sink','tap','wall','floor','ceil','lamp','vase','pot','clock')) and o.type in('MESH','EMPTY','CURVE'):
        a,b=bb(o)
        if (b-a).max()>.12: print(repr(o.name),a,b,'hide' if o.hide_render else '', o.instance_type if o.instance_type!='NONE' else '')
print('world',sc.world.name if sc.world else None,'objects',len(sc.objects))
for c in bpy.data.collections: print('COL',repr(c.name),len(c.all_objects),'hide' if c.hide_render else '')
