import bpy, bmesh, json
D=json.loads(open(r"C:\Users\murat\Videos\hyde-park-apartment\scripts\shell_full.py",encoding="utf-8").read().split("\n",1)[0][5:].strip("'"))
CH=3.3
def norm(r): x0,y0,x1,y1=r; return (min(x0,x1),min(y0,y1),max(x0,x1),max(y0,y1))
cuts=[]
for k,(kind,x0,y0,x1,y1) in D['open'].items():
    if kind=='glass': continue
    a,b,c,d=norm((x0,y0,x1,y1))
    if (c-a)>(d-b): cuts.append((a+0.005,b-0.4,c-0.005,d+0.4))
    else: cuts.append((a-0.4,b+0.005,c+0.4,d-0.005))
def subtract(r,o):
    x0,y0,x1,y1=r; a,b,c,d=o
    if a>=x1 or c<=x0 or b>=y1 or d<=y0: return [r]
    out=[]
    if x0<a: out.append((x0,y0,a,y1))
    if c<x1: out.append((c,y0,x1,y1))
    ix0,ix1=max(x0,a),min(x1,c)
    if y0<b: out.append((ix0,y0,ix1,b))
    if d<y1: out.append((ix0,d,ix1,y1))
    return [q for q in out if q[2]-q[0]>1e-4 and q[3]-q[1]>1e-4]
rects=[norm(r) for r in D['walls']]
for o in cuts:
    nr=[]
    for r in rects: nr+=subtract(r,o)
    rects=nr
def build(name,boxes):
    me=bpy.data.meshes.new(name); bm=bmesh.new()
    for (x0,y0,x1,y1,z0,z1) in boxes:
        v=[bm.verts.new(p) for p in [(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]]
        for f in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]: bm.faces.new([v[i] for i in f])
    bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=0.0005)
    bm.to_mesh(me); bm.free(); return me
w=bpy.data.objects['Walls']; mat=w.active_material
old=w.data; w.data=build('Walls',[(*r,0,CH) for r in rects]); w.data.materials.append(mat); w.modifiers.clear()
sk=bpy.data.objects['Skirting']; smat=sk.active_material
sk.data=build('Skirting',[(*r,0,0.09) for r in rects]); sk.data.materials.append(smat)
sk.modifiers.clear(); d=sk.modifiers.new('Push','DISPLACE'); d.strength=0.012; d.mid_level=0
c=bpy.data.objects.get('WinCutter')
if c: bpy.data.objects.remove(c,do_unlink=True)
print('walls rebuilt', len(rects))
