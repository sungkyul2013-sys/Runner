"""headpair.py -- pose.npz out.jpg size spp az,height,dist,lens[,tx,ty] ...   both heads of the embrace as they will be in the shot (hair, helmet, face), bodies as plain skin"""
import bpy, sys, os, json, math, numpy as np
sys.path.insert(0, '/home/user/Runner/su-film/src'); os.environ['TWIST'] = '1'; os.environ['BUILD'] = 'soldier'
import body, soldiers2 as S2, stage as T, manview, cv2
from actor import mesh_obj, Z
from mathutils import Matrix, Vector
S = S2.R0; a = sys.argv[sys.argv.index('--') + 1:]; P = json.load(open(S + '/paths.json')); p = body.Person(P['body'], P['h2b'], P['actors'] + '/son/base.npz'); d = dict(np.load(a[0])); sc = T.fresh(); own = p.own
torso = np.array([q in ('spine_1', 'spine_2', 'spine_3', 'hips', 'left_shoulder', 'right_shoulder', 'left_arm', 'right_arm', 'left_elbow', 'right_elbow') for q in own]) & (p.V[:, 1] < 1.40); f = p.quads[torso[p.quads].all(1)]; ids = np.unique(f); inv = np.full(len(p.V), -1); inv[ids] = np.arange(len(ids)); q = inv[f]
import headmesh as hm
for w in ('south', 'north'):
    if w + '_jacket_X' not in d: V = d[w + '_V'].astype(float); N = hm.normals(V, p.quads); N /= np.linalg.norm(N, axis=1)[:, None] + 1e-9; d[w + '_jacket_X'] = (V + .012 * N)[ids]; d[w + '_jacket_T'] = np.r_[q[:, [0, 1, 2]], q[:, [0, 2, 3]]]
for k_,v_ in json.loads(os.environ.get('CLOTH','{}')).items(): setattr(S2,k_,v_)
L = []
for w in os.environ.get('WHO','south,north').split(','):
    s = object.__new__(S2.Soldier); s.p, s.who, s.south, s.d, s.capfile = p, w, w == 'south', d, None; s.M = bpy.data.objects.new(w, None); sc.collection.objects.link(s.M); s.o = []; s.V, s.G, s.J = d[w + '_V'], d[w + '_G'], d[w + '_o']; s.ground = lambda x, z: 0 * x; s.stand = True; s.col = (.09, .09, .05); s.flat = {}; s.head(d); s.hands(); o = mesh_obj(w + '_j', Z(d[w + '_jacket_X']), q, manview.plain(w + 'cl', (.075, .072, .040) if s.south else (.17, .13, .076), .9)); s.o.append(o); s.south or s.beard(np.load(S + '/actors/son/base.npz', allow_pickle=True), 4600)
    for x in s.o:
        if x.parent is None: x.parent = s.M
    L.append(s)
k = p.j('head'); c = (Z((d['south_o'][k] + d['north_o'][k]) / 2)) + np.array([0, 0, .10]); w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; env = nt.nodes.new('ShaderNodeTexEnvironment'); hd = S + '/assets/polyhaven/hdri'; env.image = bpy.data.images.load(hd + '/' + sorted(x for x in os.listdir(hd) if 'kloofendal_overcast' in x)[0]); nt.links.new(env.outputs[0], nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs[1].default_value = float(os.environ.get('SKYE', 1.6)); cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co; cam.clip_start = .02; g = bpy.data.meshes.new('g'); g.from_pydata([(-4, -4, 0), (4, -4, 0), (4, 4, 0), (-4, 4, 0)], [], [(0, 1, 2, 3)]); go = bpy.data.objects.new('g', g); sc.collection.objects.link(go); g.materials.append(manview.plain('floor', (.10, .075, .05), .95))
r = sc.render; r.engine = 'CYCLES'; sc.cycles.samples = int(a[3]); sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6; r.resolution_x = int(a[2]); r.resolution_y = int(int(a[2]) * .8); r.threads_mode = 'FIXED'; r.threads = int(os.environ.get('THREADS', 2)); sc.view_settings.view_transform = 'AgX'; sc.view_settings.exposure = float(os.environ.get('EXP', 0.)); I = []
if 'SUN' in os.environ:
    az_, el_, en_ = map(float, os.environ['SUN'].split(',')); l = bpy.data.lights.new('s', 'SUN'); l.energy = en_; l.angle = .028; l.color = (1, .73, .45); lo = bpy.data.objects.new('s', l); sc.collection.objects.link(lo); q_ = Vector((math.cos(math.radians(az_)) * math.cos(math.radians(el_)), math.sin(math.radians(az_)) * math.cos(math.radians(el_)), math.sin(math.radians(el_)))); lo.matrix_world = q_.to_track_quat('Z', 'Y').to_matrix().to_4x4()
for i, v in enumerate(a[4:]):
    v = list(map(float, v.split(','))); az, h, D, lens = v[:4]; tx, ty = (v[4:6] + [0, 0])[:2] if len(v) > 4 else (0, 0); cam.lens = lens; at = Vector(c) + Vector((tx, 0, ty)); an = math.radians(az); e = Vector((at.x + D * math.sin(an), at.y + D * math.cos(an) * -1. * -1., h)); co.location = e; co.rotation_euler = (e - at).to_track_quat('Z', 'Y').to_euler(); r.filepath = S + f'/work/hp_{os.getpid()}.png'; bpy.ops.render.render(write_still=True); I.append(cv2.imread(r.filepath))
cv2.imwrite(a[1], np.hstack(I), [1, 93]); os.remove(r.filepath); print('DONE', flush=True)
