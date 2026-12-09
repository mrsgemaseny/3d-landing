# Camera clips for the click-to-fly landing.
# intro: aerial -> lobby window -> entry door -> hall; then hall->room and room->hall for 4 rooms.
# Every clip that touches the hall starts/ends on the exact same HALL pose, so clips chain without a seam.
import json, math, heapq, numpy as np
from scipy import ndimage as nd
from scipy.interpolate import CubicSpline

S = 0.0259
FPS = 24
EYE = 1.55
LENS = 18.0
V_AVG = 0.5            # m/s average inside; trapezoid profile -> peak ~0.67 m/s

def w2m(x, y):          # world metres -> mask pixel (col,row)
    return x / S + 243.5, 314 - y / S
def m2w(c, r):
    return (c - 243.5) * S, (314 - r) * S

# ---------- occupancy: walls + tall furniture, then clearance field
M = np.load('/home/claude/apt/plan_masks.npz'); wall = M['wall'].copy(); g = M['g']
wall |= nd.binary_opening(g == 4, structure=np.ones((2, 2))); wall[270:330, 200:262] = False
tall = [(575,168,622,488),(555,690,600,772),(290,500,322,636),(330,815,372,965),(375,925,458,965),(275,815,320,965),(470,935,598,966),(628,200,668,420)]
for x0, y0, x1, y1 in tall: wall[y0//2:y1//2, x0//2:x1//2] = True
dist = nd.distance_transform_edt(~wall) * S
H_, W_ = wall.shape

def plan_path(a, b, vias=()):
    """Dijkstra on the clearance field: prefers the middle of corridors and doorways."""
    pts = [a, *vias, b]; out = []
    for p, q in zip(pts[:-1], pts[1:]):
        sc, sr = map(int, map(round, w2m(*p))); tc, tr = map(int, map(round, w2m(*q)))
        cost = 1.0 + 0.6 / np.maximum(dist, 0.05) ** 2
        cost[dist < 0.26] = 1e6
        D = np.full(wall.shape, np.inf); D[sr, sc] = 0; prev = {}
        pq = [(0.0, sr, sc)]
        nb = [(-1,0,1),(1,0,1),(0,-1,1),(0,1,1),(-1,-1,1.414),(-1,1,1.414),(1,-1,1.414),(1,1,1.414)]
        while pq:
            d, r, c = heapq.heappop(pq)
            if (r, c) == (tr, tc): break
            if d > D[r, c]: continue
            for dr, dc, w in nb:
                rr, cc = r + dr, c + dc
                if 0 <= rr < H_ and 0 <= cc < W_:
                    nd_ = d + w * cost[rr, cc]
                    if nd_ < D[rr, cc]: D[rr, cc] = nd_; prev[(rr, cc)] = (r, c); heapq.heappush(pq, (nd_, rr, cc))
        node = (tr, tc); seg = []
        while node != (sr, sc): seg.append(node); node = prev[node]
        seg.append((sr, sc)); seg.reverse()
        out += [m2w(c, r) for r, c in seg][(1 if out else 0):]
    P = np.array(out)
    # smooth the grid path, keep endpoints fixed
    for _ in range(3):
        Q = nd.gaussian_filter1d(P, 6, axis=0, mode='nearest'); Q[0], Q[-1] = P[0], P[-1]; P = Q
    return P

def resample(P, n):
    seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    s = np.linspace(0, seg[-1], n)
    return np.c_[np.interp(s, seg, P[:, 0]), np.interp(s, seg, P[:, 1])], seg[-1]

def trapezoid(n, acc=0.28):
    """arc-length fraction for n frames: ease-in, cruise, ease-out (smooth jerk at the joints)"""
    t = np.linspace(0, 1, n); v = np.ones(n)
    a = t < acc; v[a] = 0.5 - 0.5 * np.cos(np.pi * t[a] / acc)
    d = t > 1 - acc; v[d] = 0.5 - 0.5 * np.cos(np.pi * (1 - t[d]) / acc)
    s = np.cumsum(v); s -= s[0]; return s / s[-1]

def smoothstep(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)

def make_clip(P, yaw_start, yaw_end, pitch_end=-0.03, z=EYE, v=V_AVG):
    dense, L = resample(P, 2000)
    n = max(48, int(round(L / v * FPS)))
    frac = trapezoid(n)
    seg = np.linspace(0, 1, len(dense))
    xy = np.c_[np.interp(frac, seg, dense[:, 0]), np.interp(frac, seg, dense[:, 1])]
    # forward direction = look-ahead 1.1 m along the path
    ahead = np.clip(frac + 1.7 / max(L, 1e-3), 0, 1)
    la = np.c_[np.interp(ahead, seg, dense[:, 0]), np.interp(ahead, seg, dense[:, 1])]
    fwd = np.unwrap(np.arctan2(la[:, 1] - xy[:, 1], la[:, 0] - xy[:, 0]))
    t = np.linspace(0, 1, n)
    def near(a, ref): return ref + (a - ref + np.pi) % (2 * np.pi) - np.pi
    ys = near(yaw_start, fwd[0]); ye = near(yaw_end, fwd[-1])
    w0 = 1 - smoothstep(t / 0.5); w1 = smoothstep((t - 0.5) / 0.5)
    yaw = fwd * (1 - w0) * (1 - w1) + ys * w0 + ye * w1
    yaw = nd.gaussian_filter1d(yaw, 12, mode='nearest'); yaw[0], yaw[-1] = ys, ye
    pitch = pitch_end * smoothstep(t)
    return [dict(x=float(a), y=float(b), z=z, yaw=float(c), pitch=float(p), roll=0.0, lens=LENS)
            for (a, b), c, p in zip(xy, yaw, pitch)], L

HALL = (0.8, -2.05)
HALL_YAW = math.radians(145)              # looking west-north-west: kitchen, bedroom and kids doors in view
ROOMS = {
    'living':  dict(pos=(3.35, 2.55),  look=(3.4, 7.8),   vias=[(1.0, 0.9)]),
    'kitchen': dict(pos=(-0.65, 2.45), look=(-0.4, 6.6),  vias=[(-1.02, 1.0)]),
    'bedroom': dict(pos=(-2.9, 2.2),   look=(-5.4, 3.4),  vias=[(-3.0, -0.3), (-3.05, 0.6)]),
    'kids':    dict(pos=(-2.95, -3.95), look=(-5.5, -5.1), vias=[(-2.3, -1.9), (-3.15, -2.6)]),
}

def make_intro():
    """aerial establishing shot -> landing window -> entry door -> hall; ends exactly on the HALL pose"""
    out_pts = np.array([(66, -54, 11), (36, -27, 6.5), (18, -8, 3.0), (10.5, -3.25, 1.6), (5.9, -3.25, 1.55), (3.6, -3.26, 1.55), (1.55, -3.28, 1.55)])
    out_tgt = np.array([(-6, -1, 2), (0, -2.5, 0.8), (5.9, -3.25, 1.4), (5.0, -3.25, 1.55), (3.0, -3.26, 1.55), (0.0, -3.3, 1.55), (-0.5, -3.0, 1.55)])
    # indoor part from the door to the hall follows the clearance field
    ind = plan_path((1.40, -3.28), HALL, [(0.75, -2.9)])
    seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(out_pts, axis=0), axis=1))]
    cs = CubicSpline(seg, out_pts, bc_type='natural'); ct = CubicSpline(seg, out_tgt, bc_type='natural')
    ss = np.linspace(0, seg[-1], 3000)
    P1 = cs(ss); T1 = ct(ss)
    P2 = np.c_[ind, np.full(len(ind), EYE)]
    P = np.vstack([P1, P2[1:]])
    # tangent-based look targets indoors, explicit targets outside; blend over the corridor
    d = np.linalg.norm(np.diff(P, axis=0), axis=1); s = np.r_[0, np.cumsum(d)]; L = s[-1]
    dense_s = np.linspace(0, L, 6000)
    Pd = np.c_[[np.interp(dense_s, s, P[:, i]) for i in range(3)]].T
    Tt = np.c_[[np.interp(dense_s, np.r_[ss], T1[:, i], right=np.nan) for i in range(3)]].T
    # base speed: fast far away, 0.5 m/s near and inside the building
    win = np.array([5.9, -3.25, 1.55])
    dw = np.linalg.norm(Pd - win, axis=1)
    inside = Pd[:, 0] < 5.9
    v = np.where(inside, np.where(Pd[:, 0] > 1.7, 0.65, V_AVG), np.clip(0.65 + 0.27 * dw, 0.65, 9.0))
    v = nd.gaussian_filter1d(v, 60, mode='nearest')
    dt = np.r_[0, np.diff(dense_s) / v[1:]]; T = np.cumsum(dt); Ttot = T[-1]
    acc = 0.10
    n = int(round(Ttot * FPS / (1 - acc)))
    tau = trapezoid(n, acc) * Ttot
    sf = np.interp(tau, T, dense_s)
    pos = np.c_[[np.interp(sf, dense_s, Pd[:, i]) for i in range(3)]].T
    # look direction
    ahead = np.interp(np.clip(sf + 1.2, 0, L), dense_s, np.arange(len(dense_s)))
    look_in = Pd[np.clip(ahead.astype(int), 0, len(Pd) - 1)]
    tgt_out = np.c_[[np.interp(sf, ss, T1[:, i]) for i in range(3)]].T
    sw = smoothstep((sf - seg[-2]) / max(seg[-1] - seg[-2], 1e-3))   # blend across the corridor
    sw = np.where(sf > seg[-1], 1.0, sw)
    look = tgt_out * (1 - sw[:, None]) + look_in * sw[:, None]
    dv = look - pos
    yaw = np.unwrap(np.arctan2(dv[:, 1], dv[:, 0])); pitch = np.arctan2(dv[:, 2], np.linalg.norm(dv[:, :2], axis=1))
    t = np.linspace(0, 1, n)
    ye = HALL_YAW + 2 * np.pi * np.round((yaw[-1] - HALL_YAW) / (2 * np.pi))
    w1 = smoothstep((sf - (L - 1.6)) / 1.6)
    yaw = yaw * (1 - w1) + ye * w1; pitch = pitch * (1 - w1)
    yaw = nd.gaussian_filter1d(yaw, 14, mode='nearest'); pitch = nd.gaussian_filter1d(pitch, 8, mode='nearest')
    yaw[-1] = ye; pitch[-1] = 0.0
    pos[-1] = (*HALL, EYE)
    lens = np.where(pos[:, 0] > 5.9, 30.0, LENS); lens = nd.gaussian_filter1d(lens, 20, mode='nearest'); lens[-1] = LENS
    return [dict(x=float(a), y=float(b), z=float(c), yaw=float(yy), pitch=float(pp), roll=0.0, lens=float(ll))
            for (a, b, c), yy, pp, ll in zip(pos, yaw, pitch, lens)], L, Ttot

if __name__ == '__main__':
    out = {}; report = []
    intro, Li, Ti = make_intro(); out['intro'] = intro
    print('intro', round(Li, 1), 'm', len(intro), 'frames')
    for name, r in ROOMS.items():
        P = plan_path(HALL, r['pos'], r['vias'])
        yaw_room = math.atan2(r['look'][1] - r['pos'][1], r['look'][0] - r['pos'][0])
        fwd_clip, L = make_clip(P, HALL_YAW, yaw_room)
        out[f'hall_{name}'] = fwd_clip
        cl = min(dist[int(round(w2m(f['x'], f['y'])[1])), int(round(w2m(f['x'], f['y'])[0]))] for f in fwd_clip)
        report.append((name, round(L, 2), len(fwd_clip), round(cl, 2)))
    json.dump(out, open('/home/claude/apt/clips_rooms.json', 'w'))
    print(report, 'frames', sum(len(v) for v in out.values()))
    # debug image
    from PIL import Image, ImageDraw
    img = Image.fromarray(np.where(wall, 40, 255).astype(np.uint8)).convert('RGB').resize((W_ * 2, H_ * 2))
    dr = ImageDraw.Draw(img); cols = dict(living=(220,0,0), kitchen=(0,140,0), bedroom=(0,0,220), kids=(200,0,200))
    for k, v in out.items():
        if not k.startswith('hall_'): continue
        c = cols[k[5:]]
        for i, f in enumerate(v):
            px, py = w2m(f['x'], f['y']); dr.ellipse([px*2-2, py*2-2, px*2+2, py*2+2], fill=c)
            if i % 24 == 0: dr.line([px*2, py*2, px*2 + 30*math.cos(f['yaw']), py*2 - 30*math.sin(f['yaw'])], fill=(0,0,0), width=2)
    hx, hy = w2m(*HALL); dr.line([hx*2, hy*2, hx*2 + 60*math.cos(HALL_YAW), hy*2 - 60*math.sin(HALL_YAW)], fill=(255,140,0), width=4)
    img.save('/tmp/clips.png')
