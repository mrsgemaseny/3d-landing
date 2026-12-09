# Retime a rendered clip: faster cruise with a real acceleration at the start and a soft stop at the end.
# The frames stay the same; only their timestamps change, then minterpolate fills 60 fps along the new timing.
# Progress is measured as path length + turned angle, so turning on the spot still gets time (no whip pans).
import json, sys, os, subprocess, math, shutil
import numpy as np
from scipy.ndimage import gaussian_filter1d

CLIPS = json.load(open('/mnt/user-data/outputs/v3/clips_v3.json'))['clips']
SRC = '/mnt/user-data/uploads/Videos/hyde-park-apartment/web_v3/src'
OUT = '/home/claude/apt/web3/v'
R_TURN = 1.5        # metres of "progress" per radian of turning
V_CRUISE = 1.15     # m/s, a calm walking pace (was ~0.67 peak)
A_START = 0.9       # m/s^2 -> about 1.3 s to reach cruise
A_STOP = 0.6        # m/s^2 -> about 1.9 s to settle, longer than the start

def profile(name):
    F = CLIPS[name]
    P = np.array([[f['x'], f['y'], f['z']] for f in F])
    yaw = np.unwrap([f['yaw'] for f in F]); pit = np.array([f['pitch'] for f in F])
    ds = np.linalg.norm(np.diff(P, axis=0), axis=1)
    da = np.hypot(np.diff(yaw), np.diff(pit))
    dD = np.hypot(ds, R_TURN * da)
    D = np.r_[0, np.cumsum(dD)]; L = D[-1]
    v_orig = np.r_[dD, dD[-1]] * 24                        # original progress speed per frame
    if name == 'intro':
        # outside: original timing untouched (it already eases in); inside: ramp from the entry speed up to cruise, then stop
        k = int(np.argmax(P[:, 0] <= 5.9)); D0 = D[k]; v0 = v_orig[k]
        v = np.minimum(V_CRUISE, np.sqrt(v0 ** 2 + 2 * A_START * np.maximum(D - D0, 0)))
        v = np.minimum(v, np.sqrt(2 * A_STOP * (L - D) + 1e-4))
        v = gaussian_filter1d(v, 4, mode='nearest'); v = np.maximum(v, 0.03)
        dt = dD / (0.5 * (v[:-1] + v[1:])); dt[:k] = 1 / 24
        return dt, L
    else:
        v = np.minimum.reduce([np.full(len(D), V_CRUISE), np.sqrt(2 * A_START * D + 1e-4), np.sqrt(2 * A_STOP * (L - D) + 1e-4)])
    v = gaussian_filter1d(v, 4, mode='nearest')            # round the corners of the profile (no jerk)
    v = np.maximum(v, 0.03)
    dt = dD / (0.5 * (v[:-1] + v[1:]))
    return dt, L

def build(name, reverse=False):
    dt, L = profile(name)
    out = f'{OUT}/{name}.mp4' if not reverse else f'{OUT}/{name.split("_",1)[1]}_hall.mp4'
    tmp = f'/tmp/rt_{name}'
    if not os.path.isdir(tmp) or not os.listdir(tmp):
        os.makedirs(tmp, exist_ok=True)
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', f'{SRC}/{name}_24.mp4', f'{tmp}/%05d.png'], check=True)
    frames = sorted(os.listdir(tmp)); assert len(frames) == len(dt) + 1, (len(frames), len(dt))
    seq = list(range(len(frames))); d = list(dt)
    if reverse: seq = seq[::-1]; d = d[::-1]
    with open(f'{tmp}.txt', 'w') as fh:
        fh.write('ffconcat version 1.0\n')   # per-file framerate 1000 = millisecond timestamps (default is 1/25 s)
        for k, i in enumerate(seq):
            fh.write(f"file '{tmp}/{frames[i]}'\noption framerate 1000\n")
            fh.write(f"duration {d[k] if k < len(d) else 1/24:.6f}\n")
        fh.write(f"file '{tmp}/{frames[seq[-1]]}'\noption framerate 1000\n")
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', f'{tmp}.txt',
                    '-vf', 'minterpolate=fps=60:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1',
                    '-c:v', 'libx264', '-preset', 'medium', '-crf', '21', '-profile:v', 'high', '-pix_fmt', 'yuv420p',
                    '-g', '120', '-movflags', '+faststart', out], check=True)
    dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', out],
                               capture_output=True, text=True).stdout)
    print(f'{os.path.basename(out)}: {sum(dt):.1f}s planned, {dur:.1f}s file (was {len(dt)/24:.1f}s)', flush=True)

if __name__ == '__main__':
    for arg in sys.argv[1:]:
        rev = arg.startswith('rev:'); build(arg[4:] if rev else arg, rev)
