"""tool_arm: `pac_event tool 2` turns the right (robotic) arm into a rotary drill.

  0.00  the exo-frame assembles around the netrunner vambrace (grows into place), servo whir, the arm comes up and the hand closes into a fist (stance animation, arm bones only)
  0.42  the two armour shells (gull-wing) unlock and swing open: brass gears rise and start turning, the core lights up in the netrunner theme colour (same nr_theme proxy)
  0.85  the finned barrel slides out of the front collar over the fist, braced by two hydraulic pistons
  1.45  the fluted drill bit extends from the barrel nose, 1.75 spin-up, from 2.55 a steady whir, sparks at the tip, a slight vibration
Off (`pac_event tool 0`) hides everything at once.  Parts: model2 on Bone "right forearm" (url OBJ for the fitted machinery, stock PHX gears and a hunter sphere), proxies on
Size / Angles / AngleOffset / Position / Alpha / Color (timeex() restarts on every toggle), legacy `sound` parts with built-in HL2 sounds under timerx events, one particles emitter.

    python tool_arm.py geom|anim|render|outfit|all
"""
import json
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = r'C:\Users\poopy\OneDrive\Documents\GitHub\pacmp3s\tools'
for p in (HERE, TOOLS + r'\xbox_guitar', TOOLS + r'\thriller', TOOLS + r'\outfit', TOOLS + r'\emote'):
    if p not in sys.path:
        sys.path.insert(1, p)
import tool_geom as tg
import meshgen as mg

REPO = r'C:\Users\poopy\OneDrive\Documents\GitHub\pacmp3s'
PAC_DIR = r'C:\Program Files (x86)\Steam\steamapps\common\GarrysMod\garrysmod\data\pac3'
GH = 'https://github.com/ax0rz0/pacmp3s/raw/refs/heads/main/'
OBJ_DIR = 'obj/tool'
VER = 'v1'
SLUG = 'eca_tool'
COMMAND = 'tool'
BONE = 'right forearm'
OUT = os.path.join(HERE, 'out')
SHOW_FILE = os.path.join(OUT, 'tool_show.json')
GEARS = [('gear A', 'models/mechanics/gears2/gear_12t1.mdl', tg.GEAR_X[0], 1.0, 31.2),
         ('gear B', 'models/mechanics/gears2/gear_18t1.mdl', tg.GEAR_X[1], -12.0 / 18.0, 43.3)]
GEAR_SIZE = 0.068
GUNMETAL = 'nr gunmetal'                     # the netrunner's own material_3d (same outfit file), so the tool matches the vambraces
NR_COLOR01 = None                            # filled from eca main 4 (the netrunner glow proxy, 0..1)
NR_COLOR255 = None


# ------------------------------------------------------------------------------------------------------------------------------------ expressions
T = 'timeex()'


def lin(a, b):
    return 'clamp((%s - %.3f) / %.3f, 0, 1)' % (T, a, b - a)


def E(a, b):
    u = lin(a, b)
    return '(%s^2 * (3 - 2 * %s))' % (u, u)


def spin(t0, ramp, w):
    """angle (degrees, wrapped) of something that spins up from t0 over `ramp` seconds to w degrees per second"""
    d = 'max(%s - %.3f, 0)' % (T, t0)
    return '((%g * (min(%s, %.3f)^2 / %.3f + max(%s - %.3f, 0))) %% 360)' % (w, d, ramp, 2 * ramp, d, ramp)


def num(v):
    return ('%.4f' % v).rstrip('0').rstrip('.') if abs(v) > 1e-9 else '0'


def ev(expr, t):
    """evaluate a pac expression like the old build does (a Lua chunk) for the previews"""
    py = expr.replace('^', '**').replace('timeex()', '(%r)' % t).replace('time()', '(%r)' % t).replace('voice_volume()', '0.0')
    py = re.sub(r'command\("[^"]*"\)', '0.0', py)
    env = {'clamp': lambda x, a, b: min(max(x, a), b), 'min': min, 'max': max, 'abs': abs, 'sin': math.sin, 'cos': math.cos, 'exp': math.exp, 'floor': math.floor}
    v = eval(py, {'__builtins__': {}}, env)
    return v if isinstance(v, tuple) else (v,)


# ------------------------------------------------------------------------------------------------------------------------------------ show angle (which way is up on the held forearm)
def arm_pose():
    import thr_core as tc
    import ik
    rig = tc.rig_for('ethics')
    style = {'foot_x': -1.0, 'smooth_palm': True}
    arms = ik.Arms(rig, style)
    P = tc.neutral()
    out, miss, info = arms.ik(P, 'R', np.array([12.0, -7.2, 41.0]), np.array([-0.25, -0.75, -0.6]), wflex=0.0, proll=-90.0, claw=1.0)
    P.update(out)
    return rig, arms, style, P, miss


def show_angle():
    rig, arms, style, P, miss = arm_pose()
    M, trl, AR, AP = arms.solved(P)
    fa = rig.arms['R']['fa']
    up_local = AR[fa].T @ np.array([0, 0, 1.0])
    phi_up = math.degrees(math.atan2(up_local[2], up_local[1]))
    show = phi_up + 90.0                                      # canonical top sits at -90
    fwd = AR[fa][:, 0]
    return show, miss, fwd


# ------------------------------------------------------------------------------------------------------------------------------------ the stance animation (arm bones only)
ARM_BONES = ('R_UpperArm', 'R_Forearm', 'R_Hand', 'R_Finger')


def stance_json():
    import thr_core as tc
    rig, arms, style, Pp, miss = arm_pose()
    P0 = tc.neutral()
    half = dict(Pp)
    half.update(r_claw=0.45)
    lift = dict(Pp)
    lift.update(r_flex=Pp['r_flex'] + 7.0, r_aelev=Pp['r_aelev'] + 3.0)
    kick = dict(Pp)
    kick.update(r_flex=Pp['r_flex'] - 4.0, r_wflex=Pp['r_wflex'] + 3.0)
    keys = [(0.45, half), (0.85, Pp), (1.6, Pp), (1.9, lift), (2.2, kick), (2.6, Pp)]

    def pose(t):
        if t <= keys[0][0]:
            return dict(keys[0][1])
        for (ta, A), (tb, B) in zip(keys, keys[1:]):
            if ta <= t <= tb:
                u = (t - ta) / (tb - ta)
                u = u * u * (3 - 2 * u)
                return {k: A[k] + (B[k] - A[k]) * u for k in A}
        return dict(keys[-1][1])
    fps = 30
    times = [0.45 + i / fps for i in range(int(round((2.6 - 0.45) * fps)) + 1)]
    frames = tc.build_frames(rig, pose, times, style)
    js = tc.to_json(rig, frames, fps, ease_in=0.45, restart=len(frames), name='tool_arm_stance')
    keep = lambda n: n.replace('ValveBiped.Bip01_', '').startswith(ARM_BONES)
    for fr in js['FrameData']:
        fr['BoneInfo'] = {k: v for k, v in fr['BoneInfo'].items() if keep(k)}
    js['Type'] = 'stance'                                     # on top of whatever the body is doing (walking keeps working); the first frame blends in over 0.45 s
    return js, miss


# ------------------------------------------------------------------------------------------------------------------------------------ parts
def obj_url(name):
    return GH + '%s/tool_%s_%s.obj' % (OBJ_DIR, name, VER)


def placements(show):
    """part name -> dict(pivot (bone-local), mesh pivot info); every rotation about the forearm axis includes `show`"""
    R = mg.Rx(show)
    off = np.array([0.0, tg.YC, tg.ZC])
    pl = {}
    pl['frame'] = dict(pos=np.array([6.2, 0, 0]) + off)
    pl['glow'] = dict(pos=np.array([6.2, 0, 0]) + off)
    for s in ('L', 'R'):
        m, h = tg.shell_mesh(s)
        pl['shell' + s] = dict(pos=R @ h + off, hinge=h)
    pl['barrel'] = dict(pos=off.copy())
    pl['rods'] = dict(pos=off.copy())
    pl['drill'] = dict(pos=off.copy())
    for name, mdl, gx, ratio, dia in GEARS:
        c = np.array([gx, 0, -(tg.TOP_R + 0.36)])
        pl[name] = dict(pos=R @ c + off)
    pl['core'] = dict(pos=R @ np.array([tg.CORE_X, 0, -(tg.TOP_R + 0.62)]) + off)
    return pl


def vec3(x, y, z):
    return '%s, %s, %s' % (x, y, z)


def proxies(show, pl):
    """part name -> list of (VariableName, expression)"""
    global NR_COLOR01, NR_COLOR255
    if NR_COLOR01 is None:
        NR_COLOR01, NR_COLOR255 = nr_colors()
    px = {}
    grow = '(0.55 + 0.45 * %s)' % E(0.0, 0.35)
    px['frame'] = [('Size', grow)]
    px['glow'] = [('Size', grow), ('Alpha', E(0.25, 0.6)), ('Color', NR_COLOR01)]
    open_deg = 84.0
    for s, sg in (('L', -1.0), ('R', 1.0)):
        px['shell' + s] = [('Size', E(0.05, 0.35)), ('Angles', vec3('0', '0', '%s * %s' % (num(sg * open_deg), E(0.45, 0.95))))]
    y, z = num(tg.YC), num(tg.ZC)
    vib = '0.03 * sin(%s * 83) * %s' % (T, E(2.3, 2.6))
    px['barrel'] = [('Position', vec3('8 + 2 * %s + %s' % (E(0.85, 1.35), vib), y, z)), ('Size', '(0.35 + 0.65 * %s)' % E(0.85, 1.25))]
    px['rods'] = [('Position', vec3('%s + 2 * %s' % (num(8.25 - tg.ROD_LEN), E(0.85, 1.35)), y, z))]
    px['drill'] = [('Position', vec3('9 + 7.9 * %s + %s' % (E(1.45, 1.85), vib), y, z)), ('Size', E(1.4, 1.5)), ('AngleOffset', vec3('0', '0', spin(1.75, 0.8, 1440)))]
    for name, mdl, gx, ratio, dia in GEARS:
        px[name] = [('Size', '%s * %s' % (num(GEAR_SIZE), E(0.75, 1.05))), ('AngleOffset', vec3('0', '%s * %s' % (num(ratio), spin(0.8, 0.6, 420)), '0'))]
    px['core'] = [('Size', '0.105 * %s * (1 + 0.08 * sin(%s * 9))' % (E(0.8, 1.1), T)), ('Color', NR_COLOR01)]
    px['core glow'] = [('Size', '(2.1 + 0.45 * sin(%s * 9)) * %s' % (T, E(0.8, 1.1))), ('Color', NR_COLOR255)]
    px['hand'] = [('Size', '1 - 0.96 * %s' % E(1.0, 1.32))]
    px['tip glow'] = [('Size', '(1.1 + 0.25 * sin(%s * 31)) * %s' % (T, E(2.2, 2.6)))]
    return px


SOUNDS = [(0.0, 'npc/dog/dog_servo2.wav', 0.55, False, 'servo whir (the frame assembles)'),
          (0.42, 'npc/roller/mine/combine_mine_deploy1.wav', 0.7, False, 'shells unlock and open'),
          (0.85, 'npc/turret_floor/deploy.wav', 0.65, False, 'barrel slides out'),
          (1.42, 'npc/roller/blade_out.wav', 0.55, False, 'drill bit extends'),
          (1.75, 'ambient/machines/spinup.wav', 0.45, False, 'spin up'),
          (2.55, 'npc/manhack/mh_blade_loop1.wav', 0.28, True, 'steady whir (loops)')]


def build_root_children(show, base=1):
    import outfit_lib as ol
    from emote_parts import sprite
    pl = placements(show)
    px = proxies(show, pl)
    R = mg.Rx(show)
    b2, b3, b4 = base + 2, base + 4, base + 6
    uid = lambda k: ol.uid(SLUG, k)

    def prox_parts(name, indent):
        return ''.join(ol.part(indent, {'ClassName': 'proxy', 'Name': '%s: %s' % (name, var), 'UniqueID': uid('px_%s_%s' % (name, var)), 'VariableName': var, 'Expression': ex})
                       for var, ex in px.get(name, []))

    def model(name, key, model_path, pos, angles=(0, 0, 0), size=1.0, material=None, color=None, nolight=False, extra=None, children=''):
        d = ol.model2(SLUG, key, name, model_path, BONE, tuple(float(v) for v in pos), size=size, color=color, material=material, angles=angles, no_lighting=nolight)
        if model_path.startswith('http'):
            d['ForceObjUrl'] = True
        if extra:
            d.update(extra)
        return ol.part(b2, d, prox_parts(name, b3) + children)

    js, miss = stance_json()
    kids = ol.part(b2, {'AnimationType': 'stance', 'ClassName': 'custom_animation', 'Interpolation': 'linear', 'Name': 'arm comes up, hand closes into a fist (stance: arm bones only)',
                         'StopOtherAnimations': False, 'Data': json.dumps(js, separators=(',', ':')), 'UniqueID': uid('anim')})
    kids += model('frame', 'frame', obj_url('frame'), pl['frame']['pos'], size=0.55, material=GUNMETAL)
    kids += model('glow', 'glow', obj_url('glow'), pl['glow']['pos'], size=0.55, material='models/debug/debugwhite', nolight=True, extra={'Alpha': 0.0})
    for s in ('L', 'R'):
        kids += model('shell' + s, 'shell' + s, obj_url('shell_' + s.lower()), pl['shell' + s]['pos'], size=0.0, material=GUNMETAL)
    for name, mdl, gx, ratio, dia in GEARS:
        kids += model(name, name.replace(' ', '_'), mdl, pl[name]['pos'], angles=(0, 0, 180.0 + show), size=0.0, material='models/shiny', color=(0.86, 0.62, 0.3))
    core_kids = ol.part(b3, dict(sprite(SLUG, 'core_glow', 'core glow', 'head', 'sprites/light_glow02_add', 2.1, (255, 60, 140)), Translucent=True), prox_parts('core glow', b4))
    kids += model('core', 'core', 'models/hunter/misc/sphere025x025.mdl', pl['core']['pos'], size=0.0, material='models/debug/debugwhite', nolight=True, children=core_kids)
    kids += model('barrel', 'barrel', obj_url('barrel'), pl['barrel']['pos'] + np.array([8.0, 0, 0]), size=0.35, material=GUNMETAL)
    kids += model('rods', 'rods', obj_url('rods'), pl['rods']['pos'] + np.array([8.25 - tg.ROD_LEN, 0, 0]), material=GUNMETAL)
    tip = dict(sprite(SLUG, 'tip_glow', 'tip glow', 'head', 'sprites/light_glow02_add', 0.0, (255, 190, 90)))
    tip['Position'] = ol.vec(9.35, 0, 0)
    sparks = {'ClassName': 'particles', 'Name': 'sparks at the bit', 'UniqueID': uid('sparks'), 'Position': ol.vec(9.3, 0, 0), 'Material': 'effects/spark', 'Additive': True,
              'Lighting': False, 'FireDelay': 0.08, 'NumberParticles': 2, 'DieTime': 0.42, 'StartSize': 0.55, 'EndSize': 0.0, 'StartLength': 2.4, 'EndLength': 0.2, 'Velocity': 115,
              'Spread': 0.85, 'Gravity': ol.vec(0, 0, -420), 'AirResistance': 2, 'Collide': False, 'Bounce': 0, 'AlignToSurface': False, 'StickToSurface': False, 'Sliding': False,
              'DoubleSided': True}
    drill_kids = ol.part(b3, tip, prox_parts('tip glow', b4)) + ol.part(b3, ol.timerx_event(SLUG, 'sparks_timer', 2.5, 'sparks from 2.5 s'), ol.part(b4, sparks))
    kids += model('drill', 'drill', obj_url('drill'), pl['drill']['pos'] + np.array([9.0, 0, 0]), size=0.0, material='models/shiny', color=(0.78, 0.8, 0.84), children=drill_kids)
    hand = {'Bone': 'right hand', 'ClassName': 'bone2', 'Name': 'hand folds away inside the barrel (bone scale, children too)', 'ScaleChildren': True, 'UniqueID': uid('hand')}
    kids += ol.part(b2, hand, prox_parts('hand', b3))
    for i, (t0, path, vol, loop, label) in enumerate(SOUNDS):
        snd = {'ClassName': 'sound', 'Name': label, 'UniqueID': uid('snd%d' % i), 'Sound': path, 'Volume': vol, 'Pitch': 0.3922, 'MinPitch': 100, 'MaxPitch': 100, 'SoundLevel': 72,
               'Loop': loop}
        kids += ol.part(b2, ol.timerx_event(SLUG, 'snd_timer%d' % i, t0, '%.2f s: %s' % (t0, label)), ol.part(b3, snd))
    ev = ol.command_event(SLUG, COMMAND, 'Tool arm  (pac_event %s 2 / 0)' % COMMAND)
    return ol.part(base, ev, kids), js, miss


# ------------------------------------------------------------------------------------------------------------------------------------ geometry files
def build_geom(show, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    pl = placements(show)
    res = {}
    meshes = {'frame': tg.frame_mesh().transform(t=(-6.2, 0, 0)), 'glow': tg.glow_mesh().transform(t=(-6.2, 0, 0)),
              'shell_l': tg.shell_mesh('L')[0], 'shell_r': tg.shell_mesh('R')[0], 'barrel': tg.barrel_mesh(), 'rods': tg.rods_mesh(), 'drill': tg.drill_mesh()}
    for name, m in meshes.items():
        p = os.path.join(out_dir, 'tool_%s_%s.obj' % (name, VER))
        res[name] = tg.write(m, p, 'tool_' + name, 'robotic tool arm (pac_event tool 2), part %s, bone "right forearm"' % name, show)
        res[name] = res[name] + (os.path.getsize(p),)
    return res


def nr_colors():
    """the netrunner glow colour proxies (0..1 for model2 Color, 0..255 for sprites) out of eca main 4, so the tool follows the chosen nr_theme"""
    t = open(os.path.join(PAC_DIR, 'eca main 4.txt'), encoding='utf-8').read()
    ex = re.findall(r'\["Expression"\] = "((?:[^"\\]|\\.)*command\(\\"nr_theme\\"\)(?:[^"\\]|\\.)*)"', t)
    ex = [e.replace('\\"', '"') for e in ex]
    c255 = [e for e in ex if '255.000' in e][0]
    c01 = [e for e in ex if 'sin(time()' in e][0]
    return c01, c255


if __name__ == '__main__':
    NR_COLOR01, NR_COLOR255 = nr_colors()
    show, miss, fwd = show_angle()
    os.makedirs(OUT, exist_ok=True)
    json.dump({'show': show}, open(SHOW_FILE, 'w'))
    print('held pose: wrist IK miss %.2f, forearm points %s (world), design turned %.1f deg about the forearm so the top faces up' % (miss, np.round(fwd, 2), show))
    what = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if what in ('geom', 'all'):
        for k, v in build_geom(show, os.path.join(HERE, 'stage_tool', 'obj', 'tool')).items():
            print('  %-8s %6d verts %6d tris  degenerate-uv fixes %d  %7d bytes' % ((k,) + v))
