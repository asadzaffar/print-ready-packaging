"""Split a print PDF into one grey page per ink.  python3 plates.py sheets.pdf outdir [dpi=600] [name1,name2,...]
Writes outdir/plates.pdf, outdir/overview.png and one PNG per plate. Inks with nothing inside the trim are dropped."""
import sys, os, re, glob, subprocess, tempfile, pikepdf, img2pdf, numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
def plain_cmyk(src, dst):
    """Read the file's own CMYK numbers; otherwise Ghostscript colour-converts and K-only black text turns into 4 inks."""
    p = pikepdf.open(src)
    ok = lambda v: isinstance(v, pikepdf.Array) and len(v) == 2 and v[0] == '/ICCBased' and v[1].get('/N') == 4
    def fix(d, k=0):
        if k > 6: return
        for i in (list(d.keys()) if isinstance(d, (pikepdf.Dictionary, pikepdf.Stream)) else range(len(d))):
            v = d[i]
            if ok(v): d[i] = pikepdf.Name.DeviceCMYK
            elif isinstance(v, (pikepdf.Dictionary, pikepdf.Array)) and not v.is_indirect: fix(v, k + 1)
    for o in p.objects:
        if isinstance(o, pikepdf.Array) and len(o) and o[0] == '/ICCBased': continue
        if isinstance(o, (pikepdf.Dictionary, pikepdf.Array, pikepdf.Stream)): fix(o)
    if '/OutputIntents' in p.Root: del p.Root['/OutputIntents']
    boxes = [([float(v) for v in g.get('/TrimBox', g.MediaBox)], [float(v) for v in g.MediaBox]) for g in p.pages]
    p.save(dst); return boxes
def separate(src, d, dpi):
    boxes = plain_cmyk(src, f'{d}/_plain.pdf')
    subprocess.run(['gs', '-q', '-dSAFER', '-dNOPAUSE', '-dBATCH', '-sDEVICE=tiffsep', '-sCompression=lzw', f'-r{dpi}', f'-sOutputFile={d}/p%d.tif', f'{d}/_plain.pdf'], check=True)
    r = {}
    for f in glob.glob(glob.escape(d) + '/p*(*).tif'):
        m = re.search(r'p(\d+)\((.+)\)\.tif$', f); r[int(m[1]), m[2]] = f
    return boxes, r
def trim_px(box, dpi):
    (a, b, c, e), (mx, my, _, mt) = box; k = dpi / 72
    return tuple(round(v) for v in ((a-mx)*k, (mt-e)*k, (c-mx)*k, (mt-b)*k))
ORDER = ['Cyan', 'Magenta', 'Yellow', 'Black']
if __name__ == '__main__':
    src, out = sys.argv[1:3]; dpi = int(sys.argv[3]) if len(sys.argv) > 3 else 600
    names = sys.argv[4].split(',') if len(sys.argv) > 4 else []
    os.makedirs(out, exist_ok=True); files = []; rows = {}
    with tempfile.TemporaryDirectory() as t:
        boxes, sep = separate(src, t, dpi)
        for (p, ink) in sorted(sep, key=lambda q: (q[0], ORDER.index(q[1]) if q[1] in ORDER else 9, q[1])):
            im = Image.open(sep[p, ink]).convert('L'); cov = 100 - np.asarray(im.crop(trim_px(boxes[p-1], dpi))).mean() / 2.55
            if cov < .001: print(f'sheet {p} {ink}: empty, dropped'); continue
            nm = names[p-1] if p <= len(names) else f'sheet{p}'; fn = f"{out}/{len(files)+1:02d}_{nm}_{re.sub(r'[^A-Za-z0-9]+', '_', ink)}.png"
            im.save(fn, dpi=(dpi, dpi), compress_level=3); files.append(fn); im.thumbnail((390, 330)); rows.setdefault(p, []).append(im)
            print(f'plate {len(files)}: {nm} {ink}, {cov:.2f}% ink')
    open(f'{out}/plates.pdf', 'wb').write(img2pdf.convert(files))
    ov = Image.new('L', (max(map(len, rows.values())) * 400, len(rows) * 340), 128)
    for j, r in enumerate(rows.values()):
        for i, im in enumerate(r): ov.paste(im, (i*400+5, j*340+5))
    ov.save(f'{out}/overview.png'); print('TOTAL PLATES', len(files))
