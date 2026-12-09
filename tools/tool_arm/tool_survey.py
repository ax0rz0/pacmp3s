"""survey for the robotic tool arm: the existing right vambrace / hand plate OBJ bounds (bone-local), the ethics rig's right arm bone frames, stock mechanical models in the GMod / HL2 vpks
(with hull sizes) and machine sounds"""
import os
import re
import struct
import sys

import numpy as np

sys.path.insert(0, r'C:\Users\poopy\OneDrive\Documents\GitHub\pacmp3s\tools\outfit')
sys.path.insert(0, r'C:\Users\poopy\OneDrive\Documents\GitHub\pacmp3s\tools\emote')
sys.path.insert(0, r'C:\Users\poopy\OneDrive\Documents\GitHub\pacmp3s\tools\thriller')
import vpk_tools as vt
import thr_core as tc

REPO = r'C:\Users\poopy\OneDrive\Documents\GitHub\pacmp3s'
GM = r'C:\Program Files (x86)\Steam\steamapps\common\GarrysMod\garrysmod\garrysmod_dir.vpk'
SE = r'C:\Program Files (x86)\Steam\steamapps\common\GarrysMod\sourceengine'


def obj_bounds(path):
    v = []
    for line in open(path, encoding='utf-8', errors='replace'):
        if line.startswith('v '):
            v.append([float(x) for x in line.split()[1:4]])
    v = np.array(v)
    return v.min(0), v.max(0), len(v)


def main():
    for nm in ('netc_armor_f_r', 'netc_glow_f_r', 'netc_armor_h_r', 'netc_glow_h_r'):
        p = os.path.join(REPO, 'obj', 'adv', nm + '.obj')
        if os.path.exists(p):
            lo, hi, n = obj_bounds(p)
            print('%-16s %5d verts  min %s max %s' % (nm, n, np.round(lo, 2), np.round(hi, 2)))
    rig = tc.rig_for('ethics')
    np.set_printoptions(precision=3, suppress=True)
    for short in ('R_UpperArm', 'R_Forearm', 'R_Hand', 'R_Finger1', 'R_Finger2', 'R_Finger0'):
        b = rig.b(short)
        print(short, 'pos', rig.Wp[b], 'axes(cols x,y,z)\n', rig.Wr[b])
    a = rig.arms['R']
    print('forearm length %.2f, hand bone -> middle finger tip %.2f' % (np.linalg.norm(rig.Wp[a['hd']] - rig.Wp[a['fa']]), np.linalg.norm(rig.Wp[rig.fingers['R'][2][-1]] - rig.Wp[a['hd']])))
    t, base = vt.entries(GM)
    pat = re.compile(r'(gear|piston|hydraul|saw|drill|robotic|motor|engine|servo|claw|spring|chain|cog|pulley|turbine|fan|jet|valve|pipe|hose|bolt|nut|wrench|tool)', re.I)
    mdls = sorted(n for n in t if n.endswith('.mdl') and pat.search(n))
    print('%d candidate models in garrysmod_dir.vpk' % len(mdls))
    rows = []
    for n in mdls:
        try:
            m = vt.read(GM, t, base, n)
            lo = struct.unpack_from('<3f', m, 104)
            hi = struct.unpack_from('<3f', m, 116)
            rows.append((n, np.round(np.array(hi) - np.array(lo), 1)))
        except Exception:
            pass
    for n, s in rows:
        print('  %-62s %s' % (n, s))
    for vp in ('hl2_sound_misc_dir.vpk', 'hl2_sound_vo_english_dir.vpk'):
        p = os.path.join(SE, vp)
        if not os.path.exists(p):
            continue
        ts, bs = vt.entries(p)
        snd = sorted(n for n in ts if re.search(r'^sound/(ambient/machines|npc/dog|npc/roller|weapons/physcannon|npc/scanner|ambient/levels/labs|npc/turret_floor|weapons/stunstick|vehicles/airboat|npc/manhack|doors/doormove|npc/combine_gunship|physics/metal)', n))
        print('%s: %d machine sounds' % (vp, len(snd)))
        print('  ' + ' '.join(s.replace('sound/', '') for s in snd[:400]))


if __name__ == '__main__':
    main()
