# Convert rendered cinematic JPEG frames (every 2nd frame) into web frames: 1280x720 WebP, sequential names.
# Run: blender -b --python convert_cine.py
import bpy, os, glob
SRC=r"C:\Users\murat\Videos\hyde-park-apartment\cine_frames"
DST=r"C:\Users\murat\Videos\hyde-park-apartment\web\cine"
os.makedirs(DST,exist_ok=True)
files=sorted(f for f in glob.glob(os.path.join(SRC,"c_*.jpg")) if os.path.getsize(f)>0)
sc=bpy.context.scene
sc.render.image_settings.file_format='WEBP'; sc.render.image_settings.quality=74
sc.view_settings.view_transform='Standard'; sc.view_settings.look='None'; sc.view_settings.exposure=0; sc.view_settings.gamma=1
for i,f in enumerate(files):
    im=bpy.data.images.load(f); im.scale(1280,720)
    out=os.path.join(DST,f"{i+1:04d}.webp")
    im.save_render(out,scene=sc); bpy.data.images.remove(im)
print('converted',len(files))
