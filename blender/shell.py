import bpy, bmesh, json
D=json.loads(DATA)
CH=3.3
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
sc=bpy.context.scene; sc.unit_settings.system='METRIC'
col=bpy.data.collections.get('Apartment') or bpy.data.collections.new('Apartment')
if col.name not in sc.collection.children: sc.collection.children.link(col)
def mat(name,col,rough=0.6,**kw):
    m=bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes=True
    b=m.node_tree.nodes.get('Principled BSDF'); b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=rough
    for k,v in kw.items(): b.inputs[k].default_value=v
    return m
def obj(name,boxes,m):
    me=bpy.data.meshes.new(name); bm=bmesh.new()
    for (x0,y0,x1,y1,z0,z1) in boxes:
        x0,x1=min(x0,x1),max(x0,x1); y0,y1=min(y0,y1),max(y0,y1)
        v=[bm.verts.new(p) for p in [(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]]
        for f in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]: bm.faces.new([v[i] for i in f])
    bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=0.0005)
    bm.to_mesh(me); bm.free()
    o=bpy.data.objects.new(name,me); col.objects.link(o); o.data.materials.append(m); return o
M_wall=mat('Plaster',(0.86,0.84,0.80),0.85)
M_ceil=mat('Ceiling',(0.92,0.92,0.91),0.9)
M_oak=mat('Oak',(0.55,0.39,0.25),0.45)
M_tile=mat('Stone tile',(0.78,0.76,0.72),0.25)
M_deck=mat('Balcony tile',(0.55,0.53,0.50),0.6)
M_glass=mat('Glass',(1,1,1),0.0,**{'Transmission Weight':1.0,'IOR':1.45})
M_frame=mat('Frame graphite',(0.06,0.06,0.065),0.4,Metallic=0.6)
obj('Walls',[(*r,0,CH) for r in D['walls']],M_wall)
obj('DoorHeaders',[(*r,2.4,CH) for r in D['hdr']],M_wall)
obj('Floor',[(*r,-0.05,0) for r in D['floor_main']],M_oak)
obj('Floor_Bath',[(*r,-0.05,0.005) for r in D['floor_bath']],M_tile)
obj('Floor_Balcony',[(*r,-0.05,0) for r in D['floor_bal']],M_deck)
obj('Ceiling',[(*r,CH,CH+0.05) for r in D['ceil']],M_ceil)
wb=[];gl=[];fr=[]
for k,(kind,x0,y0,x1,y1) in D['open'].items():
    if kind=='entry': wb.append((x0,y0,x1,y1,2.4,CH)); continue
    sill=0.0 if kind in('balcony',) else 0.2; top=3.1
    wb+= [(x0,y0,x1,y1,top,CH)]+([(x0,y0,x1,y1,0,sill)] if sill>0 else [])
    horiz=abs(x1-x0)>abs(y1-y0)
    if horiz:
        ym=(y0+y1)/2; gl.append((x0,ym-0.01,x1,ym+0.01,sill,top))
        fr+=[(x0,ym-0.04,x1,ym+0.04,sill,sill+0.05),(x0,ym-0.04,x1,ym+0.04,top-0.05,top),(x0,ym-0.04,x0+0.05,ym+0.04,sill,top),(x1-0.05,ym-0.04,x1,ym+0.04,sill,top)]
        n=max(1,round(abs(x1-x0)/1.3)); 
        for i in range(1,n): xm=x0+(x1-x0)*i/n; fr.append((xm-0.025,ym-0.04,xm+0.025,ym+0.04,sill,top))
    else:
        xm=(x0+x1)/2; gl.append((xm-0.01,y0,xm+0.01,y1,sill,top))
        fr+=[(xm-0.04,y0,xm+0.04,y1,sill,sill+0.05),(xm-0.04,y0,xm+0.04,y1,top-0.05,top)]
obj('WindowWalls',wb,M_wall); obj('Glass',gl,M_glass); obj('Frames',fr,M_frame)
# world + sun
w=sc.world or bpy.data.worlds.new('World'); sc.world=w; w.use_nodes=True; nt=w.node_tree
bg=nt.nodes.get('Background')
try:
    sky=nt.nodes.new('ShaderNodeTexSky')
    for t in ('NISHITA','MULTIPLE_SCATTERING','SINGLE_SCATTERING','HOSEK_WILKIE'):
        try: sky.sky_type=t; break
        except Exception: pass
    sky.sun_elevation=0.45; sky.sun_rotation=2.6
    nt.links.new(sky.outputs[0],bg.inputs[0]); bg.inputs[1].default_value=0.35
except Exception as e: print('sky fail',e)
sd=bpy.data.lights.new('Sun','SUN'); sd.energy=3.5; sd.angle=0.02; sd.color=(1,0.93,0.82)
so=bpy.data.objects.new('Sun',sd); col.objects.link(so); so.rotation_euler=(1.05,0,2.6)
print('ok', len(D['walls']), [o.name for o in col.objects])
