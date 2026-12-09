"""where does the dance timeline jump (angles changing faster than a human joint could): list the offending frames, bones and beats"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dance_engine as de
import dance_test as dt
import thr_core as tc


def main(limit=1200.0):
    seq = [('stretch', False), ('step', False), ('pray_pop', False), ('wave', False), ('point', False), ('pound', False), ('lean', False), ('stretch', True)]
    grid, keys, tl, t_end = dt.build(seq)
    rig = tc.rig_for('ethics')
    times, frames = de.sample(rig, tl, t_end, fps=60)
    F, cols = de.channels(rig, frames)
    d = np.abs(np.diff(F, axis=0)) / np.diff(times)[:, None]
    rows = []
    for c, (b, k) in enumerate(cols):
        if b == 'trans':
            continue
        for i in np.where(d[:, c] > limit)[0]:
            rows.append((float(times[i]), float(grid.beat(times[i])), rig.names[b].replace('ValveBiped.Bip01_', ''), 'RR RU RF'.split()[k], float(F[i, c]), float(F[i + 1, c]), float(d[i, c])))
    rows.sort()
    print('%d jumps over %.0f deg/s' % (len(rows), limit))
    seen = set()
    for r in rows[:60]:
        key = (round(r[1]), r[2])
        if key in seen:
            continue
        seen.add(key)
        print('t %.2f s beat %.2f  %-12s %s %7.1f -> %7.1f  (%.0f deg/s)' % r)


if __name__ == '__main__':
    main()
