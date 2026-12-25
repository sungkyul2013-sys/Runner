import bpy, math, time, sys
out=sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; sc.render.engine='CYCLES'; c=sc.cycles
c.device='CPU'; c.use_adaptive_sampling=True; c.adaptive_threshold=0.03
c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'
c.max_bounces=6; c.diffuse_bounces=3; c.glossy_bounces=3
sc.render.resolution_x,sc.render.resolution_y=1920,804
sc.view_settings.view_transform='AgX'
def mat(n,col,rough=.5,bump=0,scale=20):
    m=bpy.data.materials.new(n); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value=rough; b.inputs['Base Color'].default_value=(*col,1)
    if bump:
        t=nt.nodes.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=scale; t.inputs['Detail'].default_value=8
        bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=bump
        nt.links.new(t.outputs[0],bp.inputs['Height']); nt.links.new(bp.outputs[0],b.inputs['Normal'])
    return m
def box(n,loc,size,m):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.name=n; o.scale=size; o.data.materials.append(m)
    bv=o.modifiers.new('b','BEVEL'); bv.width=.003; bv.segments=3; return o
wall=mat('wall',(.62,.58,.52),.9,.15,60); wood=mat('wood',(.22,.11,.05),.4,.2,30); paper=mat('paper',(.86,.82,.72),.85,.1,200)
box('floor',(0,0,-.75),(4,4,.05),wood); box('back',(0,2,.6),(4,.05,2.7),wall); box('left',(-2,-.9,.6),(.05,2.0,2.7),wall)
box('left2',(-2,1.6,.6),(.05,.9,2.7),wall); box('left3',(-2,.6,-.4),(.05,1.2,.7),wall); box('ceil',(0,0,1.95),(4,4,.05),wall)
box('desk',(0,.9,-.02),(1.5,.7,.04),wood)
for i in range(24): 
    o=box(f'p{i}',(.05+.004*math.sin(i*3),.8+.004*math.cos(i*5),.004+i*.0012),(.297,.21,.001),paper); o.rotation_euler[2]=.03*math.sin(i*7)
bpy.ops.mesh.primitive_cylinder_add(radius=.0036,depth=.17,location=(.1,.78,.036),rotation=(math.pi/2,0,.8)); bpy.context.object.data.materials.append(mat('pencil',(.6,.12,.03),.25))
l=bpy.data.lights.new('sun','SUN'); l.energy=5; l.angle=.02; l.color=(1,.8,.58); o=bpy.data.objects.new('sun',l); o.rotation_euler=(math.radians(62),0,math.radians(-78)); sc.collection.objects.link(o)
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.45,.6,.9,1); w.node_tree.nodes['Background'].inputs[1].default_value=1.2
cam=bpy.data.cameras.new('c'); cam.lens=50; cam.dof.use_dof=True; cam.dof.focus_distance=.8; cam.dof.aperture_fstop=2; co=bpy.data.objects.new('c',cam); co.location=(.35,.1,.38); sc.collection.objects.link(co); sc.camera=co
t=bpy.data.objects.new('t',None); t.location=(.05,.82,.02); sc.collection.objects.link(t); k=co.constraints.new('TRACK_TO'); k.target=t; k.track_axis='TRACK_NEGATIVE_Z'; k.up_axis='UP_Y'
for spp in (32,96):
    c.samples=spp; sc.render.filepath=f'{out}/bench_{spp}.png'; a=time.time(); bpy.ops.render.render(write_still=True); print(f'RESULT spp={spp} {time.time()-a:.1f}s',flush=True)
