import bpy,sys,collections,time
src,out=sys.argv[-2:]; t=time.time(); bpy.ops.wm.open_mainfile(filepath=src,load_ui=False,use_scripts=False); sc=bpy.context.scene
tri=collections.Counter(); 
for o in sc.objects:
    if o.type=='MESH': tri[o.name]=len(o.data.loops)-2*len(o.data.polygons)
print('top meshes',[(n,k,[c.name for c in bpy.data.objects[n].users_collection]) for n,k in tri.most_common(25)])
print('images',sorted([(i.size[0]*i.size[1]//10**6,i.name) for i in bpy.data.images],reverse=True)[:25])
print('particles',[(o.name,[m.type for m in o.modifiers]) for o in sc.objects if any(m.type in('PARTICLE_SYSTEM','NODES') for m in o.modifiers)][:20])
drop=set()
for c in ('OutDoor','Tree','Sofa','Library'):
    if c in bpy.data.collections: drop|={o.name for o in bpy.data.collections[c].all_objects if o}
drop|={o.name for o in sc.objects if o.type=='LIGHT' and o.name!='Point Porada Lamp'}
for n in drop: bpy.data.objects.remove(bpy.data.objects[n],do_unlink=True)
for i in bpy.data.images:
    if i.size[0]>2048 or i.size[1]>2048: k=2048/max(i.size); i.scale(max(1,int(i.size[0]*k)),max(1,int(i.size[1]*k)))
for _ in range(4): bpy.data.orphans_purge(do_local_ids=True,do_linked_ids=True,do_recursive=True)
for i in bpy.data.images:
    if i.users and i.size[0]>0 and not i.packed_file:
        try: i.pack()
        except Exception as e: print('pack',i.name,e)
print('left',len(sc.objects),'tris',sum(len(o.data.loops)-2*len(o.data.polygons) for o in sc.objects if o.type=='MESH')); bpy.ops.wm.save_as_mainfile(filepath=out,compress=False); print('saved',round(time.time()-t,1))
