import bpy, sys, numpy as np
from mathutils import Vector
R='/tmp/claude-0/s/673020358756/scratchpad/assets/polyhaven/models/'
for k in sys.argv[sys.argv.index('--')+1:]:
    bpy.ops.wm.open_mainfile(filepath=f'{R}{k}/{k}.blend',load_ui=False)
    for o in bpy.data.objects:
        if o.type!='MESH': print('OBJ',k,o.name,o.type); continue
        b=np.array([o.matrix_world@Vector(c) for c in o.bound_box]); print('OBJ',k,o.name,'v',len(o.data.vertices),'lo',b.min(0).round(3).tolist(),'hi',b.max(0).round(3).tolist(),[m.name if m else None for m in o.data.materials])
