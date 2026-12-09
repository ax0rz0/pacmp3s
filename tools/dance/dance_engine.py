"""dance_engine: a beat grid + key poses -> a smooth pose timeline -> a sparse pac3 custom_animation.

* Grid      beat index <-> seconds (constant tempo for a test, measured beats for the real song)
* Timeline  every parameter of the pose follows its key poses like a spring (the dynamics tables of thr_dance2: heavy parts trail light ones, snaps are fast but never teleport), each key is
            requested a little BEFORE its beat so the hit lands on the beat; plus a groove layer (knee / chest nod on every beat) whose strength can change along the song
* frames    the timeline sampled at 60 Hz through the thriller solver (thr_core), then reduced to key frames with a per-channel tolerance (pac interpolates linearly between key frames, each key
            frame carries the speed with which it is reached), so the JSON stays small without any visible corners
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, r'C:\Users\poopy\OneDrive\Documents\GitHub\pacmp3s\tools\thriller')
sys.path.insert(0, r'C:\Users\poopy\OneDrive\Documents\GitHub\pacmp3s\tools\emote')
import thr_core as tc
import thr_dance2 as td2
from thr_dance import mirror, arm, style_for       # noqa: F401  (re-exported for the moves)

STYLE = {'foot_x': -1.0, 'smooth_palm': True}      # smooth_palm: continuous palm reference (see thr_core.Solver.arm_vectors)


# ------------------------------------------------------------------------------------------------------------------------------------ beat grid
class Grid:
    def __init__(self, times):
        self.t = np.asarray(times, float)
        self.n = len(self.t)

    @staticmethod
    def constant(bpm, n=400, t0=0.0):
        return Grid(t0 + np.arange(n + 1) * 60.0 / bpm)

    def time(self, b):
        b = np.asarray(b, float)
        i = np.clip(np.floor(b).astype(int), 0, self.n - 2)
        return self.t[i] + (b - i) * (self.t[i + 1] - self.t[i])

    def beat(self, t):
        t = np.asarray(t, float)
        i = np.clip(np.searchsorted(self.t, t, side='right') - 1, 0, self.n - 2)
        return i + (t - self.t[i]) / (self.t[i + 1] - self.t[i])


# ------------------------------------------------------------------------------------------------------------------------------------ timeline
class Timeline:
    """keys: list of (beat, pose dict, opts dict) - every pose has every parameter (use full poses, e.g. P(...)); opts: w = stiffness scale while this key is the target (>1 = snappier)
    groove: list of (beat, knee nod units, chest nod degrees), linearly interpolated, the nod is 1 on every beat and 0 half a beat later"""

    def __init__(self, keys, grid, t_end, groove=((0.0, 1.3, 2.4),), hz=240, dyn_scale=1.0, warm=1.5):
        ks = sorted(keys, key=lambda k: k[0])
        self.grid, self.hz, self.t_end = grid, hz, t_end
        self.groove = sorted(groove)
        self.params = list(ks[0][1].keys())
        for k in ks:
            miss = set(self.params) - set(k[1])
            if miss:
                raise KeyError('key at beat %s lacks %s' % (k[0], sorted(miss)[:4]))
        P = len(self.params)
        tg = np.array([[k[1][p] for p in self.params] for k in ks], float)
        kb = np.array([k[0] for k in ks], float)
        kw = np.array([k[2].get('w', 1.0) if len(k) > 2 else 1.0 for k in ks], float)
        is_arm = np.array([p[:2] in ('l_', 'r_') and p[2:] in td2.ARM_DYN for p in self.params])
        lead = np.where(is_arm, td2.LEAD_ARM, td2.LEAD)
        w = np.array([td2.dyn_of(p)[0] for p in self.params], float) * dyn_scale * np.where(is_arm, td2.ARM_SCALE, 1.0)
        z = np.array([td2.dyn_of(p)[1] for p in self.params], float)
        self.t0 = -warm
        n = int(round((t_end - self.t0) * hz))
        ts = self.t0 + np.arange(n + 1) / hz
        bt = grid.beat(ts)
        idx = np.zeros((n + 1, P), dtype=int)
        for lv in sorted(set(lead.tolist())):
            cols = np.where(lead == lv)[0]
            j = np.clip(np.searchsorted(kb, bt + lv, side='right') - 1, 0, len(ks) - 1)
            idx[:, cols] = j[:, None]
        cols_all = np.arange(P)
        x = tg[idx[0], cols_all].copy()
        v = np.zeros(P)
        dt = 1.0 / hz
        tab = np.zeros((n + 1, P))
        tab[0] = x
        for s in range(n):
            ws = w * kw[idx[s]]
            a = ws * ws * (tg[idx[s], cols_all] - x) - 2.0 * z * ws * v
            v += a * dt
            x += v * dt
            tab[s + 1] = x
        self.tab = tab
        self.n = n
        self.targets = (kb, tg)

    def groove_at(self, b):
        g = self.groove
        if b <= g[0][0]:
            return g[0][1], g[0][2]
        for (b0, p0, c0), (b1, p1, c1) in zip(g, g[1:]):
            if b0 <= b <= b1:
                u = (b - b0) / max(b1 - b0, 1e-9)
                return p0 + (p1 - p0) * u, c0 + (c1 - c0) * u
        return g[-1][1], g[-1][2]

    def pose(self, t):
        s = (t - self.t0) * self.hz
        i = int(min(max(s, 0), self.n - 1))
        f = min(max(s - i, 0.0), 1.0)
        row = self.tab[i] * (1.0 - f) + self.tab[i + 1] * f
        p = dict(zip(self.params, row.tolist()))
        b = float(self.grid.beat(t))
        apz, ach = self.groove_at(b)
        d = 0.5 + 0.5 * math.cos(2.0 * math.pi * b)
        p['pz'] -= apz * d
        p['cpitch'] += ach * d
        return p


# ------------------------------------------------------------------------------------------------------------------------------------ frames -> key frames -> json
def sample(rig, tl, t_end, fps=60, style=None):
    times = np.arange(0.0, t_end + 1e-9, 1.0 / fps)
    frames = tc.build_frames(rig, tl.pose, times, style or STYLE)
    return times, frames


def channels(rig, frames):
    """(n_frames x C) matrix of every manipulated angle (degrees) and the pelvis translation, plus the channel keys"""
    bones = sorted(set(b for ang, tl in frames for b in ang))
    cols = [(b, k) for b in bones for k in range(3)] + [('trans', k) for k in range(3)]
    F = np.zeros((len(frames), len(cols)))
    for i, (ang, tl) in enumerate(frames):
        for c, (b, k) in enumerate(cols):
            F[i, c] = (tl[k] if b == 'trans' else (ang[b][k] if b in ang else 0.0))
    return F, cols


def key_indices(F, cols, times, tol_deg=0.35, tol_pos=0.08, min_dt=1 / 24.0, max_dt=0.30):
    """greedy: extend each segment while a straight line between its ends stays within tolerance of every frame in between"""
    tol = np.array([tol_pos if b == 'trans' else tol_deg for b, k in cols])
    n = len(F)
    dt = float(times[1] - times[0])
    mn, mx = max(1, int(round(min_dt / dt))), max(2, int(round(max_dt / dt)))
    keep = [0]
    i = 0
    while i < n - 1:
        best = min(i + mn, n - 1)
        for j in range(min(i + mn, n - 1), min(i + mx, n - 1) + 1):
            seg = F[i:j + 1]
            u = (np.arange(j - i + 1) / (j - i))[:, None]
            lin = F[i] + (F[j] - F[i]) * u
            if np.all(np.abs(seg - lin) <= tol):
                best = j
            else:
                break
        i = best
        keep.append(i)
    return keep


def to_json(rig, frames, times, keep, name, ease_in=0.25):
    sub = [frames[i] for i in keep]
    js = tc.to_json(rig, sub, 30, ease_in=ease_in, restart=len(sub), name=name)          # RestartFrame = the last frame: the final pose is held
    fd = js['FrameData']
    for k in range(1, len(keep)):
        fd[k]['FrameRate'] = round(1.0 / float(times[keep[k]] - times[keep[k - 1]]), 4)
    return js


def replay_error(F, keep):
    """what pac plays (linear between the key frames) against the 60 Hz timeline, worst and mean over every channel"""
    R = np.zeros_like(F)
    for a, b in zip(keep, keep[1:]):
        u = (np.arange(b - a + 1) / (b - a))[:, None]
        R[a:b + 1] = F[a] + (F[b] - F[a]) * u
    d = np.abs(R - F)
    return float(d.max()), float(d.mean())


def gimbal(js, limit=75.0):
    bad = {}
    for fr in js['FrameData']:
        for name, e in fr['BoneInfo'].items():
            if abs(e['RR']) > limit:
                bad[name] = max(bad.get(name, 0.0), abs(e['RR']))
    return bad


def max_speed(F, cols, times):
    """largest angular change per second of any angle channel (degrees/s), and which"""
    d = np.abs(np.diff(F, axis=0)) / np.diff(times)[:, None]
    k = [i for i, (b, kk) in enumerate(cols) if b != 'trans']
    m = d[:, k].max(axis=0)
    j = int(np.argmax(m))
    return float(m[j]), cols[k[j]]
