# Cinematic camera for the landing page: 6 sections, each a continuous move, hard cut between sections.
import bpy, math
S=0.0259
def P(x,y): return ((x/2-243.5)*S, -(y/2-314)*S)
sc=bpy.context.scene
col=bpy.data.collections['Apartment']
cam=bpy.data.objects.get('CineCam')
if not cam:
    cd=bpy.data.cameras.new('CineCam'); cam=bpy.data.objects.new('CineCam',cd); col.objects.link(cam)
tgt=bpy.data.objects.get('CineTarget')
if not tgt:
    tgt=bpy.data.objects.new('CineTarget',None); col.objects.link(tgt)
cam.animation_data_clear(); tgt.animation_data_clear(); cam.data.animation_data_clear()
cam.constraints.clear(); c=cam.constraints.new('TRACK_TO'); c.target=tgt; c.track_axis='TRACK_NEGATIVE_Z'; c.up_axis='UP_Y'
cam.data.sensor_width=36; cam.data.dof.use_dof=False
# section: name, frames, list of (t 0..1, cam xyz, tgt xyz) in plan px for xy (or metres if tuple tagged 'm'), lens, dof(focus_target?,fstop)
def m(x,y,z): return ('m',x,y,z)
def pp(px,py,z): return ('p',px,py,z)
def W(v):
    if v[0]=='m': return (v[1],v[2],v[3])
    x,y=P(v[1],v[2]); return (x,y,v[3])
SECT=[
 ('flyin',   144, 26, None, [(0.0,m(-9.5,-11.0,15.5),m(0.6,0.4,0.0)), (0.55,m(1.0,-6.5,8.0),m(2.4,2.2,0.3)), (1.0,pp(690,600,4.1),pp(800,220,0.9))]),
 ('living',  144, 32, None, [(0.0,pp(872,560,1.15),pp(760,140,1.1)), (1.0,pp(760,605,1.2),pp(700,120,1.15))]),
 ('evening', 144, 30, None, [(0.0,pp(690,520,1.35),pp(840,250,1.0)), (1.0,pp(745,470,1.3),pp(860,230,1.0))]),
 ('kitchen', 120, 28, None, [(0.0,pp(442,470,1.05),pp(442,230,0.85)), (1.0,pp(452,330,1.15),pp(436,120,1.0))]),
 ('bedroom', 120, 30, None, [(0.0,pp(300,470,1.4),pp(110,320,0.8)), (1.0,pp(250,410,1.25),pp(100,315,0.75))]),
 ('detail',  120, 40, (2.8,), [(0.0,pp(705,415,0.45),pp(790,330,0.25)), (1.0,pp(760,430,0.42),pp(850,300,0.3))]),
]
ranges=[]; f0=1
def key(ob,f,v):
    ob.location=W(v); ob.keyframe_insert('location',frame=f)
for name,n,lens,dof,ks in SECT:
    s=f0; e=f0+n-1; ranges.append((name,s,e))
    for t,cv,tv in ks:
        f=round(s+t*(n-1)); key(cam,f,cv); key(tgt,f,tv)
    cam.data.lens=lens; cam.data.keyframe_insert('lens',frame=s)
    cam.data.dof.use_dof=bool(dof); cam.data.dof.keyframe_insert('use_dof',frame=s)
    if dof:
        cam.data.dof.aperture_fstop=dof[0]; cam.data.dof.focus_object=tgt
    f0=e+1
def fcurves(act):
    res=[]
    for lay in getattr(act,'layers',[]):
        for st in lay.strips:
            for cb in getattr(st,'channelbags',[]): res+=list(cb.fcurves)
    if not res:
        try: res=list(act.fcurves)
        except Exception: pass
    return res
ends={r[2] for r in ranges}
for ob in (cam,tgt):
    for fc in fcurves(ob.animation_data.action):
        for kp in fc.keyframe_points:
            f=round(kp.co.x)
            if f in ends: kp.interpolation='CONSTANT'
            else: kp.interpolation='LINEAR'      # constant speed: archviz rule
        fc.update()
# section starts must not ease-in from previous constant: give first key of each section a gentle slope by keeping AUTO_CLAMPED (ease-in/out = cinematic)
for fc in fcurves(cam.data.animation_data.action):
    for kp in fc.keyframe_points: kp.interpolation='CONSTANT'
# ---- per-section scene states
R={n:(s,e) for n,s,e in ranges}
fs,fe=R['flyin']; es,ee=R['evening']
def vis_key(ob,prop_frames):
    ob.animation_data_clear() if ob.animation_data and not ob.animation_data.action is None and False else None
for nm in ('Ceiling','Backdrop'):
    o=bpy.data.objects.get(nm)
    if not o: continue
    if o.animation_data: o.animation_data_clear()
    hidden_in_fly = (nm=='Ceiling')
    o.hide_render=hidden_in_fly; o.keyframe_insert('hide_render',frame=fs)
    o.hide_render=not hidden_in_fly; o.keyframe_insert('hide_render',frame=fe+1)
# day -> evening during the 'evening' section, day elsewhere
def anim(datablock,path,day,night,idx=None):
    if datablock.animation_data: pass
    def setv(v):
        if idx is None: setattr(datablock,path,v)
        else: getattr(datablock,path)[idx]=v
    for f,v in ((1,day),(es,day),(ee,night),(ee+1,day)):
        setv(v); datablock.keyframe_insert(path,frame=f,index=-1 if idx is None else idx)
    for fc in fcurves(datablock.animation_data.action):
        for kp in fc.keyframe_points:
            kp.interpolation='CONSTANT' if round(kp.co.x) in (1,ee) else 'BEZIER'
for o in bpy.data.objects:
    if o.type!='LIGHT': continue
    L=o.data
    if L.animation_data: L.animation_data_clear()
    e0=L.energy
    if o.name.startswith('Portal_'): anim(L,'energy',e0,e0*0.02)
    elif o.name=='Sun': anim(L,'energy',e0,0.0)
    elif o.name.startswith(('LampBulb_','NightBulb_')): anim(L,'energy',e0*0.6,e0*2.2)
    elif o.name.startswith('RoomLight_'): anim(L,'energy',e0,e0*0.55)
w=sc.world.node_tree
bg=[n for n in w.nodes if n.bl_idname=='ShaderNodeBackground'][0]
if w.animation_data: w.animation_data_clear()
inp=bg.inputs['Strength']; d0=inp.default_value
for f,v in ((1,d0),(es,d0),(ee,0.035),(ee+1,d0)):
    inp.default_value=v; inp.keyframe_insert('default_value',frame=f)
for fc in fcurves(w.animation_data.action):
    for kp in fc.keyframe_points: kp.interpolation='CONSTANT' if round(kp.co.x) in (1,ee) else 'BEZIER'
for o in bpy.data.objects:
    if o.type=='LIGHT' and o.name.startswith('Portal_'):
        try: o.data.spread=1.05   # ~60 deg: window-shaped light
        except Exception: pass
sc.cycles.use_animated_seed=True
sc['cine']=str(ranges)
print(ranges, f0-1)
