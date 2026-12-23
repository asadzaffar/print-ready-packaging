"""Report what a customer file really contains.  python3 inspect_art.py FILE [preview_dir]
Boxes and marks are printed in points from the TOP-LEFT of the page, the units impose.py wants."""
import sys, os
import pymupdf, pikepdf
from PIL import Image
f = sys.argv[1]; out = sys.argv[2] if len(sys.argv) > 2 else None
mm = lambda p: round(p / 72 * 25.4, 2)
if f.lower().endswith(('.psd', '.psb')):
    import struct
    from psd_tools import PSDImage
    p = PSDImage.open(f); w, h = p.size; d = open(f, 'rb').read(8000000); i = d.find(b'8BIM\x03\xed'); ppi = struct.unpack('>I', d[i+12:i+16])[0] / 65536 if i > 0 else 0
    print(f'PHOTOSHOP {w}x{h}px {p.color_mode.name} {ppi:.0f} ppi' + (f' = {w/ppi*25.4:.1f} x {h/ppi*25.4:.1f} mm' if ppi else '') + ': route C')
    def walk(g, n=1):
        for l in g:
            print('  ' * n + l.kind, repr(l.name)[:60], l.bbox, '' if l.visible else 'HIDDEN', repr(l.text)[:90] if l.kind == 'type' else '')
            if l.is_group(): walk(l, n + 1)
    walk(p); im = Image.open(f)   # the flattened picture Photoshop saved
    if im.mode == 'CMYK':
        import numpy as np
        a = np.asarray(im) / 2.55; t = a.sum(2); e = a[[0, -1]].reshape(-1, 4).mean(0).round().tolist()
        print(f'  total ink: max {t.max():.0f}%, over 300% on {(t > 300).mean()*100:.2f}% of the area; top/bottom edge average CMYK {e}')
    else: print('  NOT CMYK: convert with the customer profile and show the colour shift')
    if out:
        os.makedirs(out, exist_ok=True); prof = im.info.get('icc_profile'); r = im
        if im.mode == 'CMYK' and prof:
            import io; from PIL import ImageCms
            r = ImageCms.profileToProfile(im, ImageCms.ImageCmsProfile(io.BytesIO(prof)), ImageCms.createProfile('sRGB'), outputMode='RGB')
        r = r.convert('RGB'); r.thumbnail((1600, 1600)); r.save(f'{out}/psd.png')
    sys.exit()
if f.lower().rsplit('.', 1)[-1] in ('png', 'jpg', 'jpeg', 'webp', 'tif', 'tiff', 'bmp'):
    im = Image.open(f); w, h = im.size
    print(f'FLAT IMAGE {w}x{h}px mode={im.mode}: route B. Sharp at 300 dpi only up to {w/300*25.4:.0f} x {h/300*25.4:.0f} mm')
    sys.exit()
doc = pymupdf.open(f, filetype='pdf'); pk = pikepdf.open(f)
def spaces(res, found, d=0):
    if res is None or d > 6: return
    for v in (res.get('/ColorSpace') or {}).values():
        if isinstance(v, pikepdf.Array):
            t = str(v[0])
            found.add(f'spot {v[1]}' if t == '/Separation' else 'DeviceN ' + str([str(x) for x in v[1]]) if t == '/DeviceN'
                      else f"ICC {v[1].get('/N')}ch" if t == '/ICCBased' else t)
        else: found.add(str(v))
    for x in (res.get('/XObject') or {}).values():
        if x.get('/Subtype') == '/Form': spaces(x.get('/Resources'), found, d + 1)
for i, p in enumerate(doc):
    r = p.rect; s = set(); spaces(pk.pages[i].get('/Resources'), s)
    print(f'\nPAGE {i+1}: {r.width:.2f} x {r.height:.2f} pt = {mm(r.width)} x {mm(r.height)} mm')
    print('  colour spaces:', sorted(s)); print('  live fonts:', sorted({x[3] for x in p.get_fonts()}) or 'none (all outlined)')
    ppi = []
    for im in p.get_image_info():
        b = pymupdf.Rect(im['bbox']); 
        if b.width > 5 and b.height > 5:
            # compare longest sides so a rotated image is not misread
            ppi.append(round(max(im['width'], im['height']) / max(b.width, b.height) * 72))
    print('  lowest image ppi:', min(ppi) if ppi else 'no images')
    v, h, big = {}, {}, []
    for d in p.get_drawings():
        q = d['rect']
        if d['type'] == 's' and min(q.width, q.height) < .5 and 5 < max(q.width, q.height) < 45:
            (v if q.width < q.height else h).setdefault(round(q.x0 if q.width < q.height else q.y0, 2), []).append(
                (round(q.y0, 1), round(q.y1, 1)) if q.width < q.height else (round(q.x0, 1), round(q.x1, 1)))
        if d['type'] != 's' and max(q.width, q.height) > .5 * min(r.width, r.height):
            big.append([round(z, 2) for z in q])
    print('  possible vertical crop marks   x: (y0,y1)', v); print('  possible horizontal crop marks y: (x0,x1)', h)
    print('  large fills (check they pass the cut line):', big[:12])
    if out:
        os.makedirs(out, exist_ok=True); p.get_pixmap(dpi=110).save(f'{out}/page{i+1}.png')
