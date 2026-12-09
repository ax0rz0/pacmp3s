"""stack the per-phrase sheets into one image"""
import glob
import os

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
files = sorted(glob.glob(os.path.join(HERE, 'out', 'dance_phrase_*.png')))
ims = [Image.open(f).convert('RGB') for f in files]
w = max(i.width for i in ims)
h = sum(i.height for i in ims)
sheet = Image.new('RGB', (w, h), (255, 255, 255))
y = 0
for i in ims:
    sheet.paste(i, (0, y))
    y += i.height
p = os.path.join(HERE, 'out', 'dance_draft_phrases.png')
sheet.save(p)
print('wrote', p, sheet.size, len(ims), 'phrases')
