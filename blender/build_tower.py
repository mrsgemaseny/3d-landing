# Low-detail residential tower around the detailed apartment (floor index 0, z 0..3.3).
# Everything lives in collection "Tower"; rebuild-safe (deletes the old collection first).
import bpy, bmesh, math, random
random.seed(7)

X0, X1, Y0, Y1 = -17.7, 5.9, -7.83, 7.99
FH = 3.3
KMIN, KMAX = -6, 5            # 12 floors, ours is k=0
G = KMIN * FH                 # ground level

old = bpy.data.collections.get('Tower')
if old:
    for o in list(old.objects): bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.collections.remove(old)
TC = bpy.data.collections.new('Tower'); bpy.context.scene.collection.children.link(TC)

def mat(name, col, rough=0.8, metal=0.0, emis=None, es=0.0, ior=1.45, trans=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True; b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal; b.inputs['IOR'].default_value = ior
    b.inputs['Transmission Weight'].default_value = trans
    if emis: b.inputs['Emission Color'].default_value = (*emis, 1); b.inputs['Emission Strength'].default_value = es
    return m

M = dict(
    facade=mat('T_facade', (0.80, 0.76, 0.69), 0.85),
    accent=mat('T_accent', (0.20, 0.21, 0.23), 0.6),
    band=mat('T_band', (0.93, 0.92, 0.90), 0.7),
    glass=mat('T_glass', (0.035, 0.05, 0.065), 0.06, ior=1.5),
    glasslit=mat('T_glass_lit', (0.05, 0.05, 0.05), 0.15, emis=(1.0, 0.78, 0.5), es=1.6),
    frame=mat('T_frame', (0.12, 0.12, 0.13), 0.5, 0.6),
    corr_wall=mat('T_corr_wall', (0.86, 0.84, 0.80), 0.8),
    corr_floor=mat('T_corr_floor', (0.42, 0.40, 0.38), 0.35),
    steel=mat('T_steel', (0.55, 0.56, 0.58), 0.3, 0.9),
    ceil=mat('T_ceil', (0.92, 0.92, 0.91), 0.9),
    grass=mat('T_grass', (0.16, 0.25, 0.09), 0.95),
    asphalt=mat('T_asphalt', (0.06, 0.06, 0.065), 0.85),
    paving=mat('T_paving', (0.50, 0.48, 0.45), 0.8),
    bark=mat('T_bark', (0.16, 0.11, 0.07), 0.9),
    leaf=mat('T_leaf', (0.10, 0.22, 0.06), 0.8),
    neigh=mat('T_neigh', (0.70, 0.70, 0.72), 0.85),
    car1=mat('T_car1', (0.55, 0.56, 0.58), 0.25, 0.7),
    car2=mat('T_car2', (0.05, 0.05, 0.06), 0.25, 0.5),
    car3=mat('T_car3', (0.60, 0.08, 0.06), 0.3, 0.4),
    panel=mat('T_panel', (0.40, 0.25, 0.15), 0.6),
    lamp=mat('T_lamp', (1, 1, 1), 0.5, emis=(1.0, 0.92, 0.82), es=12.0),
)

class Builder:
    def __init__(self, name):
        self.name = name; self.bm = bmesh.new(); self.mats = []
    def mi(self, m):
        if m not in self.mats: self.mats.append(m)
        return self.mats.index(m)
    def box(self, x0, y0, z0, x1, y1, z1, m, skip=()):
        if x1 < x0: x0, x1 = x1, x0
        if y1 < y0: y0, y1 = y1, y0
        bm = self.bm; idx = self.mi(m)
        v = [bm.verts.new(p) for p in [(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]]
        faces = dict(b=(0,3,2,1), t=(4,5,6,7), s=(0,1,5,4), e=(1,2,6,5), n=(2,3,7,6), w=(3,0,4,7))
        for k, f in faces.items():
            if k in skip: continue
            bm.faces.new([v[i] for i in f]).material_index = idx
    def quad(self, pts, m):
        f = self.bm.faces.new([self.bm.verts.new(p) for p in pts]); f.material_index = self.mi(m)
    def cyl(self, x, y, z0, z1, r, m, seg=8):
        idx = self.mi(m)
        ret = bmesh.ops.create_cone(self.bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=z1 - z0)
        for vv in ret['verts']: vv.co.x += x; vv.co.y += y; vv.co.z += (z0 + z1) / 2
        for f in {f for vv in ret['verts'] for f in vv.link_faces}: f.material_index = idx
    def blob(self, x, y, z, r, m, sub=1):
        idx = self.mi(m)
        ret = bmesh.ops.create_icosphere(self.bm, subdivisions=sub, radius=r)
        for vv in ret['verts']:
            vv.co.x = vv.co.x * random.uniform(0.85, 1.15) + x; vv.co.y = vv.co.y * random.uniform(0.85, 1.15) + y
            vv.co.z = vv.co.z * random.uniform(0.8, 1.1) + z
        for f in {f for vv in ret['verts'] for f in vv.link_faces}: f.material_index = idx
    def done(self, smooth=False):
        me = bpy.data.meshes.new(self.name); self.bm.to_mesh(me); self.bm.free()
        for m in self.mats: me.materials.append(m)
        ob = bpy.data.objects.new(self.name, me); TC.objects.link(ob)
        return ob

# --- facade helpers: windows along a face, with per-floor slab bands
def windows_on_face(B, face, a0, a1, z0, lit_p=0.12, step=3.1, width=1.7, sill=0.75, top=2.75, holes=(), panels=True):
    """face in {'s','n','e','w'}; a0..a1 = span along the face; windows protrude 4 cm."""
    n = max(1, int((a1 - a0) // step)); pad = ((a1 - a0) - n * step) / 2
    for i in range(n):
        c = a0 + pad + step * (i + 0.5)
        if any(h0 - 0.3 < c < h1 + 0.3 for h0, h1 in holes): continue
        w0, w1 = c - width / 2, c + width / 2; za, zb = z0 + sill, z0 + top
        m = M['glasslit'] if random.random() < lit_p else M['glass']
        d = 0.04
        if face == 's':  B.box(w0, Y0 - d, za, w1, Y0, zb, m); B.box(w0 - .06, Y0 - d - .02, za - .06, w1 + .06, Y0 - .005, za, M['frame'])
        if face == 'n':  B.box(w0, Y1, za, w1, Y1 + d, zb, m); B.box(w0 - .06, Y1 + .005, za - .06, w1 + .06, Y1 + d + .02, za, M['frame'])
        if face == 'e':  B.box(X1, w0, za, X1 + d, w1, zb, m); B.box(X1 + .005, w0 - .06, za - .06, X1 + d + .02, w1 + .06, za, M['frame'])
        if face == 'w':  B.box(X0 - d, w0, za, X0, w1, zb, m); B.box(X0 - d - .02, w0 - .06, za - .06, X0 - .005, w1 + .06, za, M['frame'])
        if panels and i % 2 == 0 and i < n - 1:
            p0, p1, pz0, pz1, q = c + step / 2 - 0.42, c + step / 2 + 0.42, z0 + 0.12, z0 + FH - 0.12, 0.03
            if face == 's': B.box(p0, Y0 - q, pz0, p1, Y0, pz1, M['panel'])
            if face == 'n': B.box(p0, Y1, pz0, p1, Y1 + q, pz1, M['panel'])
            if face == 'e': B.box(X1, p0, pz0, X1 + q, p1, pz1, M['panel'])
            if face == 'w': B.box(X0 - q, p0, pz0, X0, p1, pz1, M['panel'])

B = Builder('Tower_shell')
for k in range(KMIN, KMAX + 1):
    z0 = k * FH
    if k == 0:
        # our floor: only the neighbour blocks are solid, the apartment and the landing stay open
        B.box(X0, Y0, 0.0, -5.83, Y1, FH, M['facade'])
        windows_on_face(B, 's', X0, -5.83, 0.0); windows_on_face(B, 'n', X0, -5.83, 0.0); windows_on_face(B, 'w', Y0, Y1, 0.0)
        B.box(-1.95, Y0, 0.0, X1, -4.62, FH, M['facade'])
        windows_on_face(B, 's', -1.95, X1, 0.0); windows_on_face(B, 'e', Y0, -4.62, 0.0, step=2.9)
        # cladding over the apartment's exterior walls (east + south), with the kids-room window kept open
        B.box(X1 - 0.005, -0.18, 0.0, X1 + 0.03, Y1, FH, M['facade'], skip=('w',))
        B.box(-5.83, Y0 - 0.03, 0.0, -4.80, Y0 + 0.005, FH, M['facade'], skip=('n',))
        B.box(-2.76, Y0 - 0.03, 0.0, -1.95, Y0 + 0.005, FH, M['facade'], skip=('n',))
        B.box(-4.80, Y0 - 0.03, 3.1, -2.76, Y0 + 0.005, FH, M['facade'], skip=('n',))
        continue
    zb = z0 + (0.0 if k != -1 else -0.02)
    zt = z0 + FH + (0.0 if k != 1 else 0.06)
    if k == 1: zb = z0 + 0.06          # stay clear of the apartment ceiling
    if k == -1: zt = z0 + FH - 0.02    # stay under the apartment floor
    B.box(X0, Y0, zb, X1, Y1, zt, M['facade'])
    if k == KMIN:
        # ground floor: big glazing + entrance on the east face under the landing stack
        for face, a0, a1 in (('s', X0, X1), ('n', X0, X1), ('w', Y0, Y1)):
            windows_on_face(B, face, a0, a1, z0, lit_p=0.3, step=4.2, width=3.4, sill=0.35, top=2.9, panels=False)
        windows_on_face(B, 'e', Y0, Y1, z0, lit_p=0.3, step=4.2, width=3.4, sill=0.35, top=2.9, holes=[(-4.4, -1.6)], panels=False)
        B.box(X1, -4.2, z0, X1 + 0.05, -1.8, z0 + 2.6, M['glass'])
        B.box(X1, -4.6, z0 + 2.8, X1 + 2.4, -1.4, z0 + 3.0, M['accent'])          # canopy
        B.box(X1 + 2.2, -4.5, z0, X1 + 2.3, -4.4, z0 + 2.8, M['steel']); B.box(X1 + 2.2, -1.6, z0, X1 + 2.3, -1.5, z0 + 2.8, M['steel'])
    else:
        for face, a0, a1 in (('s', X0, X1), ('n', X0, X1), ('w', Y0, Y1), ('e', Y0, Y1)):
            windows_on_face(B, face, a0, a1, z0, step=(2.9 if face in 'ew' else 3.1))
# slab bands at every floor line + vertical accent pilasters
for k in range(KMIN + 1, KMAX + 2):
    z = k * FH
    if k == 0:  # the band under our floor must not cut into the landing window / apartment
        B.box(X0 - .08, Y0 - .08, z - .22, X1 + .08, Y0 + .02, z - .02, M['band']); B.box(X0 - .08, Y1 - .02, z - .22, X1 + .08, Y1 + .08, z - .02, M['band'])
        B.box(X0 - .08, Y0, z - .22, X0 + .02, Y1, z - .02, M['band']); B.box(X1 - .02, Y0, z - .22, X1 + .08, Y1, z - .02, M['band'])
        continue
    if k == 1:
        za, zb = z + 0.06, z + 0.26
    else:
        za, zb = z - 0.12, z + 0.12
    B.box(X0 - .08, Y0 - .08, za, X1 + .08, Y0 + .02, zb, M['band']); B.box(X0 - .08, Y1 - .02, za, X1 + .08, Y1 + .08, zb, M['band'])
    B.box(X0 - .08, Y0, za, X0 + .02, Y1, zb, M['band']); B.box(X1 - .02, Y0, za, X1 + .08, Y1, zb, M['band'])
for x in (X0, -11.8, -5.85, 0.0):
    B.box(x - .25, Y0 - .12, G, x + .25, Y0 + .02, KMAX * FH + FH, M['accent']); B.box(x - .25, Y1 - .02, G, x + .25, Y1 + .12, KMAX * FH + FH, M['accent'])
for y in (Y0, 0.0, Y1):
    B.box(X0 - .12, y - .25, G, X0 + .02, y + .25, KMAX * FH + FH, M['accent'])
B.box(X1 - .02, Y1 - .25, G, X1 + .12, Y1 + .25, KMAX * FH + FH, M['accent']); B.box(X1 - .02, Y0 - .25, G, X1 + .12, Y0 + .25, KMAX * FH + FH, M['accent'])
# roof: parapet + machine rooms
RT = (KMAX + 1) * FH
B.box(X0 - .1, Y0 - .1, RT, X1 + .1, Y0 + .2, RT + 1.0, M['accent']); B.box(X0 - .1, Y1 - .2, RT, X1 + .1, Y1 + .1, RT + 1.0, M['accent'])
B.box(X0 - .1, Y0, RT, X0 + .2, Y1, RT + 1.0, M['accent']); B.box(X1 - .2, Y0, RT, X1 + .1, Y1, RT + 1.0, M['accent'])
B.box(-2.0, -5.0, RT, 3.5, -0.5, RT + 2.6, M['facade']); B.box(-14.0, 1.0, RT, -10.5, 5.0, RT + 2.2, M['facade'])
for i in range(6): B.box(-9 + i * 1.6, 3.5, RT, -8.2 + i * 1.6, 4.5, RT + 0.9, M['steel'])
B.done()

# --- landing (лестничная площадка) in front of our door, entered through a corridor window on the east facade
L = Builder('Landing')
LX0, LX1, LY0, LY1 = 1.80, X1, -4.62, -0.20
L.box(LX0, LY0, -0.02, LX1, LY1, 0.0, M['corr_floor'], skip=('b',))
L.box(LX0, LY0, FH - 0.02, LX1, LY1, FH + 0.04, M['ceil'], skip=('t',))
WY0, WY1, WZ0, WZ1 = -3.95, -2.55, 0.55, 2.75          # open window, camera flies through its centre (y=-3.25, z=1.55)
L.box(LX1 - 0.25, LY0, 0.0, LX1, WY0, FH, M['corr_wall']); L.box(LX1 - 0.25, WY1, 0.0, LX1, LY1, FH, M['corr_wall'])
L.box(LX1 - 0.25, WY0, 0.0, LX1, WY1, WZ0, M['corr_wall']); L.box(LX1 - 0.25, WY0, WZ1, LX1, WY1, FH, M['corr_wall'])
L.box(LX1 - 0.27, WY0 - .06, WZ0 - .04, LX1 + .03, WY1 + .06, WZ0, M['frame'])          # sill
L.box(LX1 + .0, WY0 - .06, WZ0, LX1 + .04, WY0, WZ1, M['frame']); L.box(LX1, WY1, WZ0, LX1 + .04, WY1 + .06, WZ1, M['frame'])
L.box(LX1, WY0 - .06, WZ1, LX1 + .04, WY1 + .06, WZ1 + .06, M['frame'])
L.box(LX0, LY0, 0.0, LX1, LY0 + 0.02, FH, M['corr_wall'], skip=('s',))                  # south wall skin
for i, ex in enumerate((2.6, 4.2)):                                                     # two elevators
    L.box(ex - 0.6, LY0 + 0.02, 0.0, ex + 0.6, LY0 + 0.07, 2.25, M['steel'])
    L.box(ex - 0.68, LY0 + 0.02, 2.25, ex + 0.68, LY0 + 0.09, 2.38, M['accent'])
    L.box(ex - 0.003, LY0 + 0.07, 0.0, ex + 0.003, LY0 + 0.075, 2.25, M['accent'])
L.box(1.80, -3.88, 0.0, 1.86, -3.76, 2.5, M['frame']); L.box(1.80, -2.78, 0.0, 1.86, -2.66, 2.5, M['frame'])  # door casing
L.box(1.80, -3.88, 2.4, 1.86, -2.66, 2.5, M['frame'])
L.box(LX0 + 0.2, LY1 - 0.3, FH - 0.05, LX0 + 3.2, LY1 - 0.15, FH - 0.03, M['lamp'])
L.box(LX0 + 0.2, LY0 + 0.15, FH - 0.05, LX0 + 3.2, LY0 + 0.3, FH - 0.03, M['lamp'])
L.done()

# --- yard and context
Y = Builder('Yard')
Y.quad([(-1500, -1500, G), (1500, -1500, G), (1500, 1500, G), (-1500, 1500, G)], M['grass'])
Y.box(-400, -26, G, 400, -18, G + 0.02, M['asphalt'])                      # street south
Y.box(16, -400, G, 24, 400, G + 0.02, M['asphalt'])                          # street east
Y.box(X1, -5.0, G, 16, -1.0, G + 0.03, M['paving'])                         # path to the entrance
Y.box(X0 - 2, Y0 - 3, G, X1 + 2.5, Y0, G + 0.03, M['paving']); Y.box(X1, Y0 - 3, G, X1 + 2.5, Y1 + 3, G + 0.03, M['paving'])
Y.box(8, -16, G, 15, 4, G + 0.025, M['asphalt'])                             # parking
for i in range(6):
    cy = -15 + i * 3.0
    if random.random() < 0.8:
        m = random.choice([M['car1'], M['car2'], M['car3'], M['car1']])
        Y.box(9.0, cy - 0.9, G + 0.25, 13.4, cy + 0.9, G + 0.95, m); Y.box(10.2, cy - 0.8, G + 0.95, 12.4, cy + 0.8, G + 1.45, M['glass'])
trees = [(-24 + i * 4.5, -13.5) for i in range(9)] + [(10.5, 8 + i * 4.5) for i in range(5)] + [(-22, -2 + i * 5) for i in range(3)] + [(-6, 12), (-12, 13), (0, 12.5)]
for tx, ty in trees:
    h = random.uniform(5, 7.5)
    Y.cyl(tx, ty, G, G + h * 0.45, 0.16, M['bark'], 6)
    Y.blob(tx, ty, G + h * 0.62, random.uniform(1.6, 2.2), M['leaf'])
    Y.blob(tx + 0.5, ty - 0.3, G + h * 0.82, random.uniform(1.0, 1.5), M['leaf'])
for lx, ly in ((7, -6), (7, 0), (7, 6), (-4, -11), (-14, -11)):
    Y.cyl(lx, ly, G, G + 4.5, 0.06, M['accent'], 6); Y.box(lx - .25, ly - .1, G + 4.4, lx + .25, ly + .1, G + 4.55, M['accent'])
Y.done()

N = Builder('Neighbours')
def tower(x0, y0, x1, y1, floors):
    N.box(x0, y0, G, x1, y1, G + floors * FH, M['neigh'])
    for k in range(floors):
        z = G + k * FH
        for xx in [x0 + 1.5 + i * 3.0 for i in range(int((x1 - x0 - 2) // 3))]:
            for yy, d in ((y0, -0.03), (y1, 0.03)):
                N.box(xx, min(yy, yy + d), z + 0.8, xx + 1.6, max(yy, yy + d), z + 2.6, M['glass'])
        for yy in [y0 + 1.5 + i * 3.0 for i in range(int((y1 - y0 - 2) // 3))]:
            for xx, d in ((x0, -0.03), (x1, 0.03)):
                N.box(min(xx, xx + d), yy, z + 0.8, max(xx, xx + d), yy + 1.6, z + 2.6, M['glass'])
    N.box(x0 - .1, y0 - .1, G + floors * FH, x1 + .1, y1 + .1, G + floors * FH + 0.9, M['accent'])
tower(48, -34, 64, -16, 8); tower(-80, -22, -56, -2, 10); tower(-24, 58, 2, 74, 11); tower(52, 42, 68, 64, 9); tower(-64, -86, -38, -66, 8); tower(70, 6, 84, 28, 7)
N.done()

# open the apartment entry door into the hallway (hinge on the north jamb)
d = bpy.data.objects['Entry_door']
if abs(d.rotation_euler.z) < 1e-4:
    from mathutils import Vector, Matrix
    hinge = Vector((1.69, -2.80, 0.0))
    d.data.transform(Matrix.Translation(-hinge)); d.location = hinge
    d.rotation_euler.z = math.radians(-92)
print('tower built', [o.name for o in TC.objects], sum(len(o.data.polygons) for o in TC.objects))

w = bpy.context.scene.world; nt = w.node_tree
if 'CamSky' not in nt.nodes:
    bg = [n for n in nt.nodes if n.type == 'BACKGROUND'][0]; out = [n for n in nt.nodes if n.type == 'OUTPUT_WORLD'][0]
    sky = nt.nodes.new('ShaderNodeTexSky'); sky.name = 'CamSkyTex'
    try: sky.sky_type = 'HOSEK_WILKIE'
    except Exception: pass
    sun = bpy.data.objects['Sun']
    import mathutils
    dv = sun.matrix_world.to_quaternion() @ mathutils.Vector((0, 0, 1))
    try: sky.sun_direction = dv
    except Exception: pass
    try: sky.turbidity = 2.6
    except Exception: pass
    bg2 = nt.nodes.new('ShaderNodeBackground'); bg2.name = 'CamSkyBG'; bg2.inputs[1].default_value = 0.55
    nt.links.new(sky.outputs[0], bg2.inputs[0])
    lp = nt.nodes.new('ShaderNodeLightPath'); mx = nt.nodes.new('ShaderNodeMixShader'); mx.name = 'CamSky'
    nt.links.new(lp.outputs['Is Camera Ray'], mx.inputs[0]); nt.links.new(bg.outputs[0], mx.inputs[1]); nt.links.new(bg2.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs['Surface'])
    print('sky types', sky.bl_rna.properties['sky_type'].enum_items.keys())
