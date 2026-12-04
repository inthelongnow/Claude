"""Shared drawing helpers for the Cayman Quest board: palette, icons, text, paths, compass, decorations."""
import math, os, re, sys, json
from shapely.geometry import Polygon, MultiPolygon, LineString, Point, box as sbox
from shapely.ops import unary_union
from shapely import affinity

import cq_geom as G
import cq_data as D
import cq_text as T

HERE = os.path.dirname(os.path.abspath(__file__))
SP = os.path.abspath(os.path.join(HERE, '..'))
ICON_DIR = os.environ.get('CQ_ICONS', os.path.join(HERE, 'assets', 'icons', 'package', 'icons'))

# ------------------------------------------------------------------ palette
C = dict(
    sea_deep='#0F5F8C', sea_mid='#1C7DAF', sea_light='#3EA6CB', sea_shallow='#71CAD9', sound='#8FDAD3',
    reef='#FFFFFF', sand='#F4E3B5', land='#CFE3A0', land_in='#B9D88C', mangrove='#93BE79',
    road='#5B6168', road_edge='#3B4046', centre='#F7D046', tile='#FFFCF2', tile_edge='#3B4046',
    ink='#1D2A33', ink_soft='#4A5A66', halo='#FFFFFF', panel='#FFFDF6', panel_edge='#1D2A33',
    boat_tile='#E9FBFF', boat_edge='#1C6E94',
    ph1='#2FB383', ph2='#F2C230', ph3='#F08A24', ph4='#D93636',
)
PHASES = [
    dict(r=(1, 10), name='Life in Paradise', col=C['ph1'], txt=['All locations open.']),
    dict(r=(11, 15), name='Tropical Storm Watch', col=C['ph2'],
         txt=['Missions that earn Preparation', 'Points score 1 extra point.']),
    dict(r=(16, 18), name='Tropical Storm Warning', col=C['ph3'],
         txt=['Beaches, tourist spots and boats close.']),
    dict(r=(19, 20), name='Island Shutdown', col=C['ph4'],
         txt=['Airport, Government Building', 'and all bars close too.']),
]


def phase_of(n):
    for p in PHASES:
        if p['r'][0] <= n <= p['r'][1]:
            return p
    return None


def f(v):
    return f'{v:.1f}'.rstrip('0').rstrip('.') if isinstance(v, float) else str(v)


def esc(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')


def path_d(coords, close=True):
    pts = list(coords)
    if close and len(pts) > 1 and pts[0] == pts[-1]:
        pts = pts[:-1]
    d = 'M' + ' L'.join(f'{x:.1f} {y:.1f}' for x, y in pts)
    return d + (' Z' if close else '')


def geom_d(g):
    if g.is_empty:
        return ''
    polys = list(g.geoms) if isinstance(g, MultiPolygon) else [g] if isinstance(g, Polygon) else []
    out = []
    for p in polys:
        out.append(path_d(p.exterior.coords))
        for i in p.interiors:
            out.append(path_d(i.coords))
    return ' '.join(out)


def smooth_d(pts):
    """Smooth open path through pts (quadratic midpoints)."""
    if len(pts) < 3:
        return path_d(pts, close=False)
    d = f'M{pts[0][0]:.1f} {pts[0][1]:.1f}'
    for i in range(1, len(pts) - 1):
        mx, my = (pts[i][0] + pts[i + 1][0]) / 2, (pts[i][1] + pts[i + 1][1]) / 2
        d += f' Q{pts[i][0]:.1f} {pts[i][1]:.1f} {mx:.1f} {my:.1f}'
    d += f' L{pts[-1][0]:.1f} {pts[-1][1]:.1f}'
    return d


# ------------------------------------------------------------------ icons
CUSTOM_ICONS = {
    'sandbags': '<rect x="1.5" y="13.2" width="10" height="6.6" rx="3.2"/><rect x="12.5" y="13.2" width="10" height="6.6" rx="3.2"/>'
                '<rect x="7" y="5.6" width="10" height="6.6" rx="3.2"/><path d="M6.5 13.2v6.6M17.5 13.2v6.6M12 5.6v6.6"/>',
    'garage': '<path d="M3 21V9.5L12 4l9 5.5V21"/><path d="M6.5 21v-8.5h11V21"/><path d="M6.5 15.2h11M6.5 18h11"/>',
}
FILLED_ICONS = {
    # meteorological tropical-cyclone symbol
    'hurricane': '<path d="M12 7.2a4.8 4.8 0 1 1 0 9.6a4.8 4.8 0 1 1 0-9.6zm0 2.6a2.2 2.2 0 1 0 0 4.4a2.2 2.2 0 1 0 0-4.4z" fill-rule="evenodd"/>'
                 '<path d="M12 7.2C11.2 3.8 13.6 1.2 18.6 1.0C15.4 2.4 14.2 4.6 14.6 7.9Z"/>'
                 '<path d="M12 16.8C12.8 20.2 10.4 22.8 5.4 23.0C8.6 21.6 9.8 19.4 9.4 16.1Z"/>',
    'stingray': '<path d="M12 3.5C14.6 6.6 18.6 8.4 22.6 9.6C19.4 11.2 15.6 13.2 12.8 16.2L12.4 22.8L11.6 22.8L11.2 16.2C8.4 13.2 4.6 11.2 1.4 9.6C5.4 8.4 9.4 6.6 12 3.5Z"/>',
    'turtle': '<ellipse cx="12" cy="12.4" rx="5.6" ry="6.8"/><circle cx="12" cy="4.2" r="2.1"/>'
              '<path d="M7.2 8.2L3.2 6.4L4.4 9.8L7.4 10.6Z"/><path d="M16.8 8.2L20.8 6.4L19.6 9.8L16.6 10.6Z"/>'
              '<path d="M7.6 16.2L4.6 18.8L7.8 18.6L9.2 17.6Z"/><path d="M16.4 16.2L19.4 18.8L16.2 18.6L14.8 17.6Z"/>',
    'starfish': '<path d="M12 1.8L14.6 9L22.2 9.2L16.2 13.8L18.4 21.2L12 16.8L5.6 21.2L7.8 13.8L1.8 9.2L9.4 9Z"/>',
    'ship': '<path d="M2.5 15.5H21.5L18.6 20.2H5.2Z"/><path d="M4.6 15.5V12.4H19.2V15.5Z"/><path d="M6.4 12.4V9.6H16.8V12.4Z"/>'
            '<path d="M8.6 9.6V6.8H11.6V9.6Z"/>',
    'sailboat': '<path d="M11.2 2.5V15.5H3.6Z"/><path d="M12.6 4.2C16.6 7.2 19.4 11.4 20 15.5H12.6Z"/><path d="M3 17H21L18.6 20.5H5.4Z"/>',
    'compass': '',
}


def lucide_inner(name):
    s = open(os.path.join(ICON_DIR, name + '.svg')).read()
    s = re.sub(r'<!--.*?-->', '', s, flags=re.S)
    m = re.search(r'<svg[^>]*>(.*)</svg>', s, re.S)
    return m.group(1).strip()


def icon_defs(names):
    out = []
    for n in sorted(names):
        if n in FILLED_ICONS:
            out.append(f'<symbol id="ic-{n}" viewBox="0 0 24 24">{FILLED_ICONS[n]}</symbol>')
        elif n in CUSTOM_ICONS:
            out.append(f'<symbol id="ic-{n}" viewBox="0 0 24 24">{CUSTOM_ICONS[n]}</symbol>')
        else:
            out.append(f'<symbol id="ic-{n}" viewBox="0 0 24 24">{lucide_inner(n)}</symbol>')
    return '\n'.join(out)


USED_ICONS = set()


def icon(name, cx, cy, size, color, sw=2.2, rot=0):
    USED_ICONS.add(name)
    x, y = cx - size / 2, cy - size / 2
    tr = f' transform="rotate({rot:.1f} {cx:.1f} {cy:.1f})"' if rot else ''
    if name in FILLED_ICONS:
        return f'<use href="#ic-{name}" x="{x:.1f}" y="{y:.1f}" width="{size:.1f}" height="{size:.1f}" fill="{color}" stroke="none"{tr}/>'
    return (f'<use href="#ic-{name}" x="{x:.1f}" y="{y:.1f}" width="{size:.1f}" height="{size:.1f}" fill="none" '
            f'stroke="{color}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round"{tr}/>')


# ------------------------------------------------------------------ text helpers
def text_el(x, y, s, key, size, fill, anchor='start', halo=None, halo_w=0, extra='', spacing=0):
    a = T.attrs(key)
    ls = f' letter-spacing="{spacing}"' if spacing else ''
    h = ''
    if halo:
        h = f' stroke="{halo}" stroke-width="{halo_w}" stroke-linejoin="round" paint-order="stroke"'
    return (f'<text x="{x:.1f}" y="{y:.1f}" {a} font-size="{size}" fill="{fill}" text-anchor="{anchor}"{ls}{h}{extra}>'
            f'{esc(s)}</text>')


LAB_FS = 19.5
LAB_LH = 20.5
CAP = 0.70   # cap height ratio for Barlow




# ------------------------------------------------------------------ panel drawings
def panel_box(x0, y0, x1, y1, fill=None, r=18, op=0.95, sw=3):
    fill = fill or C['panel']
    return (f'<rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" rx="{r}" fill="{fill}" fill-opacity="{op}" '
            f'stroke="{C["panel_edge"]}" stroke-width="{sw}"/>')


def wrap(text, key, size, maxw):
    words, lines, cur = text.split(), [], ''
    for w_ in words:
        t = (cur + ' ' + w_).strip()
        if T.width(t, key, size) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur); cur = w_
    if cur:
        lines.append(cur)
    return lines


def draw_compass(x, y):
    out = []
    r = 58
    out.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="none" stroke="#FFFFFF" stroke-width="3" stroke-opacity="0.8"/>')
    out.append(f'<path d="M{x} {y-r-18} L{x+14} {y} L{x} {y+r+10} L{x-14} {y} Z" fill="#FFFFFF" fill-opacity="0.9"/>')
    out.append(f'<path d="M{x-r-10} {y} L{x} {y-12} L{x+r+10} {y} L{x} {y+12} Z" fill="#FFFFFF" fill-opacity="0.55"/>')
    out.append(f'<path d="M{x} {y-r-18} L{x+14} {y} L{x} {y} Z" fill="#D93636"/>')
    out.append(text_el(x, y - r - 26, 'N', 'lab8', 30, '#FFFFFF', 'middle'))
    return out


def draw_deco(land, sound):
    """Small sea-life and boat silhouettes plus water names."""
    out = []
    def put(name, lon, lat, size, op=0.75, rot=0, col='#FFFFFF', dx=0, dy=0):
        x, y = G.proj(lon, lat)
        out.append(f'<g opacity="{op}">' + icon(name, x + dx, y + dy, size, col, rot=rot) + '</g>')
    # cruise ships in George Town harbour
    put('ship', -81.3990, 19.2995, 70, 0.8, dx=-60)
    put('ship', -81.4010, 19.2930, 58, 0.7, dx=-110, dy=40)
    # stingrays at the sandbar
    put('stingray', -81.3050, 19.3955, 40, 0.85, rot=-30, dx=-75, dy=-8)
    put('stingray', -81.2985, 19.3900, 32, 0.75, rot=20, dx=60, dy=30)
    # turtle off the Turtle Sanctuary
    put('turtle', -81.4260, 19.3880, 44, 0.75, rot=-35, dx=-10, dy=-40)
    # sailboat in the sound
    put('sailboat', -81.3400, 19.3700, 46, 0.75)
    # starfish off Starfish Point
    put('starfish', -81.2900, 19.3650, 30, 0.85, col='#F28C38', dx=-70, dy=-34)
    # water names
    x, y = G.proj(-81.3270, 19.3800)
    out.append(text_el(x, y + 64, 'NORTH SOUND', 'lab8', 30, '#0E6E8C', 'middle', spacing=6))
    bx, by = G.proj(-81.3330, 19.3893)
    out.append(text_el(bx, by + 40, 'Boats run in rounds 1–15', 'lab', 18, '#0B5874', 'middle', '#E9FBFF', 4.5))
    return out


def write_html(svg_path, html_path):
    css = T.css_fontfaces('file://' + os.path.abspath(T.FONT_DIR))
    svg = open(svg_path).read()
    html = f'''<!doctype html><html><head><meta charset="utf-8"><style>
{css}
@page {{ size: 27.25in 18.25in; margin: 0 }}
html, body {{ margin: 0; padding: 0; background: #fff }}
svg {{ display: block; width: 27.25in; height: 18.25in }}
</style></head><body>{svg}</body></html>'''
    open(html_path, 'w').write(html)
