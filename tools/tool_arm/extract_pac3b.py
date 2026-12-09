"""re-extract the server's pac3 build (workshop 2390614747 temp.gma) lua sources into scratchpad/pac3b (read only, nothing is run)"""
import os
import sys
sys.path.insert(0, r'C:\Users\poopy\OneDrive\Documents\GitHub\pacmp3s\tools\outfit')
import mdl_anim as ma
GMA = r'C:\Program Files (x86)\Steam\steamapps\workshop\content\4000\2390614747\temp.gma'
OUT = sys.argv[1]
g = ma.Gma(GMA)
n = 0
for name in g.offs:
    if name.startswith('lua/pac3/') and name.endswith('.lua'):
        p = os.path.join(OUT, *name.split('/'))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, 'wb').write(g.get(name))
        n += 1
print('extracted', n, 'lua files')
