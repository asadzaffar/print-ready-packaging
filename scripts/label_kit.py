"""Helpers for rebuilding a label as a CMYK vector PDF with reportlab (route B).
from label_kit import *;  c = new_label('label.pdf', w_mm, h_mm, bleed_mm=3)   origin = bottom-left of the TRIM, units = points (use mm(...))
All text becomes outlines, shaped with HarfBuzz, so Urdu joins properly and no fonts are needed at the press."""
import io, uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen
from reportlab.pdfgen import canvas
from reportlab.lib.colors import CMYKColor, CMYKColorSep
from PIL import Image, ImageCms
BLACK = CMYKColor(0, 0, 0, 1); WHITE = CMYKColor(0, 0, 0, 0)
mm = lambda v: v * 72 / 25.4
def cmyk(c, m, y, k): return CMYKColor(c, m, y, k)
def spot(name, c, m, y, k): return CMYKColorSep(c, m, y, k, spotName=name)
def new_label(path, w, h, bleed_mm=3):
    b = mm(bleed_mm); W, H = mm(w), mm(h); c = canvas.Canvas(path, pagesize=(W+2*b, H+2*b))  # no enforceColorSpace: it turns dark CMYK mixes into plain black
   
    c.setTrimBox((b, b, b+W, b+H)); c.setBleedBox((0, 0, W+2*b, H+2*b)); c.translate(b, b); return c
class _Pen(BasePen):
    def __init__(s, gs, p, x, y, k): super().__init__(gs); s.p = p; s.t = lambda a: (x+a[0]*k, y+a[1]*k)
    def _moveTo(s, a): s.p.moveTo(*s.t(a))
    def _lineTo(s, a): s.p.lineTo(*s.t(a))
    def _curveToOne(s, a, b, c): s.p.curveTo(*s.t(a), *s.t(b), *s.t(c))
    def _closePath(s): s.p.close()
_F = {}
def text(c, s, x, y, font_file, size, colour=BLACK, align='left', max_width=None, index=0):
    """Draw outlined text; returns its width. Shrinks to max_width. Raises if the font lacks a character."""
    if (font_file, index) not in _F:
        ft = TTFont(font_file, fontNumber=index if font_file.lower().endswith(('.ttc', '.otc')) else -1)
        _F[font_file, index] = (ft, ft.getGlyphSet(), hb.Font(hb.Face(hb.Blob.from_file_path(font_file), index)))
    ft, gs, hf = _F[font_file, index]; buf = hb.Buffer(); buf.add_str(s); buf.guess_segment_properties(); hb.shape(hf, buf)
    if any(i.codepoint == 0 for i in buf.glyph_infos): raise ValueError(f'{font_file} has no glyph for something in {s!r}')
    u = ft['head'].unitsPerEm; adv = sum(p.x_advance for p in buf.glyph_positions); k = size/u
    if max_width and adv*k > max_width: k = max_width/adv
    x -= {'left': 0, 'center': adv*k/2, 'right': adv*k}[align]; p = c.beginPath(); order = ft.getGlyphOrder(); cx = cy = 0
    for g, o in zip(buf.glyph_infos, buf.glyph_positions):
        gs[order[g.codepoint]].draw(_Pen(gs, p, x+(cx+o.x_offset)*k, y+(cy+o.y_offset)*k, k)); cx += o.x_advance; cy += o.y_advance
    c.setFillColor(colour); c.drawPath(p, stroke=0, fill=1, fillMode=1); return adv*k
def check_digit(d12):
    return str(-sum(int(v)*(3 if i % 2 else 1) for i, v in enumerate(d12)) % 10)
def ean13(c, code, x, y, height, font_file, module_mm=.33):
    """100% K barcode on a white box. Pass the customer's own 13 digits (12-digit UPC: prefix 0). Never invent one."""
    if len(code) != 13 or not code.isdigit() or check_digit(code[:12]) != code[12]: raise ValueError('barcode number fails its check digit: ask the customer')
    L = '0001101 0011001 0010011 0111101 0100011 0110001 0101111 0111011 0110111 0001011'.split()
    R = [''.join('10'[int(b)] for b in q) for q in L]; Gc = [q[::-1] for q in R]
    par = 'LLLLLL LLGLGG LLGGLG LLGGGL LGLLGG LGGLLG LGGGLL LGLGLG LGLGGL LGGLGL'.split()[int(code[0])]
    bits = '101' + ''.join((L if q == 'L' else Gc)[int(d)] for q, d in zip(par, code[1:7])) + '01010' + ''.join(R[int(d)] for d in code[7:]) + '101'
    m = mm(module_mm); q = 11*m; fs = 9*module_mm/.33; low = fs*.95
    c.setFillColor(WHITE); c.rect(x, y, 113*m, height+low+2*m, stroke=0, fill=1); c.setFillColor(BLACK); i = 0
    while i < 95:
        j = i
        while j < 95 and bits[j] == bits[i]: j += 1
        if bits[i] == '1':
            g = low*.5 if i < 3 or 45 <= i < 50 or i >= 92 else 0; c.rect(x+q+i*m, y+low-g+m, (j-i)*m, height+g, stroke=0, fill=1)
        i = j
    text(c, code[0], x+q-3*m, y+m, font_file, fs, align='right')
    text(c, code[1:7], x+q+24*m, y+m, font_file, fs, align='center', max_width=40*m); text(c, code[7:], x+q+71*m, y+m, font_file, fs, align='center', max_width=40*m)
    return 113*m
def photo(c, img, x, y, w, h, cmyk_icc='/usr/share/color/icc/ghostscript/default_cmyk.icc'):
    """Place an RGB/RGBA image (path or PIL) as CMYK, transparency kept as a mask. Returns ppi; aim for 300 at final size."""
    im = Image.open(img) if isinstance(img, str) else img; a = im.getchannel('A') if 'A' in im.getbands() else None
    q = im if im.mode == 'CMYK' else ImageCms.profileToProfile(im.convert('RGB'), ImageCms.createProfile('sRGB'), cmyk_icc, outputMode='CMYK')
    import zlib; from reportlab.pdfbase import pdfdoc
    def x_obj(i, cs, extra={}):
        o = pdfdoc.PDFStream(content=zlib.compress(i.tobytes(), 9)); o.filters = []
        o.dictionary = pdfdoc.PDFDictionary({'Type': '/XObject', 'Subtype': '/Image', 'Width': i.width, 'Height': i.height, 'ColorSpace': cs, 'BitsPerComponent': 8, 'Filter': '/FlateDecode', **extra}); return o
    n = f'kit{len(c._doc.idToObject)}'; ex = {'SMask': c._doc.Reference(x_obj(a, '/DeviceGray'), n+'m')} if a else {}
    reg = c._doc.getXObjectName(n); o = x_obj(q, '/DeviceCMYK', ex); c._setXObjects(o); c._doc.Reference(o, reg); c._doc.addForm(n, o)
    c._formsinuse.append(n); c._currentPageHasImages = 1; c.saveState(); c._code.append(f'{w:.3f} 0 0 {h:.3f} {x:.3f} {y:.3f} cm /{reg} Do'); c.restoreState()
    return round(min(q.width/w, q.height/h)*72)
def trace_black(c, dark, x, y, px, scale=8):
    """Turn black text or line art from a picture into crisp 100% K vectors, same shapes, no font needed.
    dark = 2-D float array, 0 paper .. 1 full black (CMYK art: K/255, or total ink / its peak). x, y = TOP-left in points, px = points per pixel.
    Only for solid black art of about 300 ppi. Fine grey detail or photos: keep as an image."""
    import subprocess, tempfile, os, cv2, pikepdf
    m = cv2.resize(dark.clip(0, 1).astype('float32'), None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC) > .5; h, w = m.shape; o = []
    with tempfile.TemporaryDirectory() as t:
        Image.fromarray(~m).save(t+'/a.pbm'); subprocess.run(['potrace', '-b', 'pdf', '-t', '6', '-O', '0.3', '-c', '-r', '72', t+'/a.pbm', '-o', t+'/a.pdf'], check=True)
        with pikepdf.open(t+'/a.pdf') as p:
            for a, op in pikepdf.parse_content_stream(p.pages[0]):
                if str(op) not in ('rg', 'RG', 'g', 'G', 'k', 'K'): o.append(' '.join(map(str, a)) + f' {op}')
    c._code.append(f'q {px/scale} 0 0 {px/scale} {x} {y-h*px/scale} cm 0 0 0 1 k\n' + '\n'.join(o) + '\nQ')
def ease_ink(img, limit=300):
    """Cap total ink of a CMYK image by easing only C, M and Y where it is over the limit. Returns (image, share changed)."""
    import numpy as np
    a = np.asarray(img).astype('float32'); s = a[..., :3].sum(2); m = limit*2.55 - a[..., 3]; k = np.where(s > m, m/np.maximum(s, 1), 1)
    a = a.copy(); a[..., :3] *= k[..., None]; return Image.fromarray(a.round().clip(0, 255).astype('uint8'), 'CMYK'), float((k < 1).mean())
