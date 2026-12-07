import bpy, math, bmesh
from mathutils import Vector
S=0.0259
def P(x,y): return ((x/2-243.5)*S, -(y/2-314)*S)          # plan crop px -> metres
def L(px): return px/2*S                                   # plan length -> metres
col=bpy.data.collections.get('Furniture') or bpy.data.collections.new('Furniture')
if col.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(col)
for o in list(col.objects): bpy.data.objects.remove(o,do_unlink=True)

# ---------- materials
def node_mat(name):
    m=bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes=True
    nt=m.node_tree; nt.nodes.clear()
    out=nt.nodes.new('ShaderNodeOutputMaterial'); b=nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(b.outputs[0],out.inputs[0]); return m,nt,b
def simple(name,c,r=0.5,metal=0.0,sheen=0.0,coat=0.0):
    m,nt,b=node_mat(name); b.inputs['Base Color'].default_value=(*c,1); b.inputs['Roughness'].default_value=r
    b.inputs['Metallic'].default_value=metal
    try: b.inputs['Sheen Weight'].default_value=sheen
    except: pass
    try: b.inputs['Coat Weight'].default_value=coat
    except: pass
    return m
def wood(name,c1,c2,scale=6.0,r=0.35):
    m,nt,b=node_mat(name)
    tc=nt.nodes.new('ShaderNodeTexCoord'); mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1,scale,1)
    wv=nt.nodes.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value=3; wv.inputs['Distortion'].default_value=6; wv.inputs['Detail'].default_value=3
    nz=nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=40
    mix=nt.nodes.new('ShaderNodeMix'); mix.data_type='RGBA'; mix.inputs['A'].default_value=(*c1,1); mix.inputs['B'].default_value=(*c2,1)
    nt.links.new(tc.outputs['Object'],mp.inputs[0]); nt.links.new(mp.outputs[0],wv.inputs[0]); nt.links.new(mp.outputs[0],nz.inputs[0])
    mt=nt.nodes.new('ShaderNodeMath'); mt.operation='MULTIPLY'; nt.links.new(wv.outputs['Fac'],mt.inputs[0]); nt.links.new(nz.outputs['Fac'],mt.inputs[1])
    nt.links.new(mt.outputs[0],mix.inputs['Factor']); nt.links.new(mix.outputs['Result'],b.inputs['Base Color'])
    b.inputs['Roughness'].default_value=r; return m
def parquet(name,c1,c2):
    m,nt,b=node_mat(name)
    tc=nt.nodes.new('ShaderNodeTexCoord')
    br=nt.nodes.new('ShaderNodeTexBrick'); br.offset=0.5; br.squash=1.0
    br.inputs['Color1'].default_value=(*c1,1); br.inputs['Color2'].default_value=(*c2,1); br.inputs['Mortar'].default_value=(0.12,0.08,0.05,1)
    br.inputs['Scale'].default_value=1.0; br.inputs['Mortar Size'].default_value=0.0025; br.inputs['Brick Width'].default_value=1.2; br.inputs['Row Height'].default_value=0.18
    br.inputs['Bias'].default_value=0.0
    nt.links.new(tc.outputs['Object'],br.inputs['Vector'])
    wv=nt.nodes.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value=8; wv.inputs['Distortion'].default_value=8; wv.bands_direction='X'
    nt.links.new(tc.outputs['Object'],wv.inputs[0])
    mix=nt.nodes.new('ShaderNodeMix'); mix.data_type='RGBA'; mix.blend_type='MULTIPLY'; mix.inputs['Factor'].default_value=0.25
    cr=nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color=(0.75,0.75,0.75,1)
    nt.links.new(wv.outputs['Fac'],cr.inputs[0])
    nt.links.new(br.outputs['Color'],mix.inputs['A']); nt.links.new(cr.outputs['Color'],mix.inputs['B'])
    nt.links.new(mix.outputs['Result'],b.inputs['Base Color'])
    bump=nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value=0.15
    nt.links.new(br.outputs['Fac'],bump.inputs['Height']); nt.links.new(bump.outputs[0],b.inputs['Normal'])
    b.inputs['Roughness'].default_value=0.32; return m
def tiles(name,c,size=0.6,grout=(0.6,0.6,0.58)):
    m,nt,b=node_mat(name)
    tc=nt.nodes.new('ShaderNodeTexCoord'); br=nt.nodes.new('ShaderNodeTexBrick'); br.offset=0.0
    br.inputs['Color1'].default_value=(*c,1); br.inputs['Color2'].default_value=(c[0]*0.97,c[1]*0.97,c[2]*0.96,1); br.inputs['Mortar'].default_value=(*grout,1)
    br.inputs['Scale'].default_value=1.0; br.inputs['Mortar Size'].default_value=0.002; br.inputs['Brick Width'].default_value=size; br.inputs['Row Height'].default_value=size
    nt.links.new(tc.outputs['Object'],br.inputs['Vector'])
    nz=nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=3; nz.inputs['Distortion'].default_value=4
    mix=nt.nodes.new('ShaderNodeMix'); mix.data_type='RGBA'; mix.blend_type='MULTIPLY'; mix.inputs['Factor'].default_value=0.12
    nt.links.new(tc.outputs['Object'],nz.inputs[0]); nt.links.new(br.outputs['Color'],mix.inputs['A']); nt.links.new(nz.outputs['Color'],mix.inputs['B'])
    nt.links.new(mix.outputs['Result'],b.inputs['Base Color']); b.inputs['Roughness'].default_value=0.15; return m

M=dict(
 oakfloor=parquet('Oak parquet',(0.46,0.31,0.19),(0.52,0.36,0.22)),
 marble=tiles('Marble tile',(0.86,0.84,0.80),0.6),
 walnut=wood('Walnut',(0.18,0.10,0.06),(0.30,0.18,0.10)),
 oak=wood('Light oak',(0.55,0.40,0.26),(0.66,0.50,0.34)),
 fabric=simple('Boucle beige',(0.62,0.57,0.50),0.95,sheen=0.6),
 fabric2=simple('Fabric graphite',(0.12,0.12,0.13),0.9,sheen=0.4),
 linen=simple('Linen white',(0.86,0.85,0.82),0.95,sheen=0.4),
 rug=simple('Rug wool',(0.50,0.45,0.38),1.0,sheen=0.5),
 metal=simple('Black metal',(0.02,0.02,0.02),0.35,metal=1.0),
 brass=simple('Brushed brass',(0.78,0.58,0.32),0.3,metal=1.0),
 lacq=simple('Lacquer greige',(0.70,0.66,0.60),0.35,coat=0.4),
 stone=simple('Counter stone',(0.92,0.91,0.89),0.12,coat=0.6),
 ceramic=simple('Ceramic',(0.95,0.95,0.94),0.08,coat=1.0),
 mirror=simple('Mirror',(0.95,0.95,0.95),0.0,metal=1.0),
 glass=bpy.data.materials['Glass'],
 plant=simple('Leaves',(0.06,0.18,0.06),0.6),
 pot=simple('Pot terracotta',(0.45,0.25,0.16),0.8),
 screen=simple('TV black',(0.005,0.005,0.006),0.05,coat=1.0),
)
for o in bpy.data.objects:
    if o.name=='Floor': o.data.materials[0]=M['oakfloor']
    if o.name=='Floor_Bath': o.data.materials[0]=M['marble']

# ---------- primitives
def box(name,cx,cy,z0,sx,sy,sz,mat,bev=0.01,rot=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1,location=(cx,cy,z0+sz/2))
    o=bpy.context.active_object; o.name=name; o.scale=(sx,sy,sz); o.rotation_euler.z=rot
    bpy.ops.object.transform_apply(scale=True)
    if bev>0:
        b=o.modifiers.new('Bevel','BEVEL'); b.width=bev; b.segments=3; b.limit_method='ANGLE'
    o.data.materials.append(M[mat] if isinstance(mat,str) else mat)
    for c in o.users_collection: c.objects.unlink(o)
    col.objects.link(o); bpy.ops.object.shade_smooth() if False else None
    return o
def cyl(name,cx,cy,z0,r,h,mat,v=48):
    bpy.ops.mesh.primitive_cylinder_add(vertices=v,radius=r,depth=h,location=(cx,cy,z0+h/2))
    o=bpy.context.active_object; o.name=name
    b=o.modifiers.new('Bevel','BEVEL'); b.width=min(0.01,h/4); b.segments=3; b.limit_method='ANGLE'
    o.data.materials.append(M[mat]); [c.objects.unlink(o) for c in o.users_collection]; col.objects.link(o); return o
def rect(name,x0,y0,x1,y1,z0,h,mat,bev=0.01):   # plan crop rect
    a=P(x0,y0); b=P(x1,y1)
    return box(name,(a[0]+b[0])/2,(a[1]+b[1])/2,z0,abs(b[0]-a[0]),abs(b[1]-a[1]),h,mat,bev)

def sofa(name,x0,y0,x1,y1,facing):   # facing: direction seat looks: 'W','E','N','S'
    a=P(x0,y0); b=P(x1,y1); X0,X1=sorted((a[0],b[0])); Y0,Y1=sorted((a[1],b[1]))
    cx=(X0+X1)/2; cy=(Y0+Y1)/2; w=X1-X0; d=Y1-Y0
    box(name+'_base',cx,cy,0.05,w,d,0.32,'fabric',0.04)
    box(name+'_legs',cx,cy,0.0,w-0.1,d-0.1,0.05,'metal',0.0)
    t=0.22
    if facing=='W': box(name+'_back',X1-t/2,cy,0.37,t,d,0.42,'fabric',0.06); arms=[(cx,Y0+0.09,w,0.18),(cx,Y1-0.09,w,0.18)]; cush=[(cx-t/2,Y0+0.18+i*(d-0.36)/3+(d-0.36)/6,w-t,(d-0.36)/3-0.02) for i in range(3)]
    elif facing=='E': box(name+'_back',X0+t/2,cy,0.37,t,d,0.42,'fabric',0.06); arms=[(cx,Y0+0.09,w,0.18),(cx,Y1-0.09,w,0.18)]; cush=[(cx+t/2,Y0+0.18+i*(d-0.36)/3+(d-0.36)/6,w-t,(d-0.36)/3-0.02) for i in range(3)]
    elif facing=='S': box(name+'_back',cx,Y1-t/2,0.37,w,t,0.42,'fabric',0.06); arms=[(X0+0.09,cy,0.18,d),(X1-0.09,cy,0.18,d)]; cush=[(X0+0.18+i*(w-0.36)/3+(w-0.36)/6,cy-t/2,(w-0.36)/3-0.02,d-t) for i in range(3)]
    else: box(name+'_back',cx,Y0+t/2,0.37,w,t,0.42,'fabric',0.06); arms=[(X0+0.09,cy,0.18,d),(X1-0.09,cy,0.18,d)]; cush=[(X0+0.18+i*(w-0.36)/3+(w-0.36)/6,cy+t/2,(w-0.36)/3-0.02,d-t) for i in range(3)]
    for i,(ax,ay,aw,ad) in enumerate(arms): box(f'{name}_arm{i}',ax,ay,0.37,aw,ad,0.22,'fabric',0.06)
    for i,(qx,qy,qw,qd) in enumerate(cush): box(f'{name}_cush{i}',qx,qy,0.37,qw,qd,0.12,'fabric',0.05)
def chair(name,cx,cy,rot,mat='fabric'):
    s=0.48
    o1=box(name+'_seat',cx,cy,0.42,s,s,0.06,mat,0.02,rot)
    dx,dy=-math.sin(rot)*(s/2-0.03),math.cos(rot)*(s/2-0.03)
    box(name+'_back',cx-dx,cy-dy,0.48,s if abs(math.cos(rot))>0.5 else 0.05,0.05 if abs(math.cos(rot))>0.5 else s,0.38,mat,0.02)
    for i,(lx,ly) in enumerate([(-1,-1),(1,-1),(1,1),(-1,1)]): box(f'{name}_leg{i}',cx+lx*0.2,cy+ly*0.2,0,0.03,0.03,0.42,'walnut',0.004)
def bed(name,x0,y0,x1,y1,head):
    a=P(x0,y0); b=P(x1,y1); X0,X1=sorted((a[0],b[0])); Y0,Y1=sorted((a[1],b[1])); cx=(X0+X1)/2; cy=(Y0+Y1)/2; w=X1-X0; d=Y1-Y0
    box(name+'_frame',cx,cy,0.08,w,d,0.25,'fabric2',0.03); box(name+'_plinth',cx,cy,0,w-0.1,d-0.1,0.08,'metal',0)
    box(name+'_mattress',cx,cy,0.33,w-0.06,d-0.06,0.22,'linen',0.06)
    box(name+'_duvet',cx+(0.2 if head=='W' else -0.2 if head=='E' else 0),cy+(0.2 if head=='S' else -0.2 if head=='N' else 0),0.5,(w-0.4) if head in 'WE' else w,(d-0.4) if head in 'NS' else d,0.07,'linen',0.035)
    if head=='W': box(name+'_head',X0+0.05,cy,0.08,0.1,d+0.2,1.15,'fabric2',0.04); pil=[(X0+0.35,cy-d/4,0.35,d/2-0.1),(X0+0.35,cy+d/4,0.35,d/2-0.1)]; ns=[(X0+0.25,Y0-0.35),(X0+0.25,Y1+0.35)]
    elif head=='E': box(name+'_head',X1-0.05,cy,0.08,0.1,d+0.2,1.15,'fabric2',0.04); pil=[(X1-0.35,cy-d/4,0.35,d/2-0.1),(X1-0.35,cy+d/4,0.35,d/2-0.1)]; ns=[(X1-0.25,Y0-0.35),(X1-0.25,Y1+0.35)]
    elif head=='N': box(name+'_head',cx,Y1-0.05,0.08,w+0.2,0.1,1.15,'fabric2',0.04); pil=[(cx-w/4,Y1-0.35,w/2-0.1,0.35),(cx+w/4,Y1-0.35,w/2-0.1,0.35)]; ns=[(X0-0.35,Y1-0.25),(X1+0.35,Y1-0.25)]
    else: box(name+'_head',cx,Y0+0.05,0.08,w+0.2,0.1,1.15,'fabric2',0.04); pil=[(cx-w/4,Y0+0.35,w/2-0.1,0.35),(cx+w/4,Y0+0.35,w/2-0.1,0.35)]; ns=[(X0-0.35,Y0+0.25),(X1+0.35,Y0+0.25)]
    for i,(px,py,pw,pd) in enumerate(pil): box(f'{name}_pillow{i}',px,py,0.55,pw,pd,0.14,'linen',0.06)
    for i,(nx,ny) in enumerate(ns):
        box(f'{name}_ns{i}',nx,ny,0,0.45,0.4,0.5,'walnut',0.01)
        cyl(f'{name}_lampbase{i}',nx,ny,0.5,0.06,0.3,'brass'); cyl(f'{name}_lampshade{i}',nx,ny,0.78,0.14,0.22,'linen')
def plant(name,cx,cy,h=1.3):
    cyl(name+'_pot',cx,cy,0,0.2,0.4,'pot')
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3,radius=0.38,location=(cx,cy,0.4+h*0.55))
    o=bpy.context.active_object; o.name=name+'_leaves'; o.scale=(1,1,h/0.76*0.6)
    d=o.modifiers.new('Disp','DISPLACE'); t=bpy.data.textures.new(name+'_tex','CLOUDS'); t.noise_scale=0.15; d.texture=t; d.strength=0.25
    o.data.materials.append(M['plant']); [c.objects.unlink(o) for c in o.users_collection]; col.objects.link(o)
def pendant(name,cx,cy,z=2.35,r=0.22):
    cyl(name+'_cord',cx,cy,z+0.1,0.004,3.3-z-0.1,'metal',8)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r,location=(cx,cy,z)); o=bpy.context.active_object; o.name=name+'_globe'
    m=bpy.data.materials.get('Opal glow') or simple('Opal glow',(1,0.9,0.75),0.3)
    bs=m.node_tree.nodes.get('Principled BSDF')
    if bs: bs.inputs['Emission Color'].default_value=(1,0.82,0.6,1); bs.inputs['Emission Strength'].default_value=6
    o.data.materials.append(m); [c.objects.unlink(o) for c in o.users_collection]; col.objects.link(o)

# ================= LIVING (x625-925, y30-625)
rect('Living_rug',690,120,915,445,0,0.012,'rug',0.003)
sofa('Living_sofa',858,140,918,420,'W')
sofa('Living_sofa2',700,128,858,186,'S')
cyl('Living_coffee',P(770,290)[0],P(770,290)[1],0,0.48,0.36,'walnut')
cyl('Living_coffee_top',P(770,290)[0],P(770,290)[1],0.36,0.5,0.03,'stone')
cyl('Living_side',P(705,330)[0],P(705,330)[1],0,0.22,0.5,'brass')
rect('Living_tvunit',628,200,668,420,0,0.45,'walnut')
tv=rect('Living_tv',632,230,640,390,1.0,0.9,'screen',0.005)
rect('Living_sideboard',675,588,870,622,0,0.75,'walnut')
for i,x in enumerate((725,820)):
    chair(f'Living_arm{i}',*P(x,470),math.pi)
plant('Living_plant',*P(895,590),1.5); plant('Living_plant2',*P(655,60),1.1)
pendant('Living_pendant',*P(770,290),2.5,0.3)
# ================= KITCHEN (x345-625, y165-493)
rect('Kitchen_tall',575,168,622,300,0,2.6,'lacq',0.004)
rect('Kitchen_base',575,300,622,488,0,0.88,'lacq',0.004)
rect('Kitchen_top',570,300,622,488,0.88,0.04,'stone',0.004)
rect('Kitchen_upper',597,320,622,488,1.55,0.75,'lacq',0.004)
rect('Kitchen_hob',580,395,600,440,0.92,0.006,'screen',0.002)
cyl('Kitchen_sink_tap',P(588,345)[0],P(588,345)[1],0.92,0.012,0.32,'brass',16)
rect('Kitchen_table',410,270,475,435,0.72,0.04,'oak',0.01)
for i,y in enumerate((295,410)):
    for j,x in enumerate((420,465)): box(f'Kitchen_tleg{i}{j}',*P(x,y),0,0.05,0.05,0.72,'metal',0.004)
for i,y in enumerate((300,352,405)):
    chair(f'Kitchen_chairL{i}',*P(390,y),-math.pi/2,'fabric2'); chair(f'Kitchen_chairR{i}',*P(495,y),math.pi/2,'fabric2')
for i,y in enumerate((310,395)): pendant(f'Kitchen_pend{i}',*P(442,y),2.2,0.16)
# ================= BEDROOM 1 (x55-340, y165-490)
bed('Bed1',65,250,225,400,'W')
rect('Bed1_dresser',300,180,338,330,0,0.8,'walnut')
plant('Bed1_plant',*P(300,460),1.0)
rect('Bed1_rug',150,215,290,440,0,0.01,'rug',0.003)
# ================= BEDROOM 2 (x55-320, y870-1220)
bed('Bed2',60,960,230,1110,'W')
rect('Bed2_wardrobe',275,815,320,965,0,2.6,'lacq',0.004)
rect('Bed2_desk',230,1175,315,1215,0.74,0.04,'oak',0.01)
chair('Bed2_chair',*P(272,1150),0,'fabric')
rect('Bed2_rug',140,930,280,1140,0,0.01,'rug',0.003)
# ================= WARDROBES / ENTRY / CORRIDOR
rect('Ward292_shelves',290,500,322,636,0,2.6,'oak',0.004)
rect('Ward328_A',330,815,372,965,0,2.6,'oak',0.004)
rect('Ward328_B',375,925,458,965,0,2.6,'oak',0.004)
rect('Corr_wardrobe',555,622,600,772,0,2.7,'lacq',0.004)
rect('Entry_shoe',470,935,598,966,0,0.9,'walnut')
rect('Entry_mirror',470,962,598,966,1.0,1.6,'mirror',0.002)
rect('Entry_door',612,842,622,918,0,2.4,'walnut',0.005)
# ================= BATH (x55-190, y640-865) / SHOWER (x55-200, y495-635)
rect('Bath_tub',58,790,188,862,0,0.58,'ceramic',0.05)
rect('Bath_vanity',58,680,95,745,0.0,0.85,'walnut',0.005)
rect('Bath_basin',60,688,93,738,0.85,0.08,'ceramic',0.02)
rect('Bath_mirror',55,688,58,738,1.05,0.9,'mirror',0.002)
rect('Bath_wc',150,690,185,740,0,0.4,'ceramic',0.08)
rect('Shower_tray',58,500,118,560,0,0.04,'ceramic',0.01)
rect('Shower_glass',118,500,121,560,0.04,2.0,'glass',0.0)
cyl('Shower_head',*P(65,530),2.05,0.12,0.02,'brass')
rect('Shower_wc',140,590,175,632,0,0.4,'ceramic',0.08)
rect('Shower_vanity',58,575,95,630,0,0.85,'walnut',0.005)
# ================= BALCONY
chair('Balc_chair1',*P(360,80),math.pi*0.85,'fabric'); cyl('Balc_table',*P(430,85),0,0.25,0.55,'metal'); plant('Balc_plant',*P(520,60),1.0)
# shading
for o in col.objects:
    if o.type=='MESH':
        for p in o.data.polygons: p.use_smooth=False
print('furnished', len(col.objects))
