"""eca main 5 = eca main 4 (untouched) without the Thriller and guitar roots, plus the tool arm root.  Checks the whole file against the server's cost window and banned classes,
copies the OBJ files into the repo working tree (obj/tool/) and writes a standalone copy of the tool arm (outfits/tool_arm/)."""
import hashlib
import json
import os
import re
import shutil
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tool_arm as ta
import outfit_lib as ol

SRC = os.path.join(ta.PAC_DIR, 'eca main 4.txt')
DST = os.path.join(ta.PAC_DIR, 'eca main 5.txt')
STAGE = os.path.join(HERE, 'stage_tool', 'obj', 'tool')
BANNED = {'light', 'light2', 'halo', 'projected_texture', 'shake', 'sunbeams'}
LIMITS = {'parts': (500, 3000), 'model parts': (60, 150), 'url models': (16, 32), 'proxies': (100, None), 'events': (150, None), 'particle emitters': (4, 16)}
TITLE = 'tool arm: the right robotic arm turns into a rotary drill (pac_event tool 2 / 0)'


def roots(text):
    lines = text.split('\n')
    starts = [i for i, l in enumerate(lines) if re.match(r'^\[\d+\] = \{$', l)]
    blocks = []
    for s in starts:
        e = next(i for i in range(s, len(lines)) if lines[i] == '},')
        blocks.append('\n'.join(lines[s + 1:e + 1]))                 # without the "[n] = {" line
    return blocks


def root_name(block):
    m = re.findall(r'^\t\["self"\] = \{\n((?:\t\t.*\n)*?)\t\},', block + '\n', re.M)
    body = m[-1] if m else ''
    n = re.search(r'\["Name"\] = "(.*)"', body)
    return n.group(1) if n else ''


def counts(path):
    pp = ol.pp
    t = pp.load(path)
    c = Counter()
    ids = []
    urls = []
    for r in sorted(k for k in t if isinstance(k, int)):
        for depth, s, node in pp.walk(t[r]):
            cls = s.get('ClassName')
            c['parts'] += 1
            c[cls] += 1
            ids.append(s.get('UniqueID'))
            m = s.get('Model')
            if cls in ('model2', 'model') and m:
                c['model parts'] += 1
                if str(m).startswith('http'):
                    c['url models'] += 1
                    urls.append((r, s.get('Name'), m))
            if cls == 'proxy':
                c['proxies'] += 1
            if cls == 'event':
                c['events'] += 1
            if cls in ('particles', 'effect'):
                c['particle emitters'] += 1
    return t, c, ids, urls


def main():
    t3 = open(SRC, encoding='utf-8', newline='').read()
    h4 = hashlib.sha256(t3.encode('utf-8')).hexdigest()[:16]
    blocks = roots(t3)
    keep, dropped = [], []
    for b in blocks:
        nm = root_name(b)
        (dropped if nm.startswith(('thriller:', 'guitar:')) else keep).append((nm, b))
    print('eca main 4 roots: %d, dropped: %s' % (len(blocks), [d[0][:40] for d in dropped]))
    show = json.load(open(ta.SHOW_FILE))['show']
    children, js, miss = ta.build_root_children(show, base=1)
    tool_root = ol.root_block(len(keep) + 1, ta.SLUG, TITLE, ol.indent_block(children, 1))
    out = ''.join('[%d] = {\n%s\n' % (i + 1, b) for i, (nm, b) in enumerate(keep)) + tool_root
    with open(DST, 'w', encoding='utf-8', newline='') as f:
        f.write(out)
    print('wrote %s (%d bytes), %d roots; stance animation %d frames inline, IK miss %.2f' % (DST, len(out), len(keep) + 1, len(js['FrameData']), miss))
    problems = []
    if out.count('{') != out.count('}'):
        problems.append('unbalanced braces')
    t, c, ids, urls = counts(DST)
    if len(ids) != len(set(ids)):
        problems.append('duplicate UniqueIDs')
    bad = BANNED & set(k for k in c if isinstance(k, str))
    if bad:
        problems.append('banned classes %s' % bad)
    print('whole outfit:')
    for k, (heavy, limit) in LIMITS.items():
        flag = 'OVER LIMIT' if (limit and c[k] > limit) else ('heavy' if c[k] > heavy else 'ok')
        print('  %-18s %4d   (heavy above %s, limit %s)  %s' % (k, c[k], heavy, limit or '-', flag))
        if limit and c[k] > limit:
            problems.append('%s over the limit' % k)
    print('  classes:', {k: v for k, v in c.items() if k not in LIMITS and k != 'parts'})
    os.makedirs(os.path.join(ta.REPO, 'obj', 'tool'), exist_ok=True)
    for r, name, url in urls:
        if '/obj/tool/' in url:
            fn = url.split('/')[-1]
            src = os.path.join(STAGE, fn)
            if not os.path.exists(src):
                problems.append('missing ' + fn)
                continue
            if os.path.getsize(src) > 1024 * 1024:
                problems.append('%s over 1 MiB' % fn)
            shutil.copy2(src, os.path.join(ta.REPO, 'obj', 'tool', fn))
    sa = ol.standalone(ta.SLUG, TITLE, children)
    od = os.path.join(ta.REPO, 'outfits', 'tool_arm')
    os.makedirs(od, exist_ok=True)
    open(os.path.join(od, 'tool_arm_ethics.txt'), 'w', encoding='utf-8', newline='').write(sa)
    probs, n = ol.verify(sa)
    print('standalone outfit: %d ids %s' % (n, probs or 'OK'))
    print('eca main 4 unchanged: %s' % (hashlib.sha256(open(SRC, 'rb').read()).hexdigest()[:16] == h4))
    print('PROBLEMS: %s' % problems if problems else 'checks OK')


if __name__ == '__main__':
    main()
