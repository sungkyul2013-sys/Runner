import bpy, numpy as np
P='/tmp/claude-0/s/673020358756/scratchpad/assets/hbm/x/human-base-meshes-bundle-v1.4.1/human_base_meshes_bundle.blend'
with bpy.data.libraries.load(P) as (a,b): names=[n for n in a.objects]; b.objects=[n for n in names if any(k in n.lower() for k in ('hand','body_male_realistic','body_male_real','head_anim','head_sculpt','foot'))]
print(names)
for o in b.objects:
    if o is None or o.type!='MESH': print(o); continue
    V=np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co',V); V=V.reshape(-1,3); print(o.name,len(V),len(o.data.polygons),'size',np.ptp(V,0).round(3),'mods',[(m.type,m.name) for m in o.modifiers],'uv',[u.name for u in o.data.uv_layers],'vg',len(o.vertex_groups),'mat',[m.name for m in o.data.materials if m],'multires',[(m.total_levels) for m in o.modifiers if m.type=='MULTIRES'], 'attrs',[a.name for a in o.data.attributes][:12])
