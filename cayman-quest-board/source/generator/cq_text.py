"""Text measurement with the real font files (so labels can be laid out before rendering)."""
import os
from fontTools.ttLib import TTFont

FONT_DIR = os.environ.get('CQ_FONTS', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets', 'fonts'))

FACES = {
    # key: (file, css family, css weight)
    'lab':   ('BarlowSemiCondensed-700.ttf', 'Barlow Semi Condensed', 700),
    'lab6':  ('BarlowSemiCondensed-600.ttf', 'Barlow Semi Condensed', 600),
    'lab8':  ('BarlowSemiCondensed-800.ttf', 'Barlow Semi Condensed', 800),
    'lab5':  ('BarlowSemiCondensed-500.ttf', 'Barlow Semi Condensed', 500),
    'body':  ('Barlow-500.ttf', 'Barlow', 500),
    'body4': ('Barlow-400.ttf', 'Barlow', 400),
    'body6': ('Barlow-600.ttf', 'Barlow', 600),
    'body7': ('Barlow-700.ttf', 'Barlow', 700),
    'body8': ('Barlow-800.ttf', 'Barlow', 800),
    'title': ('LilitaOne-400.ttf', 'Lilita One', 400),
}

_cache = {}


def _font(key):
    if key not in _cache:
        f = TTFont(os.path.join(FONT_DIR, FACES[key][0]))
        cmap = f.getBestCmap()
        hmtx = f['hmtx']
        upem = f['head'].unitsPerEm
        kern = {}
        _cache[key] = (cmap, hmtx, upem, kern)
    return _cache[key]


def width(text, key, size, spacing=0.0):
    cmap, hmtx, upem, _ = _font(key)
    w = 0
    for ch in text:
        g = cmap.get(ord(ch))
        if g is None:
            g = cmap.get(ord('?'))
        w += hmtx[g][0]
    return w * size / upem + spacing * max(len(text) - 1, 0)


def missing(text, key):
    cmap = _font(key)[0]
    return [ch for ch in set(text) if ord(ch) not in cmap]


def css_fontfaces(base_url):
    out = []
    seen = set()
    for key, (fn, fam, wt) in FACES.items():
        if (fam, wt) in seen:
            continue
        seen.add((fam, wt))
        out.append(f"@font-face{{font-family:'{fam}';font-weight:{wt};font-style:normal;"
                   f"src:url('{base_url}/{fn}') format('truetype');}}")
    return '\n'.join(out)


def attrs(key):
    _, fam, wt = FACES[key]
    return f"font-family=\"'{fam}'\" font-weight=\"{wt}\""
