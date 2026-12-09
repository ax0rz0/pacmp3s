"""dance_moves: the move vocabulary for the custom dance (ethics rig parameters, see thr_core.neutral()).

Arm shapes are described per side with outward-positive azimuth (aelev = upper arm from hanging down, aazim = from forward towards out, flex = elbow, froll = bend plane roll, wflex = wrist,
proll = palm roll (0 = palm towards the body, +90 with the arm forward = palm up), claw = finger curl).  A move is a function(b0, flip=False) -> list of keys (beat, full pose, opts);
`flip` mirrors it left <-> right.  Every pose is a complete parameter dict (the timeline needs all of them).
"""
import math

import numpy as np

import dance_engine as de
from dance_engine import mirror, arm
import thr_core as tc

# extra per finger curl parameters are not used; keep the key set of thr_core.neutral()
ARM = {}


def _a(name):
    def deco(f):
        ARM[name] = f
        return f
    return deco


@_a('relax')
def _relax(s, **o):
    return arm(s, o.get('elev', 16), o.get('az', 55), o.get('flex', 32), o.get('froll', 0), o.get('wflex', 4), o.get('proll', -18), o.get('claw', 0.22))


@_a('groove')
def _groove(s, **o):                      # loose hands in front of the belly
    return arm(s, o.get('elev', 32), o.get('az', 34), o.get('flex', 84), o.get('froll', 0), o.get('wflex', 8), o.get('proll', -30), o.get('claw', 0.25))


@_a('up')
def _up(s, **o):                          # stretched up and out in a V, palms open to the sky
    return arm(s, o.get('elev', 150), o.get('az', 42), o.get('flex', 6), o.get('froll', 0), o.get('wflex', 18), o.get('proll', -25), o.get('claw', 0.0))


@_a('out')
def _out(s, **o):                         # arm straight out to the side, palm up
    return arm(s, o.get('elev', 94), o.get('az', 98), o.get('flex', 6), o.get('froll', 0), o.get('wflex', 10), o.get('proll', 0), o.get('claw', 0.0))


@_a('front')
def _front(s, **o):                       # offering: arms forward, palms up
    return arm(s, o.get('elev', 80), o.get('az', 14), o.get('flex', 22), o.get('froll', 0), o.get('wflex', 6), o.get('proll', 88), o.get('claw', 0.05))


@_a('pray')
def _pray(s, **o):                        # hands together in front of the chest, fingers up
    return arm(s, o.get('elev', 42), o.get('az', 6), o.get('flex', 122), o.get('froll', 8), o.get('wflex', -8), o.get('proll', 0), o.get('claw', 0.08))


@_a('fist_chest')
def _fist(s, **o):
    return arm(s, o.get('elev', 26), o.get('az', 12), o.get('flex', 138), o.get('froll', 0), o.get('wflex', 0), o.get('proll', -55), o.get('claw', 1.0))


@_a('hip')
def _hip(s, **o):
    return arm(s, o.get('elev', 26), o.get('az', 85), o.get('flex', 118), o.get('froll', -60), o.get('wflex', -10), o.get('proll', -20), o.get('claw', 0.35))


@_a('point')
def _point(s, **o):                       # arm up, a pointing hand
    return arm(s, o.get('elev', 156), o.get('az', 20), o.get('flex', 8), o.get('froll', 0), o.get('wflex', 8), o.get('proll', -30), o.get('claw', 0.8))


@_a('goal')
def _goal(s, **o):                        # praise: elbows out at shoulder height, forearms up, hands open
    return arm(s, o.get('elev', 80), o.get('az', 66), o.get('flex', 124), o.get('froll', 60), o.get('wflex', 12), o.get('proll', -30), o.get('claw', 0.0))


@_a('cross')
def _cross(s, **o):                       # arms crossed low in front
    return arm(s, o.get('elev', 40), o.get('az', -12), o.get('flex', 62), o.get('froll', 0), o.get('wflex', 8), o.get('proll', -20), o.get('claw', 0.2))


@_a('low')
def _low(s, **o):                         # arms hanging low, slightly out, palms back
    return arm(s, o.get('elev', 22), o.get('az', 68), o.get('flex', 14), o.get('froll', 0), o.get('wflex', 0), o.get('proll', -10), o.get('claw', 0.15))


def hands(side, name, **o):
    return ARM[name](side, **o)


def P(**kw):
    """the grooving stance: knees bent, chest a little forward, feet a bit wide, loose arms"""
    d = tc.neutral()
    d.update(pz=-3.0, cpitch=8.0, hpitch=3.0, l_fy=3.0, r_fy=3.0)
    d.update(ARM['relax']('L'))
    d.update(ARM['relax']('R'))
    d.update(kw)
    return d


def both(d, name, **o):
    d.update(ARM[name]('L', **o))
    d.update(ARM[name]('R', **o))
    return d


def K(b, pose, w=1.0):
    return (float(b), pose, {'w': w})


def flipped(keys, flip):
    return [(b, mirror(p), o) for b, p, o in keys] if flip else keys


# ------------------------------------------------------------------------------------------------------------------------------------ phrases (8 counts)
def m_stretch(b0, flip=False):
    """the title gesture: crouch, rise with the arms sweeping out and up, stretch to the sky and pulse, fold the arms down across the body, step, offer palms, pray"""
    lo = both(P(pz=-6.0, cpitch=16.0, hpitch=14.0), 'low')
    out = both(P(pz=-2.5, cpitch=-4.0, hpitch=-8.0), 'out')
    up = both(P(pz=-0.5, cpitch=-10.0, hpitch=-20.0, shl=6.0, shr=6.0), 'up')
    up2 = both(dict(up, pz=-2.0, cpitch=-7.0, hpitch=-16.0, shl=2.0, shr=2.0), 'up', elev=140, az=36)
    fold = both(P(pz=-5.0, cpitch=20.0, hpitch=14.0, shl=8.0, shr=8.0), 'cross')
    step = P(py=-3.2, proll=-4.0, croll=5.0, pz=-4.0, cpitch=10.0, hpitch=2.0, hroll=-8.0, l_fy=5.5, l_fz=0.4, l_fpitch=14.0, r_fy=3.0)
    step.update(ARM['front']('L'))
    step.update(ARM['front']('R', az=22))
    offer = both(P(pz=-4.5, cpitch=14.0, hpitch=10.0, shl=6.0, shr=6.0), 'front', elev=70, flex=34)
    pray = both(P(pz=-5.5, cpitch=18.0, hpitch=20.0), 'pray')
    k = [K(0.0, lo), K(1.5, out, 1.0), K(2.0, up, 1.2), K(2.75, up2), K(3.25, up), K(4.0, fold, 1.2),
         K(5.0, step), K(6.0, offer), K(7.0, pray, 0.9)]
    return flipped([(b0 + b, p, o) for b, p, o in k], flip)


def m_step(b0, flip=False):
    """side step-touch with cross-body arm swings and head tilts, then hands up and a shoulder shimmy"""
    def wt(side_right, arms_phase):
        d = P(py=(-3.6 if side_right else 3.6), proll=(-5.0 if side_right else 5.0), croll=(6.0 if side_right else -6.0), pz=-3.5, cpitch=10.0,
              hroll=(-10.0 if side_right else 10.0), hyaw=(-10.0 if side_right else 10.0))
        if side_right:
            d.update(l_fy=5.5, l_fz=0.4, l_fpitch=14.0, r_fy=3.0)
        else:
            d.update(r_fy=5.5, r_fz=0.4, r_fpitch=14.0, l_fy=3.0)
        if arms_phase == 0:
            d.update(ARM['cross']('R' if side_right else 'L', elev=46, az=-6, flex=70))
            d.update(ARM['out']('L' if side_right else 'R', elev=70, az=70, flex=30, wflex=0, proll=-20))
        else:
            d.update(ARM['groove']('L', elev=40, az=24))
            d.update(ARM['groove']('R', elev=40, az=24))
        return d
    a, b = wt(True, 0), wt(False, 0)
    c, e = wt(True, 1), wt(False, 1)
    hu = both(P(pz=-5.0, cpitch=6.0, hpitch=-4.0), 'goal')
    hu2 = dict(hu, shl=8.0, shr=-4.0, croll=4.0, hroll=-6.0)
    hu3 = dict(hu, shl=-4.0, shr=8.0, croll=-4.0, hroll=6.0)
    k = [K(0.0, a), K(1.0, dict(a, pz=-5.2, cpitch=14.0)), K(2.0, b), K(3.0, dict(b, pz=-5.2, cpitch=14.0)),
         K(4.0, c), K(5.0, e), K(5.75, hu), K(6.0, hu2, 1.2), K(6.5, hu3, 1.2), K(7.0, hu2, 1.2), K(7.5, hu3, 1.2)]
    return flipped([(b0 + bb, p, o) for bb, p, o in k], flip)


def m_pray_pop(b0, flip=False):
    """prayer hands bouncing at the chest, the hands pop open on 4 and 8 with a chest pop and a hop"""
    pr = both(P(pz=-5.0, cpitch=18.0, hpitch=18.0), 'pray')
    pr2 = dict(pr, pz=-6.5, cpitch=22.0, hpitch=22.0)
    pop = both(P(pz=-1.5, cpitch=-8.0, hpitch=-14.0, shl=7.0, shr=7.0), 'out', elev=88, az=92)
    pop2 = both(P(pz=-0.5, cpitch=-10.0, hpitch=-18.0, shl=7.0, shr=7.0), 'up', elev=128, az=60, flex=10)
    k = [K(0.0, pr), K(1.0, pr2), K(2.0, pr), K(3.0, pr2), K(3.75, pr, 1.0), K(4.0, pop, 1.6), K(5.0, pr2), K(6.0, pr), K(7.0, pr2), K(7.5, pr), K(8.0, pop2, 1.6)]
    return flipped([(b0 + b, p, o) for b, p, o in k], flip)


def m_wave(b0, flip=False):
    """body roll (pelvis, chest, head in a wave) with an arm wave rippling from the left hand to the right"""
    def roll(pel, che, hed, **kw):
        return P(ppitch=pel, cpitch=che, hpitch=hed, px=-pel * 0.12, **kw)
    base = both(P(), 'out', elev=80, az=80, flex=14)
    ks = []
    # arm ripple: the shoulder, elbow and wrist of each arm peak a half beat after the neighbour
    def wave(l_e, l_f, l_w, r_e, r_f, r_w, **kw):
        d = roll(kw.pop('pel', 0.0), kw.pop('che', 8.0), kw.pop('hed', 3.0), **kw)
        d.update(arm('L', l_e, 84, l_f, 0, l_w, -10, 0.0))
        d.update(arm('R', r_e, 84, r_f, 0, r_w, -10, 0.0))
        return d
    ks.append(K(0.0, wave(92, 10, 12, 86, 12, -12, pel=-10, che=2, hed=6, pz=-4.0)))
    ks.append(K(0.5, wave(104, 26, 30, 86, 12, -8, pel=-4, che=-2, hed=2, pz=-3.0)))
    ks.append(K(1.0, wave(94, 8, -22, 92, 20, 8, pel=6, che=-8, hed=-8, pz=-2.0)))
    ks.append(K(1.5, wave(86, 10, -10, 104, 28, 28, pel=8, che=2, hed=-4, pz=-3.0)))
    ks.append(K(2.0, wave(84, 14, 6, 94, 8, -22, pel=-6, che=12, hed=4, pz=-5.0)))
    ks.append(K(3.0, wave(84, 14, 6, 84, 14, 6, pel=-10, che=2, hed=6, pz=-4.0), 1.0))
    # and back, the other way round
    ks.append(K(4.0, wave(86, 12, -12, 92, 10, 12, pel=-10, che=2, hed=6, pz=-4.0)))
    ks.append(K(4.5, wave(86, 12, -8, 104, 26, 30, pel=-4, che=-2, hed=2, pz=-3.0)))
    ks.append(K(5.0, wave(92, 20, 8, 94, 8, -22, pel=6, che=-8, hed=-8, pz=-2.0)))
    ks.append(K(5.5, wave(104, 28, 28, 86, 10, -10, pel=8, che=2, hed=-4, pz=-3.0)))
    ks.append(K(6.0, wave(94, 8, -22, 84, 14, 6, pel=-6, che=12, hed=4, pz=-5.0)))
    ks.append(K(7.0, wave(84, 14, 6, 84, 14, 6, pel=-8, che=6, hed=4, pz=-4.5)))
    return flipped([(b0 + b, p, o) for b, p, o in ks], flip)


def m_point(b0, flip=False):
    """weight on the right leg, left hand on the hip, right hand points to the sky; then the other side"""
    def side(right):
        d = P(py=-3.4, proll=-5.0, croll=6.0, pz=-4.0, cpitch=2.0, hpitch=-16.0, hroll=-10.0, l_fy=5.5, l_fz=0.4, l_fpitch=14.0, r_fy=3.0)
        d.update(ARM['point']('R', elev=152, az=24))
        d.update(ARM['hip']('L'))
        return d if right else mirror(d)
    a = side(True)
    k = [K(0.0, dict(a, pz=-5.0, cpitch=10.0, hpitch=4.0)), K(1.0, a, 1.3), K(2.0, dict(a, pz=-5.0, cpitch=8.0)), K(3.0, dict(a, hpitch=-22.0, hroll=-14.0), 1.2),
         K(4.0, dict(side(False), pz=-5.0, cpitch=10.0, hpitch=4.0)), K(5.0, side(False), 1.3), K(6.0, dict(side(False), pz=-5.0, cpitch=8.0)), K(7.0, dict(side(False), hpitch=-22.0, hroll=14.0), 1.2)]
    return flipped([(b0 + b, p, o) for b, p, o in k], flip)


def m_pound(b0, flip=False):
    """a fist pounds the chest on every second beat, the head shakes, shoulders hunched, deep bounce"""
    def pound(extra_arm, **kw):
        d = P(pz=-6.0, cpitch=20.0, hpitch=10.0, shl=6.0, shr=6.0, **kw)
        d.update(ARM['fist_chest']('R'))
        d.update(ARM['groove']('L', elev=26, az=22, flex=70))
        return d
    on = pound(0)
    rec = dict(on, pz=-4.0, cpitch=12.0, hpitch=2.0)
    rec.update(ARM['fist_chest']('R', elev=40, az=26, flex=118))
    k = [K(0.0, dict(on, hyaw=10.0), 1.6), K(1.0, dict(rec, hyaw=-10.0)), K(2.0, dict(on, hyaw=-10.0), 1.6), K(3.0, dict(rec, hyaw=10.0)),
         K(4.0, dict(on, hyaw=10.0), 1.6), K(5.0, dict(rec, hyaw=-10.0)), K(6.0, dict(on, hyaw=-10.0, hroll=8.0), 1.6), K(7.0, dict(rec, hyaw=0.0, hpitch=-8.0, cpitch=2.0))]
    return flipped([(b0 + b, p, o) for b, p, o in k], flip)


def m_lean(b0, flip=False):
    """lean back with the arms reaching up and back, hold, fold forward with the arms swinging down, come up"""
    back = both(P(pz=-3.0, cpitch=-16.0, hpitch=-24.0, ppitch=6.0, px=-2.0), 'up', elev=138, az=30, flex=10)
    back2 = dict(back, cpitch=-20.0, hpitch=-28.0, shl=6.0, shr=6.0)
    fold = both(P(pz=-6.5, cpitch=34.0, hpitch=16.0, ppitch=-6.0, px=2.0), 'low', elev=30, az=40)
    mid = both(P(pz=-4.5, cpitch=14.0, hpitch=2.0), 'groove')
    k = [K(0.0, mid), K(1.0, back, 1.1), K(2.0, back2), K(3.0, back, 1.1), K(4.0, fold, 1.4), K(5.0, dict(fold, pz=-7.5, cpitch=38.0)), K(6.0, mid), K(7.0, dict(mid, pz=-5.5, cpitch=18.0))]
    return flipped([(b0 + b, p, o) for b, p, o in k], flip)


PHRASES = {'stretch': m_stretch, 'step': m_step, 'pray_pop': m_pray_pop, 'wave': m_wave, 'point': m_point, 'pound': m_pound, 'lean': m_lean}
