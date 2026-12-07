import bpy, math
S=0.0259
def P(x,y): return ((x/2-243.5)*S, -(y/2-314)*S)
sc=bpy.context.scene
FPS=30; sc.render.fps=FPS
# (frame, cam plan px, target plan px)
K=[(1,(540,905),(560,680)),
   (75,(505,780),(680,470)),
   (140,(520,650),(820,260)),
   (200,(680,535),(860,230)),
   (275,(715,430),(905,280)),
   (345,(735,385),(780,40)),
   (410,(660,525),(430,560)),
   (470,(410,575),(420,300)),
   (535,(415,455),(440,200)),
   (600,(525,252),(450,60)),
   (660,(412,465),(420,700)),
   (725,(400,605),(250,650)),
   (790,(300,720),(248,560)),
   (860,(248,615),(240,450)),
   (930,(240,470),(110,330)),
   (1000,(255,400),(60,300)),
   (1075,(248,610),(248,820)),
   (1145,(245,770),(200,1000)),
   (1210,(245,880),(100,1040)),
   (1290,(258,1010),(150,1200))]
sc.frame_start=1; sc.frame_end=K[-1][0]
cam=bpy.data.objects['TourCam']; cam.data.lens=18; cam.data.sensor_width=36
cam.animation_data_clear(); cam.constraints.clear()
tgt=bpy.data.objects.get('TourTarget')
if not tgt:
    tgt=bpy.data.objects.new('TourTarget',None); bpy.data.collections['Apartment'].objects.link(tgt)
tgt.animation_data_clear()
for f,c,t in K:
    cam.location=(*P(*c),1.58); cam.keyframe_insert('location',frame=f)
    tgt.location=(*P(*t),1.35); tgt.keyframe_insert('location',frame=f)
def fcurves(act):
    try:
        if len(act.fcurves): return list(act.fcurves)
    except Exception: pass
    res=[]
    for lay in getattr(act,'layers',[]):
        for st in lay.strips:
            for cb in getattr(st,'channelbags',[]): res+=list(cb.fcurves)
    return res
for ob in (cam,tgt):
    for fc in fcurves(ob.animation_data.action):
        for kp in fc.keyframe_points: kp.interpolation='BEZIER'; kp.handle_left_type='AUTO_CLAMPED'; kp.handle_right_type='AUTO_CLAMPED'
        fc.update()
c=cam.constraints.new('TRACK_TO'); c.target=tgt; c.track_axis='TRACK_NEGATIVE_Z'; c.up_axis='UP_Y'
# sample path for collision check
out=[]
for f in range(1,sc.frame_end+1,4):
    sc.frame_set(f); out.append((f,round(cam.matrix_world.translation.x,3),round(cam.matrix_world.translation.y,3)))
sc.frame_set(1)
print('PATH',out)
