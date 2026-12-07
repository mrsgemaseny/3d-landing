import bpy, math
S=0.0259
def P(x,y): return ((x/2-243.5)*S, -(y/2-314)*S)
sc=bpy.context.scene
sc.render.fps=24; sc.render.frame_map_old=100; sc.render.frame_map_new=100
L=108; OV=12          # shot length incl. 12-frame tail for crossfade
SHOTS=[  # name, cam start, cam end, target start, target end (plan px)
 ('entry',   (540,912),(522,770),(556,700),(650,520)),
 ('living',  (690,565),(705,470),(790,110),(860,170)),
 ('sofa',    (725,440),(752,385),(905,320),(890,210)),
 ('kitchen', (418,472),(452,420),(436,255),(472,150)),
 ('bedroom', (272,472),(252,430),(100,335),(90,282)),
 ('kids',    (248,885),(256,965),(100,1040),(150,1185)),
]
cam=bpy.data.objects['TourCam']; cam.data.lens=19
tgt=bpy.data.objects['TourTarget']
cam.animation_data_clear(); tgt.animation_data_clear()
def key(ob,f,xy,z):
    ob.location=(*P(*xy),z); ob.keyframe_insert('location',frame=f)
ranges=[]
for i,(n,c0,c1,t0,t1) in enumerate(SHOTS):
    s=1+i*L; e=s+L-1; ranges.append((n,s,e))
    key(cam,s,c0,1.45); key(cam,e,c1,1.45); key(tgt,s,t0,1.22); key(tgt,e,t1,1.22)
def fcurves(act):
    try:
        if len(act.fcurves): return list(act.fcurves)
    except Exception: pass
    res=[]
    for lay in getattr(act,'layers',[]):
        for st in lay.strips:
            for cb in getattr(st,'channelbags',[]): res+=list(cb.fcurves)
    return res
ends={r[2] for r in ranges}
for ob in (cam,tgt):
    for fc in fcurves(ob.animation_data.action):
        for kp in fc.keyframe_points:
            f=round(kp.co.x)
            if f in ends: kp.interpolation='CONSTANT'          # hard jump to next shot
            else: kp.interpolation='LINEAR'
        fc.update()
sc.frame_start=1; sc.frame_end=ranges[-1][2]
# ---- overview (dollhouse) shot
n='overview'; s0=ranges[-1][2]+1; e0=s0+L+24-1; ranges.append((n,s0,e0))
import math as _m
for f,ang in ((s0,-2.2),(e0,-0.9)):
    cam.location=(13*_m.cos(ang),13*_m.sin(ang),13.5); cam.keyframe_insert('location',frame=f)
    tgt.location=(0.3,0.2,0.0); tgt.keyframe_insert('location',frame=f)
cam.data.animation_data_clear()
cam.data.lens=19; cam.data.keyframe_insert('lens',frame=1); cam.data.keyframe_insert('lens',frame=s0-1)
cam.data.lens=24; cam.data.keyframe_insert('lens',frame=s0)
ceil=bpy.data.objects['Ceiling']; ceil.animation_data_clear()
ceil.hide_render=False; ceil.keyframe_insert('hide_render',frame=1); ceil.keyframe_insert('hide_render',frame=s0-1)
ceil.hide_render=True; ceil.keyframe_insert('hide_render',frame=s0)
for ob in (cam,tgt):
    for fc in fcurves(ob.animation_data.action):
        for kp in fc.keyframe_points:
            f=round(kp.co.x)
            if f==ranges[-2][2]: kp.interpolation='CONSTANT'
            elif f>=s0: kp.interpolation='BEZIER'; kp.handle_left_type='AUTO_CLAMPED'; kp.handle_right_type='AUTO_CLAMPED'
        fc.update()
for fc in fcurves(cam.data.animation_data.action):
    for kp in fc.keyframe_points: kp.interpolation='CONSTANT'
sc.frame_end=e0
w=bpy.data.objects.get('Corr_wardrobe')
if w: bpy.data.objects.remove(w,do_unlink=True)
sc['shots']=str(ranges)
print(ranges, sc.frame_end)
