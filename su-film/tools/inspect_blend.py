import bpy,sys,re,collections
p=sys.argv[-1]; bpy.ops.wm.open_mainfile(filepath=p,load_ui=False,use_scripts=False)
D=bpy.data; sc=bpy.context.scene; r=sc.render
print('FILE',p.split('/')[-1],'engine',r.engine,r.resolution_x,r.resolution_y,'objects',len(D.objects),'images',len(D.images),'missing',sum(1 for i in D.images if i.source=='FILE' and not i.packed_file and not i.has_data and i.size[0]==0))
print('cameras',[(o.name,round(o.data.lens),[round(v,2) for v in o.matrix_world.translation]) for o in D.objects if o.type=='CAMERA'][:8])
print('lights',collections.Counter(o.data.type for o in D.objects if o.type=='LIGHT'),'collections',[c.name for c in D.collections][:26])
k=re.compile('frig|refrig|fridge|kitchen|table|door|window|chair|lamp|cup|mug|book|paper|hand|arm|shoe|umbrella|curtain|desk|clock',re.I)
print('props',[o.name for o in D.objects if k.search(o.name)][:60])
print('tris',sum(len(o.data.polygons) for o in D.objects if o.type=='MESH'))
if D.actions or len(D.objects)<60: print('all',[(o.name,o.type) for o in D.objects][:60])
