"""test run of the dance engine with a placeholder tempo: build the phrases, the timeline, key frames and JSON, run the checks, render a stick-figure sheet per phrase (CPU matplotlib)"""
import json
import os
import sys
import time

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dance_engine as de
import dance_moves as dm
import thr_core as tc
import thr_fig as tf

OUT = os.path.join(HERE, 'out')
BPM = float(os.environ.get('DANCE_BPM', '98'))


def build(seq, bpm=BPM, grid=None, groove=None):
    grid = grid or de.Grid.constant(bpm, n=8 * len(seq) + 40)
    keys = []
    for i, (name, flip) in enumerate(seq):
        keys += dm.PHRASES[name](8.0 * i, flip)
    t_end = float(grid.time(8.0 * len(seq)))
    tl = de.Timeline(keys, grid, t_end, groove=groove or ((0.0, 1.3, 2.4),))
    return grid, keys, tl, t_end


def phrase_sheet(tl, grid, rig, b0, path, title, beats=None, style=None):
    beats = beats or [b0 + i for i in range(8)]
    sol = tc.Solver(rig, style or de.STYLE)
    fig, axes = plt.subplots(2, len(beats), figsize=(1.9 * len(beats), 4.4), squeeze=False)
    for c, b in enumerate(beats):
        M, trl, AR, AP = sol.solve(tl.pose(float(grid.time(b))))
        for r, view in enumerate(('front', 'q')):
            ax = axes[r][c]
            tf.draw(ax, rig, AR, AP, view, '#2b6cb0', (0, 0), lw=2.6)
            ax.set_aspect('equal')
            ax.set_xlim(-34, 34) if view == 'front' else ax.set_xlim(-40, 34)
            ax.set_ylim(-2, 90)
            ax.plot(ax.get_xlim(), [0, 0], '-', color='0.7', lw=1)
            ax.set_xticks([]); ax.set_yticks([])
            if r == 0:
                ax.set_title('beat %.1f' % (b - b0), fontsize=8, pad=2)
    fig.suptitle(title, fontsize=9)
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    fig.savefig(path, dpi=70)
    plt.close(fig)


def main():
    seq = [('stretch', False), ('step', False), ('pray_pop', False), ('wave', False), ('point', False), ('pound', False), ('lean', False), ('stretch', True)]
    t0 = time.time()
    grid, keys, tl, t_end = build(seq)
    print('timeline %.0f s of dance, simulated in %.1fs' % (t_end, time.time() - t0))
    rig = tc.rig_for('ethics')
    times, frames = de.sample(rig, tl, t_end, fps=60)
    F, cols = de.channels(rig, frames)
    keep = de.key_indices(F, cols, times)
    err = de.replay_error(F, keep)
    js = de.to_json(rig, frames, times, keep, 'dance_test')
    s = json.dumps(js, separators=(',', ':'))
    print('frames: %d sampled at 60 Hz -> %d key frames (%.1f per second), JSON %.0f KB, replay error max %.2f mean %.3f deg, build %.0fs' % (len(frames), len(keep), len(keep) / t_end, len(s) / 1024.0, err[0], err[1], time.time() - t0))
    sp, ch = de.max_speed(F, cols, times)
    print('fastest joint %.0f deg/s at %s; pitch>75 bones: %s' % (sp, (rig.names[ch[0]] if ch[0] != 'trans' else 'pelvis translation'), de.gimbal(js) or 'none'))
    for i, (name, flip) in enumerate(seq):
        phrase_sheet(tl, grid, rig, 8.0 * i, os.path.join(OUT, 'dance_phrase_%02d_%s.png' % (i, name)), 'phrase %d: %s%s (8 counts, %.0f BPM placeholder)' % (i + 1, name, ' (mirrored)' if flip else '', BPM))
    print('rendered', len(seq), 'phrase sheets in', OUT)


if __name__ == '__main__':
    main()
