"""Render the Cayman Quest board to SVG / HTML (then PDF + PNG through Chromium)."""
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


# ------------------------------------------------------------------ label layout
LAB_FS = 19.5
LAB_LH = 20.5
CAP = 0.70   # cap height ratio for Barlow


def loc_label_lines(sid):
    return D.LOCATIONS[sid][0]


class Placer:
    def __init__(self, squares, routes, panels, safe):
        self.named = {k: Point(v['x'], v['y']) for k, v in squares.items() if v['kind'] in ('loc', 'garage')}
        self.sq_union = unary_union([Point(v['x'], v['y']).buffer(40, 8) for v in squares.values()])
        rl = []
        for r in routes:
            rl.append(LineString(r['dense']).buffer(19 if not r['boat'] else 10))
        self.road_union = unary_union(rl)
        self.panels = unary_union(panels) if panels else Polygon()
        self.safe = safe
        self.placed = []
        self.placed_union = Polygon()
        folds = [sbox(x - 14, -50, x + 14, 1850) for x in G.FOLDS_X] + [sbox(-50, y - 14, 2750, y + 14) for y in G.FOLDS_Y]
        self.folds = unary_union(folds)

    def score(self, r, rank, far, own=None):
        s = 0.0
        if own is not None:
            po = self.named[own]
            d_own = po.distance(r)
            for k, p in self.named.items():
                if k == own or abs(p.x - po.x) > 260 or abs(p.y - po.y) > 260:
                    continue
                d_o = p.distance(r)
                if d_o < d_own + 14:
                    s += 900 * (d_own + 14 - d_o)
        s += 40.0 * r.intersection(self.placed_union).area
        s += 30.0 * r.intersection(self.sq_union).area
        s += 4.0 * r.intersection(self.road_union).area
        s += 40.0 * r.intersection(self.panels).area
        s += 60.0 * r.difference(self.safe).area
        s += 9.0 * r.intersection(self.folds).area
        s += rank * 900 + (1800 if far else 0)
        return s

    def place(self, x, y, w, h, prefs, d0=45, fixed=None, own=None):
        dirs = {
            'E': (1, 0), 'W': (-1, 0), 'N': (0, -1), 'S': (0, 1),
            'NE': (0.72, -0.72), 'NW': (-0.72, -0.72), 'SE': (0.72, 0.72), 'SW': (-0.72, 0.72),
        }
        order = prefs + [k for k in ['E', 'W', 'N', 'S', 'NE', 'NW', 'SE', 'SW'] if k not in prefs]
        if fixed:
            order = [fixed]
        best = None
        for rank, k in enumerate(order):
            for far, d in ((False, d0), (True, d0 + 34)):
                ux, uy = dirs[k]
                if ux > 0:
                    x0 = x + ux * d
                elif ux < 0:
                    x0 = x + ux * d - w
                else:
                    x0 = x - w / 2
                if uy > 0:
                    y0 = y + uy * d
                elif uy < 0:
                    y0 = y + uy * d - h
                else:
                    y0 = y - h / 2
                r = sbox(x0, y0, x0 + w, y0 + h)
                sc = self.score(r, rank if not fixed else 0, far, own)
                if best is None or sc < best[0]:
                    best = (sc, k, x0, y0, far)
                if fixed:
                    break
        sc, k, x0, y0, far = best
        r = sbox(x0, y0, x0 + w, y0 + h)
        self.placed.append(r)
        self.placed_union = self.placed_union.union(r.buffer(6))
        return k, x0, y0, sc


LABEL_PREFS = {
    'pirates_cove': dict(fixed='S'),
    'al_thompsons': dict(fixed='N', d=40),
    'g_black': dict(fixed='N'),
}

# ------------------------------------------------------------------ main build
def build(coast_path, out_svg, proof=False, overrides=None):
    USED_ICONS.clear()
    coast = G.load_coast(coast_path)
    squares, edges, routes = G.build_network()
    adj = G.graph(squares, edges)

    # land = coastline + a margin around every land road, so squares never hang into the sea
    land_roads = [LineString(r['dense']).buffer(42, 16) for r in routes if not r['boat']]
    land = unary_union(coast + land_roads)
    land = land.buffer(14, join_style=1).buffer(-14, join_style=1)
    if isinstance(land, MultiPolygon):
        parts = sorted(land.geoms, key=lambda p: -p.area)
    else:
        parts = [land]
    main = parts[0]
    main = Polygon(G.chaikin(list(main.exterior.coords), n=2))
    islands = [p for p in parts[1:] if p.area > 400]
    land = unary_union([main] + islands)

    trim = sbox(0, 0, G.TRIM_W, G.TRIM_H)
    bleedbox = sbox(-G.BLEED, -G.BLEED, G.TRIM_W + G.BLEED, G.TRIM_H + G.BLEED)
    safe = sbox(30, 30, G.TRIM_W - 30, G.TRIM_H - 30)

    # North Sound: the lagoon between the coast and the barrier reef
    from shapely.ops import substring
    reef_ll = [(-81.3628, 19.3915), (-81.3470, 19.3985), (-81.3210, 19.4040), (-81.2960, 19.4012),
               (-81.2790, 19.3890), (-81.2712, 19.3760)]
    reef_pts = [G.proj(*p) for p in reef_ll]
    reef_dense, _ = G.catmull_rom(reef_pts, samples=16)
    ring = LineString(main.exterior.coords)
    d1, d2 = ring.project(Point(reef_dense[0])), ring.project(Point(reef_dense[-1]))
    a, b = sorted([d1, d2])
    seg1 = substring(ring, a, b)
    seg2 = LineString(list(substring(ring, b, ring.length).coords) + list(substring(ring, 0, a).coords))
    probe = Point(G.proj(-81.3300, 19.3060))
    seg = seg1 if seg1.distance(probe) < seg2.distance(probe) else seg2
    sp = list(seg.coords)
    if Point(sp[0]).distance(Point(reef_dense[-1])) < Point(sp[0]).distance(Point(reef_dense[0])):
        sp = sp[::-1]
    sound = Polygon(sp + list(reversed(reef_dense))).buffer(0).difference(land)
    if isinstance(sound, MultiPolygon):
        sound = max(sound.geoms, key=lambda p: p.area)

    svg = []
    W, H = G.TRIM_W + 2 * G.BLEED, G.TRIM_H + 2 * G.BLEED
    vb = f'{-G.BLEED} {-G.BLEED} {W} {H}'

    # ---------------- sea
    sea = []
    sea.append(f'<rect x="{-G.BLEED}" y="{-G.BLEED}" width="{W}" height="{H}" fill="url(#seaGrad)"/>')
    bands = [(150, C['sea_mid'], 0.55), (95, C['sea_mid'], 0.9), (60, C['sea_light'], 0.75), (32, C['sea_light'], 1.0),
             (15, C['sea_shallow'], 1.0)]
    for dist, col, op in bands:
        g = land.buffer(dist, 24).intersection(bleedbox)
        sea.append(f'<path d="{geom_d(g)}" fill="{col}" fill-opacity="{op}"/>')
    sea.append(f'<path d="{geom_d(sound)}" fill="{C["sound"]}"/>')
    # sandbar at Stingray City
    sx, sy = G.proj(-81.3025, 19.3935)
    sea.append(f'<ellipse cx="{sx:.1f}" cy="{sy:.1f}" rx="60" ry="26" fill="#C9F1EA" transform="rotate(-25 {sx:.1f} {sy:.1f})"/>')
    # barrier reef: surf marks along the outer edge of the lagoon
    sea.append(f'<path d="{path_d(reef_dense, close=False)}" fill="none" stroke="#FFFFFF" stroke-width="16" stroke-opacity="0.35" stroke-linecap="round"/>')
    sea.append(f'<path d="{path_d(reef_dense, close=False)}" fill="none" stroke="#FFFFFF" stroke-width="6" stroke-dasharray="18 7 4 7" stroke-linecap="round" opacity="0.95"/>')
    fr = land.buffer(52, 24)
    fr_line = fr.exterior if isinstance(fr, Polygon) else max(fr.geoms, key=lambda p: p.area).exterior
    fr_line = fr_line.difference(Polygon(sound.buffer(70).exterior)) if not sound.is_empty else fr_line
    for seg in (fr_line.geoms if hasattr(fr_line, 'geoms') else [fr_line]):
        if seg.length < 60:
            continue
        sea.append(f'<path d="{path_d(seg.coords, close=False)}" fill="none" stroke="#E8FBFF" stroke-width="4" '
                   f'stroke-dasharray="1 10" stroke-linecap="round" opacity="0.75"/>')
    svg.append('<g id="sea">' + '\n'.join(sea) + '</g>')

    # ---------------- land
    lg = []
    lg.append(f'<path d="{geom_d(land)}" fill="{C["sand"]}" stroke="#E2C98A" stroke-width="2"/>')
    inner = land.buffer(-11, 16)
    lg.append(f'<path d="{geom_d(inner)}" fill="{C["land"]}"/>')
    inner2 = land.buffer(-44, 16)
    lg.append(f'<path d="{geom_d(inner2)}" fill="{C["land_in"]}" fill-opacity="0.85"/>')
    # Central Mangrove Wetland
    mg_ll = [(-81.345, 19.3025), (-81.300, 19.3050), (-81.262, 19.3190), (-81.236, 19.3300), (-81.262, 19.3420),
             (-81.300, 19.3320), (-81.335, 19.3120)]
    mg = Polygon([G.proj(*p) for p in mg_ll]).buffer(30, 16).intersection(land.buffer(-26))
    lg.append(f'<path d="{geom_d(mg)}" fill="{C["mangrove"]}" fill-opacity="0.75"/>')
    lg.append(f'<path d="{geom_d(mg)}" fill="url(#mangrovePat)"/>')
    svg.append('<g id="land">' + '\n'.join(lg) + '</g>')

    # ---------------- panels (reserved areas) — computed first so labels avoid them
    panels = []
    layout = {}
    layout['title'] = (1812, 26, 2662, 462)
    layout['cards'] = (40, 1380, 1265, 1764)
    layout['spiral'] = (2252, 1434, 318)          # cx, cy, outer radius
    layout['phases'] = (1300, 1272, 1788, 1762)
    layout['legend'] = (846, 430, 1272, 832)
    for k in ('title', 'cards', 'phases', 'legend'):
        x0, y0, x1, y1 = layout[k]
        panels.append(sbox(x0, y0, x1, y1))
    cx, cy, ro = layout['spiral']
    panels.append(Point(cx, cy).buffer(ro + 40))

    # ---------------- district + water names
    deco = []
    districts = [('WEST BAY', -81.4060, 19.3790, 0), ('GEORGE TOWN', -81.3800, 19.2975, 0),
                 ('BODDEN TOWN', -81.2600, 19.3000, -4), ('NORTH SIDE', -81.2050, 19.3410, 0),
                 ('EAST END', -81.1230, 19.3180, 0)]
    for name, lon, lat, rot in districts:
        x, y = G.proj(lon, lat)
        deco.append((name, x, y, rot))

    # ---------------- roads
    rd = []
    for r in routes:
        d = smooth_d(r['dense'][::3] + [r['dense'][-1]])
        if r['boat']:
            rd.append(f'<path d="{d}" fill="none" stroke="#FFFFFF" stroke-width="7" stroke-dasharray="14 12" stroke-linecap="round" opacity="0.95"/>')
            continue
        rd.append(f'<path d="{d}" fill="none" stroke="{C["road_edge"]}" stroke-width="40" stroke-linecap="round" stroke-linejoin="round"/>')
    for r in routes:
        if r['boat']:
            continue
        d = smooth_d(r['dense'][::3] + [r['dense'][-1]])
        rd.append(f'<path d="{d}" fill="none" stroke="{C["road"]}" stroke-width="33" stroke-linecap="round" stroke-linejoin="round"/>')
    for r in routes:
        if r['boat']:
            continue
        d = smooth_d(r['dense'][::3] + [r['dense'][-1]])
        rd.append(f'<path d="{d}" fill="none" stroke="{C["centre"]}" stroke-width="3" stroke-dasharray="10 9" stroke-linecap="butt"/>')
    svg.append('<g id="roads">' + '\n'.join(rd) + '</g>')

    # ---------------- squares
    sq = []
    T_HALF = 29      # ordinary square half-size
    L_HALF = 34      # location square half-size
    for sid, v in squares.items():
        x, y, a = v['x'], v['y'], v['ang']
        if v['kind'] in ('road', 'junction'):
            if v['boat']:
                sq.append(f'<rect x="{-T_HALF}" y="{-T_HALF}" width="{2*T_HALF}" height="{2*T_HALF}" rx="15" '
                          f'transform="translate({x:.1f} {y:.1f}) rotate({a:.1f})" fill="{C["boat_tile"]}" stroke="{C["boat_edge"]}" stroke-width="3"/>')
                sq.append(icon('sailboat', x, y, 28, C['boat_edge']))
            else:
                sq.append(f'<rect x="{-T_HALF}" y="{-T_HALF}" width="{2*T_HALF}" height="{2*T_HALF}" rx="9" '
                          f'transform="translate({x:.1f} {y:.1f}) rotate({a:.1f})" fill="{C["tile"]}" stroke="{C["tile_edge"]}" stroke-width="3"/>')
    for sid, v in squares.items():
        x, y, a = v['x'], v['y'], v['ang']
        if v['kind'] == 'loc':
            lines, cat, lon, lat, ex = D.LOCATIONS[sid]
            col = D.CATS[cat]['color']
            ic = D.CATS[cat]['icon']
            if cat == 'beach':
                ic = 'tree-palm'
            if cat == 'community':
                if ex.get('supply'):
                    ic = D.SUPPLY[ex['supply']]['icon']
                elif ex.get('deliver'):
                    ic = 'heart-handshake'
                if ex.get('icon'):
                    ic = ex['icon']
            sq.append(f'<rect x="{-L_HALF}" y="{-L_HALF}" width="{2*L_HALF}" height="{2*L_HALF}" rx="12" '
                      f'transform="translate({x:.1f} {y:.1f}) rotate({a:.1f})" fill="{col}" stroke="#FFFFFF" stroke-width="5"/>')
            sq.append(f'<rect x="{-L_HALF-3}" y="{-L_HALF-3}" width="{2*L_HALF+6}" height="{2*L_HALF+6}" rx="14" '
                      f'transform="translate({x:.1f} {y:.1f}) rotate({a:.1f})" fill="none" stroke="{C["tile_edge"]}" stroke-width="2.5"/>')
            sq.append(icon(ic, x, y, 42, '#FFFFFF', sw=2.1))
        elif v['kind'] == 'garage':
            gc = D.GARAGE_COLORS[D.GARAGES[sid][0]]
            hs = 37
            sq.append(f'<rect x="{-hs}" y="{-hs}" width="{2*hs}" height="{2*hs}" rx="6" '
                      f'transform="translate({x:.1f} {y:.1f}) rotate({a:.1f})" fill="{gc["fill"]}" stroke="{C["tile_edge"]}" stroke-width="5"/>')
            sq.append(icon('garage', x, y, 50, gc['ink'], sw=2.0))
    svg.append('<g id="squares">' + '\n'.join(sq) + '</g>')

    # ---------------- labels
    placer = Placer(squares, routes, panels, safe)
    prefs = dict(LABEL_PREFS)
    prefs.update(overrides or {})
    lab = []
    named = [k for k, v in squares.items() if v['kind'] in ('loc', 'garage')]
    def crowd(k):
        a = squares[k]
        return sum(1 for j in named if j != k and math.hypot(squares[j]['x'] - a['x'], squares[j]['y'] - a['y']) < 220)
    order = sorted(named, key=lambda k: -crowd(k))
    label_info = {}
    for sid in order:
        v = squares[sid]
        x, y = v['x'], v['y']
        if v['kind'] == 'loc':
            lines = loc_label_lines(sid)
            ex = D.LOCATIONS[sid][4]
            ws = [T.width(s, 'lab', LAB_FS) for s in lines]
            w = max(ws)
            h = len(lines) * LAB_LH
            badges = []
            if ex.get('deliver') and ex.get('supply'):
                badges.append('heart-handshake')
            if ex.get('shutdown') and D.LOCATIONS[sid][1] == 'community':
                badges.append('hurricane')
            bw = 0
            if badges:
                bw = len(badges) * 26
                w = max(w, bw)
                h += 26
            pf = prefs.get(sid, {})
            k, x0, y0, sc = placer.place(x, y, w + 6, h + 4, pf.get('prefs', ['E', 'W']), d0=pf.get('d', 42), fixed=pf.get('fixed'), own=sid)
            label_info[sid] = (k, x0, y0, w, h, sc)
            anchor = 'start' if k in ('E', 'NE', 'SE') else 'end' if k in ('W', 'NW', 'SW') else 'middle'
            tx = x0 + 3 if anchor == 'start' else x0 + w + 3 if anchor == 'end' else x0 + (w + 6) / 2
            ty = y0 + 2 + LAB_FS * CAP + (LAB_LH - LAB_FS * CAP) / 2
            for i, s in enumerate(lines):
                lab.append(text_el(tx, ty + i * LAB_LH, s, 'lab', LAB_FS, C['ink'], anchor, C['halo'], 5.5))
            if badges:
                by = y0 + 2 + len(lines) * LAB_LH + 13
                bx = tx if anchor == 'start' else tx - bw if anchor == 'end' else tx - bw / 2
                for i, b in enumerate(badges):
                    bcx = bx + 13 + i * 26
                    if b == 'heart-handshake':
                        lab.append(f'<circle cx="{bcx:.1f}" cy="{by:.1f}" r="12" fill="#D6336C" stroke="#FFFFFF" stroke-width="2.5"/>')
                        lab.append(icon('heart-handshake', bcx, by, 16, '#FFFFFF', sw=2.4))
                    else:
                        lab.append(f'<circle cx="{bcx:.1f}" cy="{by:.1f}" r="12" fill="{C["ph4"]}" stroke="#FFFFFF" stroke-width="2.5"/>')
                        lab.append(icon('hurricane', bcx, by, 19, '#FFFFFF'))
        else:
            gc = D.GARAGE_COLORS[D.GARAGES[sid][0]]
            s = f'{gc["name"].upper()} GARAGE'
            fs = 17
            w = T.width(s, 'lab8', fs, 1.2) + 22
            h = 28
            pf = prefs.get(sid, {})
            k, x0, y0, sc = placer.place(x, y, w, h, pf.get('prefs', ['S', 'N']), d0=pf.get('d', 44), fixed=pf.get('fixed'), own=sid)
            label_info[sid] = (k, x0, y0, w, h, sc)
            edge = C['tile_edge']
            lab.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{w:.1f}" height="{h}" rx="14" fill="{gc["fill"]}" stroke="{edge}" stroke-width="2.5"/>')
            lab.append(text_el(x0 + w / 2, y0 + h / 2 + fs * CAP / 2, s, 'lab8', fs, gc['ink'], 'middle', spacing=1.2))
    svg.append('<g id="labels">' + '\n'.join(lab) + '</g>')

    # district names (drawn under labels, above land) — search for a clear spot near the nominal point
    dn = []
    inland = land.buffer(-10)
    for name, x, y, rot in deco:
        fs = 44
        w = T.width(name, 'lab8', fs, 9)
        h = fs * CAP
        best = None
        for dx in range(-260, 261, 20):
            for dy in range(-160, 161, 16):
                bx, by = x + dx, y + dy
                r = sbox(bx - w / 2, by - h, bx + w / 2, by)
                if not inland.contains(r):
                    continue
                s = (r.intersection(placer.placed_union).area * 3 + r.intersection(placer.sq_union).area * 3
                     + r.intersection(placer.road_union).area + r.intersection(placer.panels).area * 5
                     + r.intersection(placer.folds).area * 0.5 + 0.02 * (dx * dx + dy * dy))
                if best is None or s < best[0]:
                    best = (s, bx, by)
        if best is None or best[0] > 1500:
            print('district label skipped:', name, None if best is None else round(best[0]))
            continue
        _, bx, by = best
        dn.append(f'<text x="{bx:.1f}" y="{by:.1f}" {T.attrs("lab8")} font-size="{fs}" letter-spacing="9" fill="#3F6B3A" '
                  f'fill-opacity="0.36" text-anchor="middle">{esc(name)}</text>')
    svg.insert(len(svg) - 3, '<g id="districts">' + '\n'.join(dn) + '</g>')

    # ---------------- panels
    pn = []
    pn += draw_title(layout['title'])
    pn += draw_cards(layout['cards'])
    pn += draw_spiral(*layout['spiral'])
    pn += draw_phases(layout['phases'])
    pn += draw_legend(layout['legend'])
    pn += draw_compass(150, 1250)
    pn.append(text_el(42, 1340, 'Cayman Quest · prototype board v0.2 · Dec 2026', 'lab5', 14, '#FFFFFF', extra=' fill-opacity="0.75"'))
    pn.append(text_el(42, 1359, 'Coastline: © OpenStreetMap contributors (ODbL)', 'lab5', 14, '#FFFFFF', extra=' fill-opacity="0.75"'))
    svg.insert(3, '<g id="deco">' + '\n'.join(draw_deco(land, sound)) + '</g>')
    svg.append('<g id="panels">' + '\n'.join(pn) + '</g>')

    if proof:
        gd = []
        gd.append(f'<rect x="0" y="0" width="{G.TRIM_W}" height="{G.TRIM_H}" fill="none" stroke="#FF00FF" stroke-width="2"/>')
        gd.append(f'<rect x="12.5" y="12.5" width="{G.TRIM_W-25}" height="{G.TRIM_H-25}" fill="none" stroke="#00AAFF" stroke-width="1.5" stroke-dasharray="8 6"/>')
        for x in G.FOLDS_X:
            gd.append(f'<line x1="{x}" y1="-12.5" x2="{x}" y2="{G.TRIM_H+12.5}" stroke="#FF0000" stroke-width="2" stroke-dasharray="14 8"/>')
        for y in G.FOLDS_Y:
            gd.append(f'<line x1="-12.5" y1="{y}" x2="{G.TRIM_W+12.5}" y2="{y}" stroke="#FF0000" stroke-width="2" stroke-dasharray="14 8"/>')
        svg.append('<g id="guides">' + '\n'.join(gd) + '</g>')

    defs = f'''<defs>
<linearGradient id="seaGrad" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="{C['sea_deep']}"/><stop offset="1" stop-color="#0B4F78"/>
</linearGradient>
<pattern id="mangrovePat" width="34" height="30" patternUnits="userSpaceOnUse">
  <path d="M5 22 q4 -9 8 0 M20 10 q4 -9 8 0" fill="none" stroke="#5E8F4E" stroke-width="2.2" stroke-linecap="round" opacity="0.7"/>
</pattern>
{icon_defs(USED_ICONS)}
</defs>'''
    doc = (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
           f'width="27.25in" height="18.25in" viewBox="{vb}">\n{defs}\n' + '\n'.join(svg) + '\n</svg>')
    open(out_svg, 'w').write(doc)
    return squares, edges, routes, adj, label_info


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


def num_badge(x, y, n, col='#1D2A33', r=17, ink='#FFFFFF'):
    return [f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{col}"/>',
            text_el(x, y + r * 0.5, str(n), 'title', r * 1.45, ink, 'middle')]


def draw_title(box):
    x0, y0, x1, y1 = box
    out = []
    cx = (x0 + x1) / 2
    fs = 117
    s1 = 'CAYMAN QUEST'
    out.append(f'<text x="{cx:.1f}" y="{y0+124}" {T.attrs("title")} font-size="{fs}" letter-spacing="2" text-anchor="middle" '
               f'fill="#FFFFFF" stroke="#0A3A5A" stroke-width="14" stroke-linejoin="round" paint-order="stroke">{s1}</text>')
    out.append(f'<text x="{cx:.1f}" y="{y0+124}" {T.attrs("title")} font-size="{fs}" letter-spacing="2" text-anchor="middle" '
               f'fill="#FFD447">{s1}</text>')
    tag = 'Prepare, help out and have fun before the storm hits!'
    out.append(text_el(cx, y0 + 172, tag, 'body6', 25, '#FFFFFF', 'middle'))
    top = y0 + 194
    mid = cx
    lb = (x0, top, mid - 9, y1)
    rb = (mid + 9, top, x1, y1)
    # ---- on your turn
    out.append(panel_box(*lb))
    px, py = lb[0] + 20, lb[1] + 38
    out.append(text_el(px, py, 'ON YOUR TURN', 'lab8', 23, C['ink'], spacing=1.4))
    steps = [
        "Draw a Wha’ Happ’nin’ card and resolve it.",
        'Roll the yellow (day) and black (night) dice.',
        'Drive up to the day roll, then up to the night roll, either way.',
        'Each phase, stop at one place to score, collect or deliver.',
    ]
    yy = py + 32
    maxw = lb[2] - lb[0] - 70
    for i, s in enumerate(steps):
        lines = wrap(s, 'body', 17.5, maxw)
        out += num_badge(px + 12, yy - 6, i + 1, r=12)
        for j, l in enumerate(lines):
            out.append(text_el(px + 33, yy + j * 20, l, 'body', 17.5, C['ink']))
        yy += 20 * len(lines) + 6
    # ---- storm arrives
    out.append(panel_box(*rb))
    px, py = rb[0] + 20, rb[1] + 38
    out.append(text_el(px, py, 'WHEN THE STORM ARRIVES', 'lab8', 23, C['ink'], spacing=1.4))
    intro = wrap('After round 20, count the shortest road distance from your car to your own garage:',
                 'body', 17.5, rb[2] - rb[0] - 40)
    yy = py + 30
    for l in intro:
        out.append(text_el(px, yy, l, 'body', 17.5, C['ink_soft']))
        yy += 20
    rows = [('At home', '+3 Preparation'), ('1–5 squares away', 'no change'), ('6–10 squares away', '−2 points'),
            ('11 or more', '−5 points')]
    yy += 12
    for a_, b_ in rows:
        out.append(text_el(px + 2, yy, a_, 'body6', 18, C['ink']))
        out.append(text_el(rb[2] - 20, yy, b_, 'body7', 18, C['ink'], 'end'))
        out.append(f'<line x1="{px+2}" y1="{yy+8}" x2="{rb[2]-20}" y2="{yy+8}" stroke="#1D2A33" stroke-opacity="0.12" stroke-width="1.5"/>')
        yy += 24
    return out


def card_space(x, y, w, h, title, sub, ic, col):
    out = []
    out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16" fill="#FFFFFF" fill-opacity="0.16" '
               f'stroke="#FFFFFF" stroke-width="4" stroke-dasharray="16 10"/>')
    out.append(f'<circle cx="{x+w/2:.1f}" cy="{y+h/2-34:.1f}" r="54" fill="{col}" stroke="#FFFFFF" stroke-width="5"/>')
    out.append(icon(ic, x + w / 2, y + h / 2 - 34, 62, '#FFFFFF', sw=2.0))
    lines = title if isinstance(title, list) else [title]
    for i, s in enumerate(lines):
        out.append(text_el(x + w / 2, y + h / 2 + 58 + i * 34, s, 'lab8', 31, '#FFFFFF', 'middle', spacing=0.5))
    for i, s in enumerate(sub):
        out.append(text_el(x + w / 2, y + h - 52 + i * 23, s, 'lab6', 19, '#E4F6FF', 'middle'))
    return out


def draw_cards(box):
    x0, y0, x1, y1 = box
    out = []
    w, h = 272, 378
    fold = G.FOLDS_X[0]
    g3 = (fold - 12 - x0 - 3 * w) / 2           # gaps among the first three cards
    xs = [x0, x0 + w + g3, x0 + 2 * (w + g3), fold + 12]
    items = [
        (["WHA’ HAPP’NIN’"], ['Draw one at the start', 'of your turn'], 'message-circle-warning', '#1F2F3D'),
        (['FOOD'], ['Supply cards', '(30)'], D.SUPPLY['food']['icon'], D.SUPPLY['food']['color']),
        (['HOME SUPPLIES'], ['Supply cards', '(30)'], D.SUPPLY['home']['icon'], D.SUPPLY['home']['color']),
        (['SANDBAGS'], ['Supply cards', '(30)'], D.SUPPLY['sand']['icon'], D.SUPPLY['sand']['color']),
    ]
    for i, (t, sub, ic, col) in enumerate(items):
        out += card_space(xs[i], y0 + 6, w, h, t, sub, ic, col)
    return out


def spiral_points(cx, cy, ro, ri, turns, n):
    """n points at equal arc spacing along an inward counter-clockwise spiral."""
    th0 = math.radians(-20)
    total = turns * 2 * math.pi
    samp = []
    steps = 4000
    for i in range(steps + 1):
        t = total * i / steps
        r = ro - (ro - ri) * (t / total)
        a = th0 - t
        samp.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    s = G.arclen(samp)
    pts = []
    for k in range(n):
        x, y, _ = G.point_at(samp, s, s[-1] * k / (n - 1))
        pts.append((x, y))
    return pts, samp


def draw_spiral(cx, cy, ro):
    out = []
    ri = 128
    pts, samp = spiral_points(cx, cy, ro - 40, ri, 1.42, 21)
    out.append(f'<circle cx="{cx}" cy="{cy}" r="{ro+18}" fill="#FFFFFF" fill-opacity="0.10"/>')
    out.append(f'<path d="{path_d(samp[::20], close=False)}" fill="none" stroke="#FFFFFF" stroke-opacity="0.33" stroke-width="96" stroke-linecap="round" stroke-linejoin="round"/>')
    out.append(f'<path d="{path_d(samp[::20], close=False)}" fill="none" stroke="#FFFFFF" stroke-opacity="0.9" stroke-width="5" stroke-dasharray="3 12" stroke-linecap="round"/>')
    out.append(f'<circle cx="{cx}" cy="{cy}" r="98" fill="#24303B" stroke="#FFFFFF" stroke-width="6"/>')
    out.append(icon('hurricane', cx, cy - 36, 60, '#FFFFFF'))
    out.append(text_el(cx, cy + 20, 'STORM', 'lab8', 27, '#FFFFFF', 'middle', spacing=1))
    out.append(text_el(cx, cy + 47, 'ARRIVES', 'lab8', 27, '#FFFFFF', 'middle', spacing=1))
    out.append(text_el(cx, cy + 72, 'Game over!', 'lab6', 18, '#FFD447', 'middle'))
    for i, (x, y) in enumerate(pts):
        if i == 0:
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="46" fill="#FFFFFF" stroke="#1D2A33" stroke-width="4"/>')
            out.append(icon('hurricane', x, y - 9, 44, '#1D2A33'))
            out.append(text_el(x, y + 31, 'START', 'lab8', 16, '#1D2A33', 'middle', spacing=1))
            continue
        ph = phase_of(i)
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="38" fill="{ph["col"]}" stroke="#FFFFFF" stroke-width="5"/>')
        ink = '#1D2A33' if ph['col'] == C['ph2'] else '#FFFFFF'
        out.append(text_el(x, y + 13, str(i), 'title', 38, ink, 'middle'))
    out.append(text_el(cx, cy - ro - 26, 'STORM TRACKER', 'lab8', 30, '#FFFFFF', 'middle', spacing=2))
    return out


def draw_phases(box):
    x0, y0, x1, y1 = box
    out = [panel_box(x0, y0, x1, y1)]
    pad = 22
    y = y0 + 42
    out.append(text_el(x0 + pad, y, 'STORM PHASES', 'lab8', 24, C['ink'], spacing=1.4))
    y += 28
    for l in wrap('Start each round by moving the Storm token 1 space.', 'body', 17.5, x1 - x0 - 2 * pad):
        out.append(text_el(x0 + pad, y, l, 'body', 17.5, C['ink_soft']))
        y += 20
    y += 30
    tx = x0 + pad + 104
    for p in PHASES:
        a_, b_ = p['r']
        out.append(f'<rect x="{x0+pad}" y="{y-26}" width="90" height="38" rx="19" fill="{p["col"]}"/>')
        ink = '#1D2A33' if p['col'] == C['ph2'] else '#FFFFFF'
        out.append(text_el(x0 + pad + 45, y + 1, f'{a_}–{b_}', 'lab8', 24, ink, 'middle'))
        out.append(text_el(tx, y + 1, p['name'], 'lab8', 23, C['ink']))
        y += 24
        for l in p['txt']:
            out.append(text_el(tx, y, l, 'body', 17.5, C['ink_soft']))
            y += 20
        y += 22
    y -= 4
    out.append(f'<line x1="{x0+pad}" y1="{y-18}" x2="{x1-pad}" y2="{y-18}" stroke="#1D2A33" stroke-opacity="0.2" stroke-width="2"/>')
    y += 6
    for l in wrap('Closed places can be driven through but not visited. From round 16, card moves are optional and cars at sea return to the nearest dock.',
                  'body', 17.5, x1 - x0 - 2 * pad):
        out.append(text_el(x0 + pad, y, l, 'body', 17.5, C['ink']))
        y += 20
    return out


def draw_legend(box):
    x0, y0, x1, y1 = box
    out = [panel_box(x0, y0, x1, y1, op=0.95)]
    pad = 18
    tx0 = x0 + pad + 46          # text column starts right of the fold
    y = y0 + 40
    out.append(text_el(tx0, y, 'MAP KEY', 'lab8', 24, C['ink'], spacing=1.4))
    y += 16
    rows = [
        ('cat', 'beach', 'Beach *'), ('sup', 'food', 'Food'),
        ('cat', 'tourist', 'Tourist spot *'), ('sup', 'home', 'Home Supplies'),
        ('cat', 'bar', 'Bar'), ('sup', 'sand', 'Sandbags'),
        ('gar', None, 'Garage'), ('dlv', None, 'Caymankind drop-off'),
        ('boat', None, 'Boat, rounds 1–15'), ('shut', None, 'Closes at Shutdown'),
    ]
    col2 = x0 + 196
    for i, (kind, key, label) in enumerate(rows):
        cxl = (x0 + pad) if i % 2 == 0 else col2
        cy_ = y + 22 + (i // 2) * 36
        ix = cxl + 16 + (10 if i % 2 == 0 else 0)
        if kind == 'cat':
            col = D.CATS[key]['color']
            ic = 'tree-palm' if key == 'beach' else D.CATS[key]['icon']
            out.append(f'<rect x="{ix-15}" y="{cy_-15}" width="30" height="30" rx="7" fill="{col}"/>')
            out.append(icon(ic, ix, cy_, 20, '#FFFFFF', sw=2.3))
        elif kind == 'sup':
            out.append(f'<rect x="{ix-15}" y="{cy_-15}" width="30" height="30" rx="7" fill="{D.CATS["community"]["color"]}"/>')
            out.append(icon(D.SUPPLY[key]['icon'], ix, cy_, 20, '#FFFFFF', sw=2.3))
        elif kind == 'dlv':
            out.append(f'<rect x="{ix-15}" y="{cy_-15}" width="30" height="30" rx="7" fill="{D.CATS["community"]["color"]}"/>')
            out.append(icon('heart-handshake', ix, cy_, 20, '#FFFFFF', sw=2.3))
        elif kind == 'gar':
            out.append(f'<rect x="{ix-15}" y="{cy_-15}" width="30" height="30" rx="4" fill="{D.GARAGE_COLORS["red"]["fill"]}"/>')
            out.append(icon('garage', ix, cy_, 22, '#FFFFFF', sw=2.2))
        elif kind == 'boat':
            out.append(f'<rect x="{ix-14}" y="{cy_-14}" width="28" height="28" rx="8" fill="{C["boat_tile"]}" stroke="{C["boat_edge"]}" stroke-width="2.5"/>')
            out.append(icon('sailboat', ix, cy_, 17, C['boat_edge']))
        elif kind == 'shut':
            out.append(f'<circle cx="{ix}" cy="{cy_}" r="13" fill="{C["ph4"]}"/>')
            out.append(icon('hurricane', ix, cy_, 20, '#FFFFFF'))
        out.append(text_el(ix + 24, cy_ + 6.5, label, 'lab', 18.5, C['ink']))
    y = y + 22 + 5 * 36 - 6
    out.append(text_el(tx0, y, '* Daytime only. Green = community building.', 'lab5', 16, C['ink_soft']))
    y += 16
    out.append(f'<line x1="{tx0}" y1="{y}" x2="{x1-pad}" y2="{y}" stroke="#1D2A33" stroke-opacity="0.2" stroke-width="2"/>')
    y += 27
    out.append(text_el(tx0, y, 'SUPPLY RUNS', 'lab8', 20, C['ink'], spacing=1.2))
    notes = ['Pick up 1 card per stop. Your car holds 2.',
             'Garage: +2 Preparation per card,',
             'max 1 card of each type.',
             'Drop-off: +2 Caymankind per card.']
    for s in notes:
        y += 21
        out.append(text_el(tx0, y, s, 'body', 16.5, C['ink']))
    return out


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


if __name__ == '__main__':
    coast_path, out_dir = sys.argv[1], sys.argv[2]
    proof = '--proof' in sys.argv
    sq, edges, routes, adj, li = build(coast_path, os.path.join(out_dir, 'board.svg'), proof=proof)
    write_html(os.path.join(out_dir, 'board.svg'), os.path.join(out_dir, 'board.html'))
    print('squares', len(sq))
    for k, v in li.items():
        if v[5] > 3000:
            print('label conflict', k, v[0], round(v[5]))
