# Assemble the tour from rendered PNG frames: one image strip per shot, 12-frame gamma crossfades,
# encode H.264 MP4 1080p24. Run in a separate background Blender: blender -b --python assemble.py
import bpy, os
FR=r"C:\Users\murat\Videos\hyde-park-apartment\frames_v2"
OUT=r"C:\Users\murat\Videos\hyde-park-apartment\hyde_park_tour.mp4"
SHOTS=[('entry',1,108),('living',109,216),('sofa',217,324),('kitchen',325,432),('bedroom',433,540),('kids',541,648),('overview',649,780)]
OV=12
sc=bpy.data.scenes.new('Edit')
sc.render.resolution_x=1920; sc.render.resolution_y=1080; sc.render.fps=24
se=sc.sequence_editor_create()
strips=[]; t=1
for i,(n,a,b) in enumerate(SHOTS):
    files=[f"f_{k:04d}.png" for k in range(a,b+1)]
    st=se.strips.new_image(name=n,filepath=os.path.join(FR,files[0]),channel=1+(i%2),frame_start=t)
    for f in files[1:]: st.elements.append(f)
    strips.append(st)
    if i>0:
        prev=strips[i-1]
        cf=se.strips.new_effect(name=f'x{i}',type='GAMMA_CROSS',channel=3,frame_start=t,length=OV,input1=prev,input2=st)
    t=t+(b-a+1)-OV
# fade from/to black at the ends
sc.frame_start=1; sc.frame_end=t+OV-1
sc.render.image_settings.file_format='FFMPEG'
ff=sc.render.ffmpeg; ff.format='MPEG4'; ff.codec='H264'; ff.constant_rate_factor='HIGH'; ff.ffmpeg_preset='GOOD'; ff.audio_codec='NONE'
sc.render.filepath=OUT
sc.render.use_sequencer=True
bpy.ops.render.render(animation=True, scene=sc.name)
print('DONE',OUT, sc.frame_end)
