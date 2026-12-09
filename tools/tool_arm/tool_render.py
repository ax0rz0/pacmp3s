"""CPU preview of the tool arm at moments of the transformation: the written OBJ files and stock models placed like pac does (Position, Angles, AngleOffset, Size from the
proxy expressions evaluated at that time), plus the netrunner vambrace, the hand plate and the fist from the solver, in the right forearm's bone frame.  Orthographic, z-buffer,
half-lambert; glow parts unshaded.  python tool_render.py [times...]"""
import json
import math
import os
import struct
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tool_arm as ta
import tool_geom as tg
import meshgen as mg
from retarget import angles_matrix
import vpk_tools as vt
from mdl_mesh import ModelMesh

GM = r'C:\Program Files (x86)\Steam\steamapps\common\GarrysMod\garrysmod\garrysmod_dir.vpk'
STAGE = os.path.join(HERE, 'stage_tool', 'obj', 'tool')
THEME01 = (1.0, 0.12, 0.55)                    # nr_theme 0 (the default)
GUN = (88, 92, 104)


def read_obj(path):
    V, F = [], []
    for line in open(path, encoding='utf-8'):
        if line.startswith('v '):
            V.append([float(x) for x in line.split()[1:4]])
        elif line.startswith('f '):
            F.append([int(t.split('/')[0]) - 1 for t in line.split()[1:4]])
    return np.array(V), np.array(F)


_vpk = {}


def mdl_tris(path):
    if 't' not in _vpk:
        _vpk['t'], _vpk['b'] = vt.entries(GM)
    t, b = _vpk['t'], _vpk['b']
    base = path[:-4]
    mm = ModelMesh(mdl=vt.read(GM, t, b, path), vvd=vt.read(GM, t, b, base + '.vvd'), vtx=vt.read(GM, t, b, base + '.dx90.vtx'))
    tr = mm.triangles()
    P = tr['pos'].reshape(-1, 3)
    return P, np.arange(len(P)).reshape(-1, 3)


def place(V, pos, ang=(0, 0, 0), aoff=(0, 0, 0), size=1.0):
    R = angles_matrix(tuple(float(a) for a in ang)) @ angles_matrix(tuple(float(a) for a in aoff))
    return np.asarray(pos, float) + (V * size) @ R.T


def scene(t, show):
    pl = ta.placements(show)
    px = ta.proxies(show, pl)
    items = []

    def val(name, var, default):
        for v, ex in px.get(name, []):
            if v == var:
                r = ta.ev(ex, t)
                return r if len(r) > 1 else r[0]
        return default
    # context: netrunner vambrace + glow (bone-local OBJ), fist from the solver
    for nm, col, emi in (('netc_armor_f_r', GUN, False), ('netc_glow_f_r', tuple(int(c * 255) for c in THEME01), True)):
        V, F = read_obj(os.path.join(ta.REPO, 'obj', 'adv', nm + '.obj'))
        items.append((V, F, col, emi))
    plate, flesh, origin = hand_items()
    hs = val('hand', 'Size', 1.0)
    items += plate
    items += [((V - origin) * hs + origin, F, c, e) for V, F, c, e in flesh] if hs > 0.06 else []
    files = {'frame': 'frame', 'glow': 'glow', 'shellL': 'shell_l', 'shellR': 'shell_r', 'barrel': 'barrel', 'rods': 'rods', 'drill': 'drill'}
    base_pos = {'frame': pl['frame']['pos'], 'glow': pl['glow']['pos'], 'shellL': pl['shellL']['pos'], 'shellR': pl['shellR']['pos']}
    for name, fn in files.items():
        V, F = read_obj(os.path.join(STAGE, 'tool_%s_%s.obj' % (fn, ta.VER)))
        pos = val(name, 'Position', None)
        if pos is None:
            pos = base_pos.get(name)
        size = val(name, 'Size', 1.0)
        ang = val(name, 'Angles', (0, 0, 0))
        aoff = val(name, 'AngleOffset', (0, 0, 0))
        if size <= 1e-4:
            continue
        if name == 'glow':
            if val('glow', 'Alpha', 1.0) < 0.05:
                continue
            items.append((place(V, pos, ang, aoff, size), F, tuple(int(c * 255) for c in THEME01), True))
        else:
            items.append((place(V, pos, ang, aoff, size), F, GUN if name != 'drill' else (196, 200, 210), False))
        if name == 'drill' and t >= 2.2:
            tip = place(np.array([[9.35, 0, 0]]), pos, ang, aoff, size)[0]
            items.append(sphere(tip, 0.35 * val('tip glow', 'Size', 1.0), (255, 200, 110), True))
    for name, mdl, gx, ratio, dia in ta.GEARS:
        size = val(name, 'Size', 0)
        if size <= 1e-4:
            continue
        V, F = mdl_tris(mdl)
        items.append((place(V, pl[name]['pos'], (0, 0, 180 + show), val(name, 'AngleOffset', (0, 0, 0)), size), F, (214, 158, 76), False))
    cs = val('core', 'Size', 0)
    if cs > 1e-4:
        V, F = mdl_tris('models/hunter/misc/sphere025x025.mdl')
        items.append((place(V, pl['core']['pos'], size=cs), F, tuple(int(c * 255) for c in THEME01), True))
    return items


def sphere(c, r, col, emi):
    m = mg.ellipsoid((r, r, r), nu=12, nv=8)
    return (m.V + np.asarray(c), m.F, col, emi)


_hand = {}


def hand_items():
    """fist and the netrunner hand plate in the forearm bone frame, from the solver's held pose"""
    if 'items' in _hand:
        return _hand['items']
    plate, flesh = [], []
    rig, arms, style, P, miss = ta.arm_pose()
    M, trl, AR, AP = arms.solved(P)
    fa, hd = rig.arms['R']['fa'], rig.arms['R']['hd']
    Rf, pf = AR[fa], AP[fa]
    to_local = lambda p: Rf.T @ (np.asarray(p) - pf)
    items = []
    V, F = read_obj(os.path.join(ta.REPO, 'obj', 'adv', 'netc_armor_h_r.obj'))
    Vw = AP[hd] + V @ AR[hd].T
    plate.append((np.array([to_local(p) for p in Vw]), F, GUN, False))
    for fid, chain in rig.fingers['R'].items():
        pts = [AP[hd]] + [AP[b] for b in chain]
        # finger positions in the solver are not curled (AR is): rebuild the chain from the curled rotations
        cur = [AP[chain[0]]]
        for k in range(1, len(chain)):
            cur.append(cur[-1] + AR[chain[k - 1]] @ rig.Lp[chain[k]])
        cur.append(cur[-1] + (cur[-1] - cur[-2]) * 0.9)
        loc = np.array([to_local(p) for p in [AP[hd]] + cur])
        flesh.append((tg.tube(loc, 0.42, sides=8).V, tg.tube(loc, 0.42, sides=8).F, (200, 170, 150), False))
    palm = to_local(AP[hd] + AR[hd][:, 0] * 1.6)
    flesh.append(sphere(palm, 1.35, (200, 170, 150), False))
    _hand['items'] = (plate, flesh, to_local(AP[hd]))
    return _hand['items']


def render(items, view_dir, up, W=640, H=360, bounds=None, bg=(28, 30, 36)):
    d = np.asarray(view_dir, float)
    d /= np.linalg.norm(d)
    right = np.cross(up, d)
    right /= np.linalg.norm(right)
    up2 = np.cross(d, right)
    allp = np.vstack([it[0] for it in items])
    sx, sy = allp @ right, allp @ up2
    if bounds is None:
        bounds = (sx.min(), sx.max(), sy.min(), sy.max())
    x0, x1, y0, y1 = bounds
    scale = min(W / (x1 - x0), H / (y1 - y0)) * 0.94
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    img = np.zeros((H, W, 3), np.float32)
    img[:] = bg
    zb = np.full((H, W), -1e9, np.float32)
    light = np.array([0.3, 0.2, 0.93])
    light = light / np.linalg.norm(light)
    lw = light[0] * right + light[1] * up2 + light[2] * d
    for V, F, col, emi in items:
        X = (V @ right - cx) * scale + W / 2
        Y = H / 2 - (V @ up2 - cy) * scale
        Z = V @ d
        fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
        fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
        sh = 0.36 + 0.8 * (np.abs(fn @ lw) * 0.5 + 0.5) ** 1.4
        colv = np.array(col, np.float32)
        for k, f in enumerate(F):
            px, py, pz = X[f], Y[f], Z[f]
            mnx, mxx = int(max(px.min(), 0)), int(min(px.max() + 1, W - 1))
            mny, mxy = int(max(py.min(), 0)), int(min(py.max() + 1, H - 1))
            if mnx > mxx or mny > mxy:
                continue
            gx, gy = np.meshgrid(np.arange(mnx, mxx + 1) + 0.5, np.arange(mny, mxy + 1) + 0.5)
            den = (py[1] - py[2]) * (px[0] - px[2]) + (px[2] - px[1]) * (py[0] - py[2])
            if abs(den) < 1e-9:
                continue
            w0 = ((py[1] - py[2]) * (gx - px[2]) + (px[2] - px[1]) * (gy - py[2])) / den
            w1 = ((py[2] - py[0]) * (gx - px[2]) + (px[0] - px[2]) * (gy - py[2])) / den
            w2 = 1 - w0 - w1
            ins = (w0 >= -1e-3) & (w1 >= -1e-3) & (w2 >= -1e-3)
            if not ins.any():
                continue
            z = w0 * pz[0] + w1 * pz[1] + w2 * pz[2]
            yy, xx = np.nonzero(ins & (z > zb[mny:mxy + 1, mnx:mxx + 1]))
            if len(yy) == 0:
                continue
            zb[mny + yy, mnx + xx] = z[yy, xx]
            img[mny + yy, mnx + xx] = colv if emi else colv * sh[k]
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))


def main(times):
    show = json.load(open(ta.SHOW_FILE))['show']
    R = mg.Rx(show)
    views = [('side', R @ np.array([0.0, 0.88, -0.48]), R @ np.array([0, 0, -1.0])), ('top', R @ np.array([-0.25, 0.25, -0.93]), R @ np.array([0, -1.0, 0]))]
    tiles = []
    for t in times:
        items = scene(t, show)
        row = []
        for vn, d, up in views:
            up = up - d * float(up @ d) / float(d @ d)
            im = render(items, d, up, bounds=(-8, 22, -9, 8) if vn == 'side' else (-8, 22, -9, 8))
            ImageDraw.Draw(im).text((6, 4), 't = %.2f s  %s' % (t, vn), fill=(255, 230, 120))
            row.append(im)
        tiles.append(row)
        print('rendered t=%.2f' % t, flush=True)
    W, H = tiles[0][0].size
    sheet = Image.new('RGB', (W * len(views), H * len(tiles)), (0, 0, 0))
    for r, row in enumerate(tiles):
        for c, im in enumerate(row):
            sheet.paste(im, (c * W, r * H))
    p = os.path.join(ta.OUT, 'tool_arm_sequence.png')
    sheet.save(p)
    print('wrote', p)


if __name__ == '__main__':
    main([float(a) for a in sys.argv[1:]] or [0.3, 0.7, 1.2, 1.7, 3.0])
