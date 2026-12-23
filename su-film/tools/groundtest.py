"""A square metre and a half of crater wall, to judge the earth on its own. groundtest.py -- '{"wall":..}' out.jpg"""
import sys, json, time, math, numpy as np, bpy
sys.path.insert(0,'/home/user/Runner/su-film/src'); import earth as E, stage as T, scene2, scene3 as Z3, finish as F
from mathutils import Matrix, Vector
S='/tmp/claude-0/s/673020358756/scratchpad/'; c=json.loads(sys.argv[sys.argv.index('--')+1]); out=sys.argv[-1]; t0=time.time(); L=lambda *a: print(*a, round(time.time()-t0,1),'s',flush=True)
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; st=c.get('step',.003); a=rad=math.radians(c.get('slope',46)); u,v=np.meshgrid(np.arange(-1.15,1.15,st),np.arange(-.75,.95,st)); sh=u.shape
# a wall that leans back, a trodden floor in front of it
s=v; k=.12; y=np.where(s>0,np.cos(a)*s,s); z=np.where(s>0,np.sin(a)*s,0); P=np.stack([u,y,z],-1).reshape(-1,3); N=np.where((s>0).reshape(-1,1),[0,-math.sin(a),math.cos(a)],[0,0,1.]).astype(float); w=np.clip((s.reshape(-1)+.10)/.20,0,1)[:,None]; w=w*w*(3-2*w); N=np.array([0,0,1.])*(1-w)+np.array([0,-math.sin(a),math.cos(a)])*w; N/=np.linalg.norm(N,axis=1)[:,None]; L('patch',P.shape)
hum=np.clip((P[:,2]-.46+.10*E.fbm(P,.3,3,5))/.06,0,1); mix=np.clip((P[:,2]-.60)/.05,0,1); Q,at=E.skin(P,N,3,wall=c.get('wall','brown_mud_rocks_01'),top=c.get('top','burned_ground_01'),mix=mix,k=c.get('k',1.)); at['humus']=hum; at['damp']=np.clip(.55-P[:,1]*2-.3,0,1)*c.get('damp',.6); L('skin')
m=E.soil('earth',wall=c.get('wall','brown_mud_rocks_01'),top=c.get('top','burned_ground_01'),tint=c.get('tint',[1.12,.90,.70]),gain=c.get('gain',1.)); i=np.arange(len(P)).reshape(sh); q=np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]],-1).reshape(-1,4); o=E.mesh_obj('wall',Q,q,m); E.attach(o,at); me=o.data; NN=np.empty(len(Q)*3,np.float32); me.vertices.foreach_get('normal',NN); NN=NN.reshape(-1,3).astype(float); L('mesh')
r=np.random.default_rng(1); kw=dict(wall=c.get('wall','brown_mud_rocks_01'),top=c.get('top','burned_ground_01'))
big=[(E.lump(10+j,.16,6,m,**kw),.16) for j in range(4)]; med=[(E.lump(20+j,.06,5,m,**kw),.06) for j in range(5)]; sml=[(E.lump(30+j,.02,4,m,**kw),.02) for j in range(6)]; tiny=[(E.lump(40+j,.007,3,m,**kw),.007) for j in range(5)]; L('lumps')
def pick(n,f): p=f/f.sum(); return r.choice(len(Q),n,p=p)
slope=np.exp(-((P[:,1]-.05)/.20)**2)+.25; j=pick(5,slope); E.strew(big,Q[j],NN[j],np.exp(r.normal(math.log(.13),.25,len(j))),1,name='big'); j=pick(60,slope); E.strew(med,Q[j],NN[j],np.exp(r.normal(math.log(.045),.35,len(j))),2,name='med'); j=pick(1500,slope+.3); E.strew(sml,Q[j],NN[j],np.exp(r.normal(math.log(.014),.40,len(j))),3,name='sml'); j=pick(14000,slope+.5); E.strew(tiny,Q[j],NN[j],np.exp(r.normal(math.log(.0052),.35,len(j))),4,name='tiny'); L('strewn')
ST=E.stones(); L('stones',len(ST)); j=pick(34,np.ones(len(Q))); E.strew(ST,Q[j],NN[j],np.exp(r.normal(math.log(.045),.55,len(j))),6,sink=.42,name='stone'); f=np.exp(-((P[:,2]-.52)/.10)**2)*(P[:,1]>.1); j=pick(46,f); E.roots(Q[j],NN[j],5); L('roots')
Z3.hdri(sc,'kloppenheim_06_puresky',c.get('sky',.75),0.); T.sun(sc,*c.get('sun',[215,20,5.,[1.,.78,.55],.8])); eye=c.get('eye',[.25,-1.75,.95]); 
import stage
cam=bpy.data.cameras.new('c'); cam.lens=c.get('lens',30); cam.sensor_width=36; co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); d=Vector(c.get('at',[0,.25,.28]))-Vector(eye); co.matrix_world=Matrix.Translation(eye)@d.to_track_quat('-Z','Y').to_matrix().to_4x4(); sc.camera=co; cam.clip_start=.01
T.settings(sc,c.get('w',900),c.get('spp',20),.02,1.6,4,volume=False,threads=c.get('threads',2)); L('built'); T.shoot(sc,S+'work/exr/gt.exr'); L('shot'); F.save(F.finish(F.load(S+'work/exr/gt.exr'),exposure=c.get('exp',.2),white=7,grain=0),out)
