import bpy, math
from mathutils import Vector, Matrix
S=0.0259
def P(x,y): return ((x/2-243.5)*S, -(y/2-314)*S)
scn=bpy.context.scene
dst=bpy.data.collections.get('Assets') or bpy.data.collections.new('Assets')
if dst.name not in scn.collection.children: scn.collection.children.link(dst)
for o in list(dst.objects): bpy.data.objects.remove(o,do_unlink=True)

def src_objs(colname): return [o for o in bpy.data.collections[colname].objects if o.type=='MESH']
def place(colname,x,y,z=0.0,rot=0.0,scale=1.0,tag=''):
    R=Matrix.Rotation(math.radians(rot),4,'Z'); T=Matrix.Translation((x,y,z)); Sm=Matrix.Scale(scale,4)
    out=[]
    for o in src_objs(colname):
        c=o.copy(); c.data=o.data   # linked duplicate
        c.matrix_world=T@R@Sm@o.matrix_world
        c.name=f'{colname}_{tag}_{o.name}'; dst.objects.link(c); out.append(c)
    return out
def hide_src():
    for n in ['ceramic_vase_01','decorative_book_set_01','dining_chair_02','modern_ceiling_lamp_01','modern_coffee_table_01','potted_plant_01','potted_plant_02','side_table_01']:
        c=bpy.data.collections[n]; c.hide_render=True; c.hide_viewport=True
def kill(prefixes):
    for o in list(bpy.data.objects):
        if any(o.name.startswith(p) for p in prefixes): bpy.data.objects.remove(o,do_unlink=True)

# ---- living
kill(['Living_coffee','Living_pendant','Living_plant','Kitchen_chair','Kitchen_pend','Bed1_plant','Balc_plant','Bed1_ns','Bed2_ns','Bed1_lamp','Bed2_lamp'])
x,y=P(770,290); place('modern_coffee_table_01',x,y,0,90,1.0,'living')
place('potted_plant_01',*P(890,585),0,20,1.15,'living')
place('potted_plant_02',*P(660,65),0,0,1.0,'living')
place('ceramic_vase_01',*P(705,605),0.75,0,1.0,'sideboard')
place('ceramic_vase_01',*P(820,605),0.75,0,0.7,'sideboard2')
place('decorative_book_set_01',*P(770,605),0.75,0,0.25,'sideboard')
# pendant lamps (top of model at z=1.17 -> ceiling 3.3)
for tag,(px,py) in {'living':(770,290),'kit0':(442,310),'kit1':(442,395)}.items():
    x,y=P(px,py); place('modern_ceiling_lamp_01',x,y,3.3-1.17,0,1.0 if tag=='living' else 0.8,tag)
    L=bpy.data.lights.new('LampBulb_'+tag,'POINT'); L.energy=35 if tag=='living' else 22; L.color=(1,0.8,0.55); L.shadow_soft_size=0.05
    lo=bpy.data.objects.new('LampBulb_'+tag,L); dst.objects.link(lo); lo.location=(x,y,3.3-1.17+0.45 if tag=='living' else 3.3-0.8*1.17+0.32)
# ---- kitchen chairs around table (table x410-475, y270-435)
for i,yy in enumerate((300,352,405)):
    place('dining_chair_02',*P(392,yy),0,90,1.0,f'L{i}')
    place('dining_chair_02',*P(493,yy),0,-90,1.0,f'R{i}')
place('ceramic_vase_01',*P(442,352),0.76,0,0.8,'table')
# ---- bedrooms: nightstands + lamps on top
import bpy as _b
def bedside(tag,px,py):
    x,y=P(px,py); place('side_table_01',x,y,0,0,0.85,tag)
    top=0.55*0.85
    for nm,h,r,mat,z0 in (('base',0.3,0.06,'Brushed brass',top),('shade',0.22,0.14,'Linen white',top+0.28)):
        bpy.ops.mesh.primitive_cylinder_add(vertices=48,radius=r,depth=h,location=(x,y,z0+h/2)); o=bpy.context.active_object
        o.name=f'NightLamp_{tag}_{nm}'; o.data.materials.append(bpy.data.materials[mat]); [c.objects.unlink(o) for c in o.users_collection]; dst.objects.link(o)
    L=bpy.data.lights.new('NightBulb_'+tag,'POINT'); L.energy=12; L.color=(1,0.78,0.5); lo=bpy.data.objects.new('NightBulb_'+tag,L); dst.objects.link(lo); lo.location=(x,y,top+0.42)
# bed1: frame x65-225 y250-400, head W -> stands at y beyond ends near the head
bedside('b1a',80,222); bedside('b1b',80,428)
bedside('b2a',75,932); bedside('b2b',75,1138)
place('potted_plant_02',*P(300,455),0,40,0.9,'bed1')
place('potted_plant_02',*P(520,62),0,0,0.8,'balc')
place('decorative_book_set_01',*P(318,250),0.8,90,0.22,'dresser')
hide_src()
print('placed',len(dst.objects))
