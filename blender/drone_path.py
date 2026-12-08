# Continuous drone flight for the landing: aerial -> descend into the living room -> corridor -> kitchen -> corridor -> bedroom.
# Output: drone_path.json, one entry per rendered frame: x,y,z (m), yaw, pitch, roll (rad), lens (mm).
import json, math, numpy as np
from scipy import ndimage as nd
from scipy.interpolate import CubicSpline

S = 0.0259
def P(px, py): return ((px / 2 - 243.5) * S, -(py / 2 - 314) * S)
EYE = 1.42

# ---- waypoints: (x, y, z) metres, look target (x, y, z), dwell weight (1 = travel, <1 = slow station)
def pw(px, py, z=EYE): x, y = P(px, py); return (x, y, z)
W = [
    (( 11.0, -12.5, 13.0), ( 1.2, 0.6, 0.0), 3.0, 34),
    ((  7.6,  -5.0,  9.6), ( 2.8, 2.4, 0.0), 2.8, 30),
    (pw(810, 500, 6.2),    pw(780, 150, 0.0), 1.1, 26),
    # straight drop through the (camera-invisible) roof into the living room
    (pw(805, 510, 3.0),    pw(780, 70, 0.9), 0.6, 22),
    (pw(800, 480),         pw(775, 40, 1.25), 0.5, 22),
    # living room station: slow push toward the window wall
    (pw(790, 400),         pw(770, 40, 1.30), 0.5, 22),
    (pw(770, 320),         pw(740, 30, 1.32), 0.5, 22),
    # bank left in an arc, head south-west to the open hall
    (pw(745, 320),         pw(560, 420, 1.28), 0.8, 22),
    (pw(705, 470),         pw(470, 600, 1.25), 0.9, 22),
    (pw(590, 590),         pw(420, 640, 1.25), 1.0, 22),
    (pw(480, 640),         pw(408, 400, 1.30), 1.2, 22),
    (pw(410, 625),         pw(408, 150, 1.25), 1.4, 22),
    # straight through the kitchen door, station looking at the table and the balcony glass
    (pw(408, 505),         pw(425, 150, 1.20), 1.2, 22),
    (pw(418, 450),         pw(440, 120, 1.15), 0.22, 22),
    (pw(465, 415),         pw(520, 200, 1.15), 0.22, 22),
    # slow pan back to the door, out to the corridor
    (pw(445, 455),         pw(400, 700, 1.30), 0.5, 22),
    (pw(408, 505),         pw(380, 760, 1.30), 1.4, 22),
    (pw(390, 625),         pw(260, 720, 1.30), 1.4, 22),
    (pw(320, 712),         pw(248, 600, 1.35), 1.3, 22),
    # north through the bedroom vestibule door, looking straight along the passage
    (pw(249, 690),         pw(248, 300, 1.35), 1.5, 22),
    (pw(248, 600),         pw(245, 250, 1.30), 1.4, 22),
    # bedroom station: slow turn toward the bed and the window
    (pw(246, 520),         pw(170, 300, 1.15), 0.5, 22),
    (pw(240, 470),         pw(110, 310, 1.05), 0.2, 22),
    (pw(225, 430),         pw(100, 230, 1.05), 0.2, 22),
]

FRAMES = 480                      # rendered frames (12 per second of scroll-time)

pos = np.array([w[0] for w in W], float)
tgt = np.array([w[1] for w in W], float)
dw = np.array([w[2] for w in W], float)
lens = np.array([w[3] for w in W], float)

# chord-length parameter, then a cubic spline through the waypoints (C2 continuous)
seg = np.linalg.norm(np.diff(pos, axis=0), axis=1)
u = np.concatenate([[0], np.cumsum(seg)])
spP = CubicSpline(u, pos, bc_type='natural')
spT = CubicSpline(u, tgt, bc_type='natural')
spD = CubicSpline(u, dw, bc_type='natural')
spL = CubicSpline(u, lens, bc_type='natural')

# dense sampling, speed profile v(s) = base * dwell, smoothed so there are no jerks
ud = np.linspace(0, u[-1], 20000)
d = np.clip(spD(ud), 0.25, 3.5)
d = nd.gaussian_filter1d(d, 250)
dt = np.diff(ud) / d[:-1]               # time to cover each slice ~ length / speed
tcum = np.concatenate([[0], np.cumsum(dt)])
tcum /= tcum[-1]
# ease in at the very start and ease out at the end (drone takes off / settles)
tt = np.linspace(0, 1, FRAMES)
ease = lambda x: x * x * (3 - 2 * x)
tt = 0.08 * ease(np.clip(tt / 0.08, 0, 1)) * (tt < 0.08) + tt * (tt >= 0.08)
tt = np.where(tt > 0.92, 0.92 + 0.08 * (1 - (1 - (tt - 0.92) / 0.08) ** 2), tt)
uf = np.interp(tt, tcum, ud)

C = spP(uf)
T = spT(uf)
L = spL(uf)
# look target smoothed in time (drone gimbal lag)
T = nd.gaussian_filter1d(T, 3.0, axis=0, mode='nearest')
dirv = T - C
yaw = np.unwrap(np.arctan2(dirv[:, 1], dirv[:, 0]))
yaw = nd.gaussian_filter1d(yaw, 2.5, mode='nearest')
pitch = np.arctan2(dirv[:, 2], np.hypot(dirv[:, 0], dirv[:, 1]))
pitch = nd.gaussian_filter1d(pitch, 2.5, mode='nearest')
# bank into turns: roll proportional to yaw rate, capped at 3 degrees
yr = np.gradient(yaw)
roll = np.clip(-yr * 0.9, -math.radians(3), math.radians(3))
roll = nd.gaussian_filter1d(roll, 4, mode='nearest')

out = [dict(x=float(c[0]), y=float(c[1]), z=float(c[2]), yaw=float(a), pitch=float(p), roll=float(r), lens=float(l))
       for c, a, p, r, l in zip(C, yaw, pitch, roll, L)]
json.dump(out, open('drone_path.json', 'w'))

# ---- checks: clearance to walls / tall furniture for interior frames, per-frame speed
M = np.load('plan_masks.npz'); wall = M['wall'].copy(); g = M['g']
wall |= nd.binary_opening(g == 4, structure=np.ones((2, 2))); wall[270:330, 200:262] = False
tall = [(575,168,622,488),(555,690,600,772),(290,500,322,636),(330,815,372,965),(375,925,458,965),(275,815,320,965),(470,935,598,966),(628,200,668,420)]
for x0, y0, x1, y1 in tall: wall[y0//2:y1//2, x0//2:x1//2] = True
dist = nd.distance_transform_edt(~wall) * S
bad = []
for i, c in enumerate(C):
    if c[2] > 3.2: continue
    lx = c[0] / S + 243.5; ly = -c[1] / S + 314
    dd = dist[int(round(ly)), int(round(lx))] if 0 <= ly < wall.shape[0] and 0 <= lx < wall.shape[1] else 0
    if dd < 0.28: bad.append((i, round(float(dd), 2)))
sp = np.linalg.norm(np.diff(C, axis=0), axis=1) * 12
print('frames', FRAMES, 'path m', round(float(u[-1]), 1), 'max m/s', round(float(sp.max()), 2), 'min', round(float(sp.min()), 3))
print('close (<28cm):', bad[:40], len(bad))
cross = next(i for i, c in enumerate(C) if c[2] < 3.3)
print('crosses ceiling at frame', cross)

from PIL import Image, ImageDraw
img = Image.fromarray(np.where(wall, 40, 255).astype(np.uint8)).convert('RGB').resize((wall.shape[1] * 2, wall.shape[0] * 2))
dr = ImageDraw.Draw(img)
for i, c in enumerate(C):
    lx = (c[0] / S + 243.5) * 2; ly = (-c[1] / S + 314) * 2
    col = (0, 150, 0) if c[2] < 3.3 else (0, 90, 255)
    dr.ellipse([lx - 2, ly - 2, lx + 2, ly + 2], fill=col)
    if i % 20 == 0:
        a = out[i]['yaw']; dr.line([lx, ly, lx + 40 * math.cos(a), ly - 40 * math.sin(a)], fill=(230, 0, 0), width=2)
        dr.text((lx + 4, ly + 4), str(i), fill=(0, 0, 0))
img.save('/tmp/drone_path.png')
