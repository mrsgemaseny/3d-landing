# Keys ClipCam from clips_v3.json: one linear key per frame, clips concatenated on the timeline.
import bpy, json, math
sc = bpy.context.scene
D = json.load(open(r'C:\Users\murat\Videos\hyde-park-apartment\scripts\clips_v3.json'))
cam = bpy.data.objects.get('ClipCam')
if cam: bpy.data.objects.remove(cam, do_unlink=True)
cam = bpy.data.objects.new('ClipCam', bpy.data.cameras.new('ClipCam')); sc.collection.objects.link(cam)
cam.data.clip_start = 0.05; cam.data.clip_end = 1500; cam.data.sensor_width = 36; cam.rotation_mode = 'XYZ'
order = ['intro', 'hall_living', 'hall_kitchen', 'hall_bedroom', 'hall_kids']
frames = []
for k in order: frames += D['clips'][k]
cam.animation_data_create(); cam.animation_data.action = bpy.data.actions.new('ClipCamAction')
cam.data.animation_data_create(); cam.data.animation_data.action = bpy.data.actions.new('ClipLensAction')
cam.keyframe_insert('location', frame=1); cam.keyframe_insert('rotation_euler', frame=1); cam.data.keyframe_insert('lens', frame=1)
def fcs(a):
    out = {}
    for lay in a.layers:
        for st in lay.strips:
            for cb in st.channelbags:
                for fc in cb.fcurves: out[(fc.data_path, fc.array_index)] = fc
    return out
F = fcs(cam.animation_data.action); FL = fcs(cam.data.animation_data.action)
n = len(frames)
vals = {('location', 0): [f['x'] for f in frames], ('location', 1): [f['y'] for f in frames], ('location', 2): [f['z'] for f in frames],
        ('rotation_euler', 0): [math.pi / 2 + f['pitch'] for f in frames], ('rotation_euler', 1): [f['roll'] for f in frames],
        ('rotation_euler', 2): [f['yaw'] - math.pi / 2 for f in frames]}
def put(fc, arr):
    fc.keyframe_points.clear(); fc.keyframe_points.add(n)
    co = []
    for i, v in enumerate(arr): co += [i + 1, v]
    fc.keyframe_points.foreach_set('co', co); fc.keyframe_points.foreach_set('interpolation', [1] * n); fc.update()
for key, arr in vals.items(): put(F[key], arr)
put(FL[('lens', 0)], [f['lens'] for f in frames])
sc.camera = cam; sc.frame_start = 1; sc.frame_end = n
print('keyed', n, D['manifest'])
