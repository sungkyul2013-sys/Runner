import bpy,sys,time
src,out=sys.argv[-2:]; t0=time.time()
bpy.ops.wm.open_mainfile(filepath=src,load_ui=False,use_scripts=False)
sc=bpy.context.scene; r=sc.render; c=sc.cycles
r.engine='CYCLES'; c.device='CPU'; c.samples=16; c.use_adaptive_sampling=True; c.adaptive_threshold=.1
c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.max_bounces=6; r.use_persistent_data=True
r.resolution_x,r.resolution_y,r.resolution_percentage=720,302,100; r.use_compositing=False; r.use_sequencer=False
r.image_settings.file_format='JPEG'; r.image_settings.quality=90
print(f'LOADED {time.time()-t0:.0f}s',flush=True)
for n in ('Cam Kitchen','Cam Kitchen Table','Cam Living','Cam Sofa Side','Cam Table Details '):
    o=bpy.data.objects.get(n)
    if not o: print('MISSING',n,flush=True); continue
    sc.camera=o; a=time.time(); r.filepath=f"{out}/{n.strip().replace(' ','_')}.jpg"; bpy.ops.render.render(write_still=True); print(f'RENDERED {n} {time.time()-a:.0f}s',flush=True)
