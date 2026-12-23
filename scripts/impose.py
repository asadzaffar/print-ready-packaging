"""Repeat one finished label on a sheet, keeping vectors and spot inks.  python3 impose.py job.json out.pdf
job.json: {"sheets":[{
  "name":"180g", "source":"label.pdf", "page":1,
  "trim":[x0,y0,x1,y1],         points from top-left of the source page
  "cols":7, "rows":1,
  "flip":"x",                   turn every second label 180 deg along x or y, or null
  "gap_mm":0, "bleed_mm":3,
  "source_bleed":["top","bottom"],  label sides where the source has real, clean artwork past the trim
  "edge_fill":{"right":{"spot":"Blue"}},  sheet edges that are ONE solid colour all along and lack bleed; or {"cmyk":[0,0,0,1]}
  "inks":["Cyan","Magenta","Yellow","Black","Blue"] }]}"""
import json, sys, subprocess, pikepdf
from pikepdf import Name, Array, Dictionary
from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen
MM = 72 / 25.4; MARK = 8.5
_ft = TTFont(subprocess.run(['fc-match', '-f', '%{file}', 'Liberation Sans:bold'], capture_output=True, text=True).stdout)
_g, _c, _u = _ft.getGlyphSet(), _ft.getBestCmap(), _ft['head'].unitsPerEm
class Pen(BasePen):
    def __init__(s, x, y, k): super().__init__(_g); s.o = []; s.p = (x, y, k)
    def f(s, *q): x, y, k = s.p; return ' '.join(f'{x+a*k:.3f} {y+b*k:.3f}' for a, b in q)
    def _moveTo(s, a): s.o.append(s.f(a) + ' m')
    def _lineTo(s, a): s.o.append(s.f(a) + ' l')
    def _curveToOne(s, *a): s.o.append(s.f(*a) + ' c')
    def _closePath(s): s.o.append('h')
def text(t, x, y, size):
    k = size / _u; o = []
    for ch in t:
        n = _c.get(ord(ch), '.notdef'); p = Pen(x, y, k); _g[n].draw(p); o += p.o; x += _g[n].width * k
    return '\n'.join(o) + '\nf\n', x
def spots(res, found, d=0):
    if res is None or d > 6: return found
    for v in (res.get('/ColorSpace') or {}).values():
        if isinstance(v, pikepdf.Array) and v[0] == '/Separation': found.setdefault(str(v[1])[1:], v)
    for x in (res.get('/XObject') or {}).values():
        if x.get('/Subtype') == '/Form': spots(x.get('/Resources'), found, d + 1)
    return found
PROC = {'Cyan': '1 0 0 0 k', 'Magenta': '0 1 0 0 k', 'Yellow': '0 0 1 0 k', 'Black': '0 0 0 1 k'}
OPP = dict(left='right', right='left', top='bottom', bottom='top')
def main(job, dest):
    out = pikepdf.new()
    for s in job['sheets']:
        src = pikepdf.open(s['source']); sp = src.pages[s.get('page', 1) - 1]
        mb = [float(v) for v in sp.MediaBox]; H = mb[3] - mb[1]
        tx0, ty0, tx1, ty1 = s['trim']; x0, x1 = tx0 + mb[0], tx1 + mb[0]; y0, y1 = mb[1] + H - ty1, mb[1] + H - ty0
        w, h = x1 - x0, y1 - y0; cols, rows = s.get('cols', 1), s.get('rows', 1)
        B = s.get('bleed_mm', 3) * MM; G = s.get('gap_mm', 0) * MM
        M = B + MARK + 12; X0 = Y0 = M; X1 = X0 + cols * w + (cols - 1) * G; Y1 = Y0 + rows * h + (rows - 1) * G
        out.add_blank_page(page_size=(X1 + M, Y1 + M)); page = out.pages[-1]
        fx = out.copy_foreign(sp.as_form_xobject()); fx.BBox = Array(mb)  # default is the trim box, which cuts off bleed
        sm = spots(fx.get('/Resources'), {})
        tint = Dictionary(FunctionType=2, Domain=[0, 1], C0=[0, 0, 0, 0], C1=[1, 1, 1, 1], N=1)
        cs = Dictionary(RegAll=Array([Name.Separation, Name.All, Name.DeviceCMYK, tint])); key = {}
        for i, (n, v) in enumerate(sm.items()):
            if n not in ('All', 'None'): cs[f'/Sp{i}'] = v; key[n] = f'/Sp{i}'
        page.Resources = Dictionary(XObject=Dictionary(L=fx), ColorSpace=cs)
        def colour(d):
            if 'cmyk' in d: return ' '.join(map(str, d['cmyk'])) + ' k'
            if d['spot'] not in key: sys.exit(f"spot {d['spot']!r} not in source; found {list(key)}")
            return f"{key[d['spot']]} cs 1 scn"
        c = []
        rect = dict(left=(X0-B, Y0-B, B+.5, Y1-Y0+2*B), right=(X1-.5, Y0-B, B+.5, Y1-Y0+2*B),
                    bottom=(X0-B, Y0-B, X1-X0+2*B, B+.5), top=(X0-B, Y1-.5, X1-X0+2*B, B+.5))
        for e, d in s.get('edge_fill', {}).items(): c.append('q %s %.3f %.3f %.3f %.3f re f Q' % ((colour(d),) + rect[e]))
        have = set(s.get('source_bleed', []))
        for r in range(rows):
            for q in range(cols):
                fl = {'x': q % 2, 'y': r % 2}.get(s.get('flip'), 0)
                cx = X0 + q * (w + G); cy = Y1 - r * (h + G) - h
                room = dict(left=B if q == 0 else G/2, right=B if q == cols-1 else G/2, top=B if r == 0 else G/2, bottom=B if r == rows-1 else G/2)
                room = {k: min(B, v) if (OPP[k] if fl else k) in have else 0 for k, v in room.items()}
                m = f'-1 0 0 -1 {cx+x1:.4f} {cy+y1:.4f}' if fl else f'1 0 0 1 {cx-x0:.4f} {cy-y0:.4f}'
                c.append(f"q {cx-room['left']:.4f} {cy-room['bottom']:.4f} {w+room['left']+room['right']:.4f} {h+room['top']+room['bottom']:.4f} re W n {m} cm /L Do Q")
        c.append('q /RegAll CS 1 SCN 0.25 w')
        xs = sorted({round(v, 3) for q in range(cols) for v in (X0+q*(w+G), X0+q*(w+G)+w)}); ys = sorted({round(v, 3) for r in range(rows) for v in (Y0+r*(h+G), Y0+r*(h+G)+h)})
        dedupe = lambda a: [v for i, v in enumerate(a) if i == 0 or v - a[i-1] > .01]
        for x in dedupe(xs):
            c += [f'{x} {Y1+B:.3f} m {x} {Y1+B+MARK:.3f} l S', f'{x} {Y0-B:.3f} m {x} {Y0-B-MARK:.3f} l S']
        for y in dedupe(ys):
            c += [f'{X0-B:.3f} {y} m {X0-B-MARK:.3f} {y} l S', f'{X1+B:.3f} {y} m {X1+B+MARK:.3f} {y} l S']
        c.append('Q'); x = X0 + 4
        for n in s.get('inks') or list(PROC) + list(key):
            body, x = text(n + ' ', x, Y1 + B + MARK + 2, 6); c.append(f"q {PROC.get(n) or colour({'spot': n})}\n{body}Q")
        body, x = text(s['name'], x, Y1 + B + MARK + 2, 6); c.append('q /RegAll cs 1 scn\n' + body + 'Q')
        page.Contents = out.make_stream('\n'.join(c).encode())
        page.TrimBox = Array([X0, Y0, X1, Y1]); page.BleedBox = Array([X0-B, Y0-B, X1+B, Y1+B])
        print(f"{s['name']}: label {w/MM:.2f} x {h/MM:.2f} mm, {cols*rows} up, trimmed sheet {(X1-X0)/MM:.1f} x {(Y1-Y0)/MM:.1f} mm, spots {list(key)}")
    out.save(dest)
if __name__ == '__main__': main(json.load(open(sys.argv[1])), sys.argv[2])
