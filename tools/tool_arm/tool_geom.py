"""tool_geom: the meshes of the drill arm (own procedural geometry, written as OBJ for pac's url models).

Design frame = the right forearm bone frame of the Ethics Assistant (what a model2 on Bone "right forearm" uses): +X runs along the forearm from the elbow (0) to the wrist (11.2),
the forearm's centre line is (x, YC, ZC); "top" (the back of the forearm) is -Z in the canonical design, the whole design is turned about the forearm axis by SHOW degrees so that
the gears and the core face up in the held pose (see tool_arm.py).  Every mesh is written relative to its own pivot (what the part's Position / rotation is about).
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, r'C:\Users\poopy\OneDrive\Documents\GitHub\pacmp3s\tools\outfit')
import meshgen as mg
from meshgen import Mesh
import adv_geom as ag

YC, ZC = 0.06, 0.33                       # forearm centre line in the bone frame (from the netrunner vambrace bounds)
Q = 32                                    # sides of round parts


def merge(ms):
    out = Mesh()
    for m in ms:
        out.add(m)
    return out


def cyl_pt(x, r, phi_deg):
    """canonical point on the cylinder around the forearm axis: phi from +Y towards +Z (top = -90)"""
    p = math.radians(phi_deg)
    return np.array([x, r * math.cos(p), r * math.sin(p)])


def lathe(xs, rs, sides=Q, cap=True):
    """solid of revolution about +X: stations xs with radii rs (a zero-length step makes a hard shoulder: nudged)"""
    xs = np.asarray(xs, float).copy()
    for i in range(1, len(xs)):
        if xs[i] <= xs[i - 1]:
            xs[i] = xs[i - 1] + 1e-3
    path = np.stack([xs, np.zeros_like(xs), np.zeros_like(xs)], 1)
    return ag.loft(path, ag.circle(sides), scale=np.asarray(rs, float), cap_start=cap, cap_end=cap, up_hint=(0, 0, 1.0))


def ring_x(x, R, r, nu=48, nv=10):
    """torus around the X axis at x"""
    t = mg.torus(R, r, nu=nu, nv=nv)
    return t.transform(R=mg.Ry(90), t=(x, 0, 0))


def tube(points, r, sides=10):
    return ag.tube_path(np.asarray(points, float), r, sides=sides)


def hexbolt(center, normal, r=0.17, h=0.22):
    return ag.hex_prism(np.asarray(center, float), r, h, normal=tuple(np.asarray(normal, float)))


def box_at(center, size, R=None):
    b = ag.box(size)
    return b.transform(R=R, t=center)


def shell_patch(ri, ro, phi0, phi1, x0, x1, nphi=14, nx=2):
    """curved plate between radii ri..ro, angles phi0..phi1 (degrees), x0..x1, closed (outer, inner, 4 walls)"""
    ph = np.radians(np.linspace(phi0, phi1, nphi))
    xs = np.linspace(x0, x1, nx)
    def surf(r):
        V = np.array([[x, r * math.cos(p), r * math.sin(p)] for x in xs for p in ph])
        return V.reshape(nx, nphi, 3)
    O, I = surf(ro), surf(ri)
    V, F = [], []
    def quad(a, b, c, d):
        n = len(V)
        V.extend([a, b, c, d])
        F.extend([[n, n + 1, n + 2], [n, n + 2, n + 3]])
    for i in range(nx - 1):
        for j in range(nphi - 1):
            quad(O[i, j], O[i + 1, j], O[i + 1, j + 1], O[i, j + 1])
            quad(I[i, j], I[i, j + 1], I[i + 1, j + 1], I[i + 1, j])
    for j in range(nphi - 1):
        quad(O[0, j], O[0, j + 1], I[0, j + 1], I[0, j])
        quad(O[-1, j], I[-1, j], I[-1, j + 1], O[-1, j + 1])
    for i in range(nx - 1):
        quad(O[i, 0], I[i, 0], I[i + 1, 0], O[i + 1, 0])
        quad(O[i, -1], O[i + 1, -1], I[i + 1, -1], I[i, -1])
    m = Mesh(np.array(V), np.zeros((len(V), 2)), np.array(F))
    return ag.fix_outward(m) if hasattr(ag, 'fix_outward') else m


def planar_uv(m, s=0.021):
    """small non-degenerate uvs from the position (pac computes tangents per triangle; collinear uvs render black on textured materials)"""
    V = m.V
    u = 0.5 + s * (V[:, 0] * 0.83 + V[:, 1] * 0.31 + V[:, 2] * 0.17)
    v = 0.5 + s * (V[:, 1] * 0.79 - V[:, 2] * 0.53 + V[:, 0] * 0.11)
    m.UV = np.clip(np.stack([u, v], 1), 0.001, 0.9985)
    return m


def fix_degenerate_uv(m):
    """duplicate the corners of triangles whose uvs are collinear and give them a different projection"""
    F = m.F
    a, b, c = m.UV[F[:, 0]], m.UV[F[:, 1]], m.UV[F[:, 2]]
    area = np.abs((b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0]))
    bad = np.where(area < 1e-9)[0]
    if len(bad) == 0:
        return m, 0
    V, UV, F = list(m.V), list(m.UV), m.F.copy()
    for fi in bad:
        tri = []
        for k in range(3):
            p = m.V[F[fi, k]]
            UV.append(np.clip([0.5 + 0.03 * (p[2] + 0.6 * p[0]) + 0.004 * k, 0.5 + 0.03 * (p[1] - 0.4 * p[2]) + 0.006 * (k == 2)], 0.001, 0.9985))
            V.append(p)
            tri.append(len(V) - 1)
        F[fi] = tri
    return Mesh(np.array(V), np.array(UV), F), len(bad)


def rot_show(m, show_deg, about=(YC, ZC)):
    """turn a mesh given in forearm-bone coordinates about the forearm axis by show_deg"""
    V = m.V.copy()
    V[:, 1] -= about[0]
    V[:, 2] -= about[1]
    V = V @ mg.Rx(show_deg).T
    V[:, 1] += about[0]
    V[:, 2] += about[1]
    return Mesh(V, m.UV.copy(), m.F.copy())


# ------------------------------------------------------------------------------------------------------------------------------------ the parts (canonical: axis at y=z=0)
COLLAR_X = (2.4, 10.0)
RAIL_R, RAIL_PHI = 2.98, (-45.0, -135.0, 45.0, 135.0)
PISTON_R, PISTON_PHI, PISTON_X = 3.12, (0.0, 180.0), (3.4, 8.6)
TOP_R = 3.08                                  # top housing plate (gears sit on it)
GEAR_X = (4.55, 7.15)
CORE_X = 8.85
SHELL_RI, SHELL_RO, SHELL_X = 3.32, 3.56, (3.0, 9.4)
SHELL_PHI = {'L': (-172.0, -95.0), 'R': (-85.0, -8.0)}         # left = -Y side half of the top, right = +Y side half
HINGE_PHI = {'L': -172.0, 'R': -8.0}
ROD_LEN = 5.0


def frame_mesh():
    ms = []
    for x, R in zip(COLLAR_X, (2.86, 2.78)):
        ms.append(lathe([x - 0.5, x - 0.5, x + 0.5, x + 0.5], [2.55, 2.98, 2.98, 2.55]))          # band
        ms.append(ring_x(x - 0.5, 2.98, 0.13))
        ms.append(ring_x(x + 0.5, 2.98, 0.13))
        for k in range(10):
            ph = 18.0 + 36.0 * k
            n = cyl_pt(0, 1, ph)
            ms.append(hexbolt(cyl_pt(x, 3.04, ph), n))
    for ph in RAIL_PHI:
        a, b = cyl_pt(COLLAR_X[0], RAIL_R, ph), cyl_pt(COLLAR_X[1], RAIL_R, ph)
        ms.append(tube([a, b], 0.15, sides=8))
        for t in (0.33, 0.66):                                   # rail clamps
            c = a + (b - a) * t
            ms.append(tube([c - np.array([0.18, 0, 0]), c + np.array([0.18, 0, 0])], 0.22, sides=8))
    for ph in PISTON_PHI:                                        # hydraulic cylinders: barrel, end caps, rear lug, front gland
        x0, x1 = PISTON_X
        c0 = cyl_pt(0, PISTON_R, ph)
        body = lathe([x0, x0, x0 + 0.35, x0 + 0.35, x1 - 0.5, x1 - 0.5, x1, x1], [0.0, 0.52, 0.52, 0.44, 0.44, 0.5, 0.5, 0.3])
        ms.append(body.transform(t=(0, c0[1], c0[2])))
        ms.append(box_at(cyl_pt(x0 - 0.3, PISTON_R - 0.25, ph), (0.6, 0.5, 0.5)))
        ms.append(ring_x(x1 - 0.25, 0.53, 0.07, nu=24, nv=6).transform(t=(0, c0[1], c0[2])))
        # hose: from the rear collar band over the top to the back of the cylinder
        s = 1.0 if ph == 0.0 else -1.0
        p0 = cyl_pt(COLLAR_X[0] + 0.2, 3.05, -90 + 32 * s)
        p1 = cyl_pt(COLLAR_X[0] + 0.8, 3.55, -90 + 60 * s)
        p2 = cyl_pt(x0 + 0.2, 3.45, ph - 25 * s)
        p3 = cyl_pt(x0 + 0.6, PISTON_R + 0.35, ph - 8 * s)
        ms.append(tube(ag.catmull(np.array([p0, p1, p2, p3]), n=24), 0.13, sides=8))
    # top housing: base plate with chamfered blocks, gear axles, core socket
    top = cyl_pt(0, 1, -90)
    ms.append(box_at(np.array([6.2, 0, -TOP_R]), (5.6, 2.2, 0.34)))
    ms.append(box_at(np.array([6.2, -1.25, -TOP_R + 0.05]), (5.2, 0.3, 0.55)))
    ms.append(box_at(np.array([6.2, 1.25, -TOP_R + 0.05]), (5.2, 0.3, 0.55)))
    for gx in GEAR_X:
        ms.append(lathe([0, 0, 0.55, 0.55], [0.0, 0.22, 0.22, 0.0]).transform(R=mg.Ry(90), t=(gx, 0, -TOP_R - 0.15)))       # axle stub (points up = -Z)
    ms.append(mg.torus(0.82, 0.14, nu=32, nv=8).transform(t=(CORE_X, 0, -TOP_R - 0.2)))                                   # core socket ring (lies on the top)
    ms.append(lathe([0, 0, 0.25, 0.25], [0.0, 0.95, 0.95, 0.0]).transform(R=mg.Ry(90), t=(CORE_X, 0, -TOP_R + 0.1)))        # socket base
    # vent grille on the palm side
    for k in range(6):
        ms.append(box_at(cyl_pt(4.2 + 0.75 * k, 2.98, 90), (0.22, 1.5, 0.18)))
    return merge(ms)


def glow_mesh():
    ms = []
    for x in COLLAR_X:
        ms.append(ring_x(x, 2.99, 0.07, nu=48, nv=6))
    for ph in PISTON_PHI:
        c0 = cyl_pt(0, PISTON_R, ph)
        ms.append(ring_x(PISTON_X[0] + 1.0, 0.46, 0.05, nu=24, nv=6).transform(t=(0, c0[1], c0[2])))
        ms.append(ring_x(PISTON_X[0] + 1.35, 0.46, 0.05, nu=24, nv=6).transform(t=(0, c0[1], c0[2])))
    ms.append(box_at(np.array([6.2, -0.95, -TOP_R - 0.19]), (4.6, 0.08, 0.06)))
    ms.append(box_at(np.array([6.2, 0.95, -TOP_R - 0.19]), (4.6, 0.08, 0.06)))
    for k in range(6):
        ms.append(box_at(cyl_pt(4.2 + 0.75 * k, 2.93, 90), (0.1, 1.2, 0.1)))
    return merge(ms)


def shell_mesh(side):
    """one armour shell, relative to its hinge point (x = SHELL_X[0], at the hinge angle on radius (ri+ro)/2)"""
    p0, p1 = SHELL_PHI[side]
    x0, x1 = SHELL_X
    ms = [shell_patch(SHELL_RI, SHELL_RO, p0, p1, x0, x1, nphi=16, nx=2)]
    for xr in (4.3, 6.2, 8.1):                                   # raised ribs
        ms.append(shell_patch(SHELL_RO, SHELL_RO + 0.12, p0 + 4, p1 - 4, xr - 0.16, xr + 0.16, nphi=12, nx=2))
    lip = p1 if side == 'L' else p0                               # the edge at the top centre: a thicker lip
    ms.append(shell_patch(SHELL_RI - 0.05, SHELL_RO + 0.1, lip - (3 if side == 'R' else 0), lip + (3 if side == 'L' else 0), x0 + 0.2, x1 - 0.2, nphi=4, nx=2))
    m = merge(ms)
    h = cyl_pt(x0, (SHELL_RI + SHELL_RO) / 2, HINGE_PHI[side])
    return m.transform(t=-h), h


def barrel_mesh():
    """drill barrel, rear face at x = 0, along +X"""
    xs, rs = [0.0, 0.0], [0.0, 3.15]
    xs += [0.5, 0.5]; rs += [3.15, 2.86]
    for k in range(5):
        a = 1.15 + 0.68 * k
        xs += [a, a, a + 0.2, a + 0.2]; rs += [2.86, 3.12, 3.12, 2.86]
    xs += [5.0, 6.55, 6.55, 7.55, 7.55]; rs += [2.86, 1.42, 1.25, 1.12, 0.0]
    ms = [lathe(xs, rs, sides=40)]
    for k in range(8):                                           # flange bolts
        ph = 22.5 + 45 * k
        ms.append(hexbolt(cyl_pt(0.25, 3.0, ph) + np.array([-0.12, 0, 0]), (-1, 0, 0), r=0.16, h=0.18))
    for ph in PISTON_PHI:                                        # lugs where the piston rods attach
        ms.append(box_at(cyl_pt(0.25, PISTON_R + 0.05, ph), (0.5, 0.55, 0.55)))
    for k in range(4):                                           # nose vents
        ph = 45 + 90 * k
        ms.append(box_at(cyl_pt(5.75, 2.2, ph), (0.9, 0.18, 0.18), R=mg.Rx(ph)))
    return merge(ms)


def rods_mesh():
    """the two piston rods, rear end at x = 0, ROD_LEN long, each with a clevis at the front"""
    ms = []
    for ph in PISTON_PHI:
        c = cyl_pt(0, PISTON_R, ph)
        ms.append(lathe([0, 0, ROD_LEN, ROD_LEN], [0.0, 0.22, 0.22, 0.0], sides=14).transform(t=(0, c[1], c[2])))
        ms.append(box_at(np.array([ROD_LEN, c[1], c[2]]), (0.45, 0.42, 0.42)))
    return merge(ms)


def drill_mesh():
    """the bit: chuck with jaws, shank, a two-flute twisted body, cone tip; along +X from 0 (spins about X)"""
    ms = [lathe([0, 0, 0.15, 0.15, 1.0, 1.0, 1.15, 1.15], [0.0, 1.06, 1.06, 0.98, 0.98, 1.06, 1.06, 0.58], sides=28)]
    for k in range(3):                                           # chuck jaw slots (raised keys)
        ph = 120 * k
        ms.append(box_at(cyl_pt(0.58, 1.04, ph), (0.62, 0.22, 0.2), R=mg.Rx(ph)))
    ms.append(lathe([1.15, 1.15, 1.9, 1.9], [0.0, 0.58, 0.58, 0.0], sides=20))
    K = 60
    x = np.linspace(1.9, 8.1, K)
    t = np.linspace(0.0, 1.0, K)
    sec = []
    for th in np.linspace(0, 2 * np.pi, 28, endpoint=False):
        r = 0.42 + 0.58 * abs(math.cos(th)) ** 0.6                  # two lands with deep flutes between
        sec.append([math.cos(th) * r, math.sin(th) * r])
    body = ag.loft(np.stack([x, np.zeros(K), np.zeros(K)], 1), np.array(sec), scale=0.66 - 0.12 * t, twist=t * 4 * math.pi, cap_start=True, cap_end=False, up_hint=(0, 0, 1.0))
    ms.append(body)
    tip_sec = np.array(sec) * (0.66 - 0.12)
    kt = 8
    xt = np.linspace(8.1, 9.3, kt)
    st = np.linspace(1.0, 0.03, kt)
    ms.append(ag.loft(np.stack([xt, np.zeros(kt), np.zeros(kt)], 1), tip_sec, scale=st, twist=4 * math.pi + np.linspace(0, 0.8, kt), cap_start=False, cap_end=True, up_hint=(0, 0, 1.0)))
    return merge(ms)


def write(m, path, name, comment, show_deg):
    m = rot_show(m, show_deg, about=(0.0, 0.0)) if show_deg else m
    m = planar_uv(m)
    m, nbad = fix_degenerate_uv(m)
    nv, nf = ag.write_obj_smooth(m, path, name, comment=comment, smooth_deg=38.0)
    return nv, nf, nbad
