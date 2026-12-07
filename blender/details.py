import bpy, math, json
S=0.0259
def P(x,y): return ((x/2-243.5)*S, -(y/2-314)*S)
col=bpy.data.collections['Furniture']
for o in [o for o in col.objects if o.name.startswith(('Curtain','Art','Skirt'))]: bpy.data.objects.remove(o,do_unlink=True)
def mat(n,c,r=0.6,**kw):
    m=bpy.data.materials.get(n) or bpy.data.materials.new(n); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*c,1); b.inputs['Roughness'].default_value=r
    for k,v in kw.items(): b.inputs[k].default_value=v
    return m
sheer=mat('Curtain sheer',(0.92,0.90,0.86),0.9,**{'Transmission Weight':0.55,'Sheen Weight':0.5})
heavy=mat('Curtain linen',(0.55,0.50,0.43),0.95,**{'Sheen Weight':0.6})
frame=mat('Art frame',(0.03,0.03,0.03),0.4)
def link(o):
    for c in o.users_collection: c.objects.unlink(o)
    col.objects.link(o)
def curtain(name,x0,x1,y,inward,m,width,h=3.1):
    # wavy panel along X at given y, hanging from ceiling
    bpy.ops.mesh.primitive_plane_add(size=1,location=((x0+x1)/2,y+inward*0.12,0.02+h/2))
    o=bpy.context.active_object; o.name=name; o.rotation_euler=(math.pi/2,0,0); o.scale=(abs(x1-x0),h,1)
    bpy.ops.object.transform_apply(rotation=True,scale=True)
    sub=o.modifiers.new('Sub','SUBSURF'); sub.subdivision_type='SIMPLE'; sub.levels=6; sub.render_levels=6
    w=o.modifiers.new('Wave','WAVE'); w.use_normal=True; w.use_x=True; w.use_y=False; w.height=0.04; w.width=0.06; w.narrowness=1.2; w.speed=0
    w.start_position_x=0; w.time_offset=-1000
    so=o.modifiers.new('Solid','SOLIDIFY'); so.thickness=0.004
    o.data.materials.append(m); link(o); return o
D=json.loads(open(r"C:\Users\murat\Videos\hyde-park-apartment\scripts\shell_full.py",encoding="utf-8").read().split("\n",1)[0][5:].strip("'"))
for k,(kind,x0,y0,x1,y1) in D['open'].items():
    if kind not in ('window','balcony'): continue
    yc=(y0+y1)/2; inward=-1 if yc>0 else 1
    yface=(min(y0,y1) if inward<0 else max(y0,y1))
    a,b=min(x0,x1),max(x0,x1)
    curtain(f'Curtain_sheer_{k}',a-0.15,b+0.15,yface,inward,sheer,b-a)
    curtain(f'Curtain_L_{k}',a-0.45,a+0.15,yface+inward*0.08,inward,heavy,0.6)
    curtain(f'Curtain_R_{k}',b-0.15,b+0.45,yface+inward*0.08,inward,heavy,0.6)
# art: (name, centre plan px, wall axis, normal sign, w, h, colours)
arts=[('Art_living',(918,280),'x',-1,1.6,1.0,[(0.55,0.35,0.22),(0.12,0.14,0.18),(0.8,0.75,0.65)]),
      ('Art_bed1',(57,325),'x',1,1.2,0.8,[(0.2,0.28,0.3),(0.75,0.7,0.6),(0.5,0.4,0.3)]),
      ('Art_bed2',(57,1035),'x',1,1.0,0.7,[(0.6,0.5,0.35),(0.85,0.8,0.7),(0.25,0.3,0.25)]),
      ('Art_corr',(470,775),'y',-1,0.9,1.2,[(0.15,0.15,0.17),(0.7,0.6,0.45),(0.9,0.88,0.84)])]
import random; random.seed(7)
for n,(px,py),axis,sgn,w,h,cols in arts:
    cx,cy=P(px,py); z=1.15 if 'bed' not in n else 1.35
    sx,sy=(0.03,w) if axis=='x' else (w,0.03)
    bpy.ops.mesh.primitive_cube_add(size=1,location=(cx+sgn*0.02*(axis=='x'),cy+sgn*0.02*(axis=='y'),z+h/2)); f=bpy.context.active_object; f.name=n+'_frame'; f.scale=(sx,sy,h); f.data.materials.append(frame); link(f)
    # abstract composition: 3 colour blocks
    for i,c in enumerate(cols):
        m=mat(f'{n}_c{i}',c,0.8)
        bw=w*random.uniform(0.25,0.5); bh=h*random.uniform(0.3,0.6)
        ox=random.uniform(-w/2+bw/2+0.05,w/2-bw/2-0.05); oz=random.uniform(-h/2+bh/2+0.05,h/2-bh/2-0.05)
        loc=(cx+sgn*0.04,cy+ox,z+h/2+oz) if axis=='x' else (cx+ox,cy+sgn*0.04,z+h/2+oz)
        bpy.ops.mesh.primitive_cube_add(size=1,location=loc); q=bpy.context.active_object; q.name=f'{n}_blk{i}'
        q.scale=(0.01,bw,bh) if axis=='x' else (bw,0.01,bh); q.data.materials.append(m); link(q)
    bpy.ops.mesh.primitive_cube_add(size=1,location=(cx+sgn*0.035*(axis=='x'),cy+sgn*0.035*(axis=='y'),z+h/2)); pp=bpy.context.active_object; pp.name=n+'_paper'
    pp.scale=(0.005,w-0.06,h-0.06) if axis=='x' else (w-0.06,0.005,h-0.06); pp.data.materials.append(mat('Art paper',(0.86,0.84,0.8),0.9)); link(pp)
# skirting: thin dark-ish strip using wall mesh inset trick -> boolean-free: solidify inward copy of walls limited to 8cm height
w=bpy.data.objects['Walls']
sk=w.copy(); sk.data=w.data.copy(); sk.name='Skirting'; link(sk)
import bmesh
bm=bmesh.new(); bm.from_mesh(sk.data)
geom=[v for v in bm.verts]
for v in bm.verts:
    if v.co.z>0.5: v.co.z=0.09
bmesh.ops.scale(bm,vec=(1,1,1),verts=geom)
bm.to_mesh(sk.data); bm.free()
sm=mat('Skirting white',(0.85,0.84,0.81),0.4)
sk.data.materials.clear(); sk.data.materials.append(sm)
d=sk.modifiers.new('Push','DISPLACE'); d.strength=0.012; d.mid_level=0
print('details ok')
