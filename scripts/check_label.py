"""Prove the sheet did not change the artwork: compares the first label on a sheet with the source label, ink by ink.
python3 check_label.py job.json sheets.pdf"""
import sys, json, tempfile, os, numpy as np, cv2
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from plates import separate, trim_px
Image.MAX_IMAGE_PIXELS = None
D = 600; job = json.load(open(sys.argv[1])); bad_any = False
with tempfile.TemporaryDirectory() as t:
    os.mkdir(t+'/n'); boxes, new = separate(sys.argv[2], t+'/n', D); cache = {}
    for i, s in enumerate(job['sheets'], 1):
        if s['source'] not in cache:
            d = f'{t}/o{len(cache)}'; os.mkdir(d); cache[s['source']] = separate(s['source'], d, D)[1]
        old = cache[s['source']]; k = D/72; x0, y0, x1, y1 = s['trim']; nx, ny = trim_px(boxes[i-1], D)[:2]
        W, H = int((x1-x0)*k)-6, int((y1-y0)*k)-6
        for (p, ink), f in sorted(new.items()):
            if p != i: continue
            b = np.asarray(Image.open(f).convert('L'))[ny+3:ny+3+H, nx+3:nx+3+W]
            o = old.get((s.get('page', 1), ink)); ox, oy = round(x0*k)+3, round(y0*k)+3
            a = np.asarray(Image.open(o).convert('L'))[oy:oy+H, ox:ox+W] if o else np.full_like(b, 255)
            n = np.ones((5, 5), np.uint8)   # allows for sub-pixel shift; low dpi gives false alarms on fine text
            m = int(((b.astype(int) > cv2.dilate(a, n).astype(int)+25) | (b.astype(int) < cv2.erode(a, n).astype(int)-25)).sum())
            ok = m < b.size * 2e-5 + 5; bad_any |= not ok
            print('OK ' if ok else 'BAD', s['name'], ink, f'{m} of {b.size} px differ')
sys.exit(bad_any)
