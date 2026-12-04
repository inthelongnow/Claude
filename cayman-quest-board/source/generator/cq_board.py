"""Cayman Quest board v0.3: road made of squares, places beside the road, storm tracker around the edge.

Builds an SVG (then PDF/PNG through Chromium, see render.js) from:
  cq_data.py  places, garages, junctions and roads
  cq_geom.py  map projection and the road network
  art/        the designer's title logo
"""
import base64, math, os, sys
from shapely.geometry import Polygon, MultiPolygon, LineString, Point, box as sbox
from shapely.ops import unary_union, substring

import cq_geom as G
import cq_data as D
import cq_text as T
import cq_render as R            # shared drawing helpers (icons, text, paths, compass, palette)
from cq_render import C, icon, text_el, path_d, geom_d, smooth_d, esc, wrap

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(HERE, 'art')

ROAD_W = 60          # road width (0.60")
SPOT = 66            # place spot size (0.66")
GSPOT = 72           # garage spot size
DRIVE = 16           # visible driveway between road edge and spot
SPOT_OFF = ROAD_W / 2 + DRIVE + SPOT / 2

CELL_A, CELL_B = '#FFF7E1', '#F6E6BD'
ROAD_EDGE = '#3B4046'

# designer's card colours (sampled from the supplied artwork)
CARD = {
    'wha':  dict(fill='#F6D9A2', edge='#0B1660', title=['Wha’', 'Happ’nin’'], sub='Cards'),
    'good': dict(fill='#F50875', edge='#FFFFFF', title=['Good', 'Times'], sub='Points'),
    'kind': dict(fill='#00B9F6', edge='#FFFFFF', title=['Cayman-', 'kind'], sub='Points'),
    'prep': dict(fill='#01A402', edge='#FFFFFF', title=['Prepar-', 'ation'], sub='Points'),
}
YELLOW = '#FDEF02'

PH = {  # storm phases: colour, name, summary lines
    'paradise': dict(col='#2FB383', ink='#FFFFFF', name='LIFE IN PARADISE', txt=['All locations open.']),
    'watch':    dict(col='#F2C230', ink='#1D2A33', name='TROPICAL STORM WATCH',
                     txt=['Missions that earn Preparation Points score 1 extra point.']),
    'warning':  dict(col='#F08A24', ink='#FFFFFF', name='TROPICAL STORM WARNING',
                     txt=['Beaches, tourist spots and boats close.']),
    'shutdown': dict(col='#D93636', ink='#FFFFFF', name='ISLAND SHUTDOWN',
                     txt=['Airport, Gov’t Building, bars close.', 'Then the storm arrives!']),
}


def phase_key(n):
    return 'paradise' if n <= 10 else 'watch' if n <= 15 else 'warning' if n <= 18 else 'shutdown'


# ------------------------------------------------------------------ fixed layout (board units = 0.01")
M = 30                                    # margin inside the trim
CARDS = [('wha', (M, M, M + 375, M + 275)),
         ('good', (420, M, 695, M + 375)),
         ('kind', (710, M, 985, M + 375)),
         ('prep', (1000, M, 1275, M + 375))]
TOP_Y0, TOP_Y1 = M, M + 122               # round boxes along the top
BAR_Y0, BAR_Y1 = TOP_Y1 + 8, TOP_Y1 + 82  # phase bars under them
COL_X0, COL_X1 = 2530, G.TRIM_W - M       # round boxes down the right edge
VBAR_X0, VBAR_X1 = 2468, 2522             # Life in Paradise bar beside them
COL_Y0 = BAR_Y1 + 10
START_BOX = (VBAR_X0, 1630, COL_X1, G.TRIM_H - M)
TITLE_BOX = (1660, 1240, 2445, 1765)      # designer's logo (3:2)
KEY_BOX = (1655, 262, 2445, 606)
COMPASS = (190, 1170)


def top_round_boxes():
    """Rounds 20..11 right of the cards, split so the 18" fold falls in a gap."""
    left = (1290, G.FOLDS_X[1] - 8)
    right = (G.FOLDS_X[1] + 8, G.TRIM_W - M)
    gap = 8
    boxes = []
    for (a, b), rounds in ((left, [20, 19, 18, 17]), (right, [16, 15, 14, 13, 12, 11])):
        n = len(rounds)
        w = (b - a - gap * (n - 1)) / n
        for i, r in enumerate(rounds):
            x0 = a + i * (w + gap)
            boxes.append((r, (x0, TOP_Y0, x0 + w, TOP_Y1)))
    return boxes


def right_round_boxes():
    """Rounds 10..1 down the right edge, split so the 9" fold falls in a gap."""
    gap = 8
    above = (COL_Y0, G.FOLDS_Y[0] - 8, [10, 9, 8, 7, 6])
    below = (G.FOLDS_Y[0] + 8, START_BOX[1] - gap, [5, 4, 3, 2, 1])
    boxes = []
    for a, b, rounds in (above, below):
        n = len(rounds)
        h = (b - a - gap * (n - 1)) / n
        for i, r in enumerate(rounds):
            y0 = a + i * (h + gap)
            boxes.append((r, (COL_X0, y0, COL_X1, y0 + h)))
    return boxes


def reserved_areas():
    out = [sbox(*b) for _, b in CARDS]
    out.append(sbox(1285, TOP_Y0 - 5, G.TRIM_W, BAR_Y1 + 6))
    out.append(sbox(VBAR_X0 - 6, COL_Y0 - 6, G.TRIM_W, G.TRIM_H))
    out.append(sbox(*TITLE_BOX))
    out.append(sbox(*KEY_BOX))
    out.append(Point(*COMPASS).buffer(95))
    return out


# ------------------------------------------------------------------ geometry helpers
def subpath(dense, s, a, b):
    """Polyline between arc positions a < b, extrapolated straight past either end."""
    pts = []
    if a < 0:
        x, y, ang = G.point_at(dense, s, 0)
        pts.append((x + math.cos(math.radians(ang)) * a, y + math.sin(math.radians(ang)) * a))
    if b > s[-1]:
        tail_x, tail_y, tail_ang = G.point_at(dense, s, s[-1])
    line = LineString(dense)
    lo, hi = max(a, 0.0), min(b, s[-1])
    if hi > lo:
        seg = substring(line, lo, hi)
        pts += list(seg.coords) if seg.geom_type == 'LineString' else [seg.coords[0]]
    if b > s[-1]:
        ext = b - s[-1]
        pts.append((tail_x + math.cos(math.radians(tail_ang)) * ext, tail_y + math.sin(math.radians(tail_ang)) * ext))
    clean = [pts[0]]
    for p in pts[1:]:
        if math.hypot(p[0] - clean[-1][0], p[1] - clean[-1][1]) > 0.01:
            clean.append(p)
    return clean


def build_cells(squares, routes):
    """Polygon for every road square: the road itself is made of squares."""
    parts = {}
    for r in routes:
        nodes = r['nodes']
        s = r['s']
        n = len(nodes)
        for i, (nid, arc) in enumerate(nodes):
            if squares[nid]['kind'] == 'junction':
                continue
            if i == 0:
                lo = arc - (nodes[1][1] - arc) / 2 if r['ends'][0] else arc
            else:
                lo = (nodes[i - 1][1] + arc) / 2
            if i == n - 1:
                hi = arc + (arc - nodes[i - 1][1]) / 2 if r['ends'][1] else arc
            else:
                hi = (arc + nodes[i + 1][1]) / 2
            if hi - lo < 1:
                continue
            pts = subpath(r['dense'], s, lo, hi)
            if len(pts) < 2:
                continue
            poly = LineString(pts).buffer(ROAD_W / 2, cap_style=2, join_style=2, mitre_limit=3)
            parts.setdefault(nid, []).append(poly)
    return {nid: unary_union(ps) for nid, ps in parts.items()}


# ------------------------------------------------------------------ places beside the road
def place_spots(squares, routes, reserved, coast_union):
    lines = [(i, LineString(r['dense'])) for i, r in enumerate(routes)]
    node_arcs = {}
    for i, r in enumerate(routes):
        for nid, arc in r['nodes']:
            node_arcs.setdefault(nid, []).append((i, arc))
    spot_ids = [k for k, v in squares.items() if v['kind'] in ('loc', 'garage')]
    road_pts = [(v['x'], v['y']) for v in squares.values() if v['kind'] not in ('loc', 'garage')]

    def crowd(k):
        rd = squares[squares[k]['road']]
        return sum(1 for (x, y) in road_pts if abs(x - rd['x']) < 220 and abs(y - rd['y']) < 220)

    order = sorted(spot_ids, key=lambda k: -crowd(k))
    dead_end = {}
    for r in routes:
        if r['ends'][0]:
            dead_end[r['nodes'][0][0]] = -1
        if r['ends'][1]:
            dead_end[r['nodes'][-1][0]] = 1
    placed = {}
    resv = unary_union(reserved)
    for sid in order:
        v = squares[sid]
        rid = v['road']
        rd = squares[rid]
        size = GSPOT if v['kind'] == 'garage' else SPOT
        near_lines = []
        for i, ln in lines:
            arcs = [a for (ri, a) in node_arcs.get(rid, []) if ri == i]
            if not arcs:
                near_lines.append(ln)
                continue
            L = ln.length
            for a in arcs:
                if a - 95 > 0:
                    near_lines.append(substring(ln, 0, a - 95))
                if a + 95 < L:
                    near_lines.append(substring(ln, a + 95, L))
        others = unary_union([g for g in near_lines if not g.is_empty])
        # direction across the road at the turn-in square
        ang = math.radians(rd['ang'])
        tx, ty = math.cos(ang), math.sin(ang)
        nx, ny = -ty, tx
        at_sea = sid == 'stingray_city'
        lagoon = Point(G.proj(-81.3150, 19.3700))
        best = None
        base = ROAD_W / 2 + DRIVE + size / 2
        cands = []
        for side in (1, -1):
            for extra in (0, 14, 28, 46, 66):
                for shift in (0, -14, 14, -28, 28, -42, 42):
                    off = base + extra
                    cands.append((rd['x'] + side * nx * off + tx * shift, rd['y'] + side * ny * off + ty * shift,
                                  extra * 1.6 + abs(shift) * 1.3))
        if rid in dead_end:
            fwd = dead_end[rid]
            for extra in (0, 14, 28, 46):
                off = 40 + DRIVE + size / 2 + extra
                cands.append((rd['x'] + fwd * tx * off, rd['y'] + fwd * ty * off, extra * 1.6 - 30))
        lean = SPOT_PREFS.get(sid)
        for cx, cy, base_cost in cands:
                    p = Point(cx, cy)
                    sc = base_cost
                    if lean:
                        sc -= 4 * ((cx - rd['x']) * lean[0] + (cy - rd['y']) * lean[1])
                    d_road = p.distance(others) if not others.is_empty else 999
                    need = ROAD_W / 2 + size / 2 + 12
                    if d_road < need:
                        sc += (need - d_road) * 400
                    for q in placed.values():
                        d = math.hypot(q[0] - cx, q[1] - cy)
                        if d < size + 20:
                            sc += (size + 20 - d) * 500
                    bx = sbox(cx - size / 2 - 8, cy - size / 2 - 8, cx + size / 2 + 8, cy + size / 2 + 8)
                    sc += bx.intersection(resv).area * 4
                    if not sbox(40, 40, G.TRIM_W - 40, G.TRIM_H - 40).contains(bx):
                        sc += 5000
                    inside = coast_union.contains(p)
                    if at_sea:
                        sc += (0 if not inside else 3000) + p.distance(lagoon) * 2
                    elif not inside:
                        sc += 25 if D.LOCATIONS.get(sid, ('', 'x'))[1] != 'beach' else 5
                    for fx in G.FOLDS_X:
                        if abs(cx - fx) < size / 2 + 4:
                            sc += 70
                    for fy in G.FOLDS_Y:
                        if abs(cy - fy) < size / 2 + 4:
                            sc += 70
                    if best is None or sc < best[0]:
                        best = (sc, cx, cy)
        sc, cx, cy = best
        placed[sid] = (cx, cy)
        v['x'], v['y'] = cx, cy
        v['score'] = sc
    return placed


# ------------------------------------------------------------------ labels
class Placer2:
    def __init__(self, obstacles, panels, safe, named):
        self.obs = obstacles
        self.panels = panels
        self.safe = safe
        self.named = named          # sid -> Point of every spot (for ambiguity checks)
        self.placed_union = Polygon()
        folds = [sbox(x - 12, -50, x + 12, 1850) for x in G.FOLDS_X] + [sbox(-50, y - 12, 2750, y + 12) for y in G.FOLDS_Y]
        self.folds = unary_union(folds)

    def score(self, r, rank, far, own):
        s = 40.0 * r.intersection(self.placed_union).area
        s += 25.0 * r.intersection(self.obs).area
        s += 40.0 * r.intersection(self.panels).area
        s += 60.0 * r.difference(self.safe).area
        s += 8.0 * r.intersection(self.folds).area
        s += rank * 700 + (1500 if far else 0)
        po = self.named[own]
        d_own = po.distance(r)
        for k, p in self.named.items():
            if k == own or abs(p.x - po.x) > 260 or abs(p.y - po.y) > 260:
                continue
            d_o = p.distance(r)
            if d_o < d_own + 12:
                s += 900 * (d_own + 12 - d_o)
        return s

    def place(self, x, y, w, h, prefs, d0, own, fixed=None):
        dirs = {'E': (1, 0), 'W': (-1, 0), 'N': (0, -1), 'S': (0, 1),
                'NE': (0.72, -0.72), 'NW': (-0.72, -0.72), 'SE': (0.72, 0.72), 'SW': (-0.72, 0.72)}
        order = [fixed] if fixed else prefs + [k for k in dirs if k not in prefs]
        best = None
        for rank, k in enumerate(order):
            for far, d in ((False, d0), (True, d0 + 30)):
                ux, uy = dirs[k]
                x0 = x + ux * d if ux > 0 else x + ux * d - w if ux < 0 else x - w / 2
                y0 = y + uy * d if uy > 0 else y + uy * d - h if uy < 0 else y - h / 2
                r = sbox(x0, y0, x0 + w, y0 + h)
                sc = self.score(r, rank, far, own)
                if best is None or sc < best[0]:
                    best = (sc, k, x0, y0)
        sc, k, x0, y0 = best
        self.placed_union = self.placed_union.union(sbox(x0, y0, x0 + w, y0 + h).buffer(6))
        return k, x0, y0, sc


LABEL_PREFS = {'g_white': dict(prefs=['N', 'NE', 'NW'])}
# nudge a place towards one side of its road: (dx, dy) direction it should lean
SPOT_PREFS = {'g_white': (0, -1)}


# ------------------------------------------------------------------ drawing pieces
def spot_icon(sid):
    lines, cat, lon, lat, ex = D.LOCATIONS[sid]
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
    return ic


def spot_colour(sid):
    if sid in D.GARAGES:
        return D.GARAGE_COLORS[D.GARAGES[sid][0]]['fill']
    return D.CATS[D.LOCATIONS[sid][1]]['color']


def tint(hexcol, amt):
    h = hexcol.lstrip('#')
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    br, bg, bb = 0xFF, 0xF7, 0xE1
    return '#%02X%02X%02X' % (round(br + (r - br) * amt), round(bg + (g - bg) * amt), round(bb + (b - bb) * amt))


def draw_spot(sid, v):
    out = []
    x, y = v['x'], v['y']
    if v['kind'] == 'garage':
        gc = D.GARAGE_COLORS[D.GARAGES[sid][0]]
        h = GSPOT / 2
        house = [(x - h, y - h * 0.35), (x, y - h - 4), (x + h, y - h * 0.35), (x + h, y + h), (x - h, y + h)]
        out.append(f'<path d="{path_d(house + [house[0]])}" fill="{gc["fill"]}" stroke="{ROAD_EDGE}" stroke-width="5" stroke-linejoin="round"/>')
        out.append(icon('garage', x, y + 6, 46, gc['ink'], sw=2.1))
    else:
        col = spot_colour(sid)
        h = SPOT / 2
        out.append(f'<rect x="{x-h:.1f}" y="{y-h:.1f}" width="{SPOT}" height="{SPOT}" rx="11" fill="{col}" stroke="#FFFFFF" stroke-width="5"/>')
        out.append(f'<rect x="{x-h-3:.1f}" y="{y-h-3:.1f}" width="{SPOT+6}" height="{SPOT+6}" rx="13" fill="none" stroke="{ROAD_EDGE}" stroke-width="2.5"/>')
        out.append(icon(spot_icon(sid), x, y, 40, '#FFFFFF', sw=2.1))
    return out


def card_space(kind, box):
    x0, y0, x1, y1 = box
    c = CARD[kind]
    w, h = x1 - x0, y1 - y0
    out = []
    out.append(f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" rx="18" fill="{c["fill"]}" stroke="{c["edge"]}" stroke-width="7"/>')
    out.append(f'<rect x="{x0-3.5}" y="{y0-3.5}" width="{w+7}" height="{h+7}" rx="21" fill="none" stroke="#1D2A33" stroke-width="2.5"/>')
    cx = (x0 + x1) / 2
    if kind == 'wha':
        lines, fs = ['Wha’', 'Happ’nin’'], 56
    else:
        lines = [' '.join(c['title']).replace('- ', '').replace(' ', '') if kind != 'good' else 'Good Times']
        fs = 1000
        for nm in ('Preparation', 'Caymankind', 'Good Times'):
            fs = min(fs, (w - 34) / (T.width(nm, 'title', 100) / 100))
    total = len(lines) * fs * 0.98 + 40
    ty = y0 + (h - total) / 2 + fs * 0.78
    for i, t_ in enumerate(lines):
        yy = ty + i * fs * 0.98
        out.append(f'<text x="{cx:.1f}" y="{yy:.1f}" {T.attrs("title")} font-size="{fs:.1f}" text-anchor="middle" fill="{YELLOW}" '
                   f'stroke="#111111" stroke-width="{fs*0.19:.1f}" stroke-linejoin="round" paint-order="stroke">{esc(t_)}</text>')
    yy = ty + (len(lines) - 1) * fs * 0.98 + 44
    sub_fill = '#FFFFFF' if kind != 'wha' else '#0B1660'
    out.append(text_el(cx, yy, c['sub'].upper(), 'lab8', 28, sub_fill, 'middle', spacing=4))
    return out


def draw_storm_track():
    out = []
    tops = top_round_boxes()
    rights = right_round_boxes()

    def box(r, b, vertical=False):
        x0, y0, x1, y1 = b
        pk = PH[phase_key(r)]
        o = [f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{x1-x0:.1f}" height="{y1-y0:.1f}" rx="12" fill="{pk["col"]}" stroke="#1D2A33" stroke-width="3"/>',
             f'<rect x="{x0+5:.1f}" y="{y0+5:.1f}" width="{x1-x0-10:.1f}" height="{y1-y0-10:.1f}" rx="8" fill="none" stroke="#FFFFFF" stroke-opacity="0.55" stroke-width="2.5"/>']
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        o.append(f'<text x="{cx:.1f}" y="{cy+22:.1f}" {T.attrs("title")} font-size="64" text-anchor="middle" fill="{pk["ink"]}">{r}</text>')
        return o

    for r, b in tops + rights:
        out += box(r, b)

    # phase bars along the top (under the boxes)
    spans = {}
    for r, b in tops:
        k = phase_key(r)
        x0, x1 = spans.get(k, (1e9, -1e9))
        spans[k] = (min(x0, b[0]), max(x1, b[2]))
    spans['watch'] = (spans['watch'][0], G.TRIM_W - M)
    for k in ('shutdown', 'warning', 'watch'):
        x0, x1 = spans[k]
        pk = PH[k]
        out.append(f'<rect x="{x0:.1f}" y="{BAR_Y0}" width="{x1-x0:.1f}" height="{BAR_Y1-BAR_Y0}" rx="10" fill="{pk["col"]}" stroke="#1D2A33" stroke-width="3"/>')
        tx = x0 + 14
        room = x1 - x0 - 26
        fsn = min(21, 21 * room / max(T.width(pk['name'], 'lab8', 21, 1.2), 1))
        out.append(text_el(tx, BAR_Y0 + 25, pk['name'], 'lab8', round(fsn, 1), pk['ink'], spacing=1.2))
        lines = pk['txt'] if len(pk['txt']) > 1 else wrap(pk['txt'][0], 'lab6', 16.5, room)
        for i, t_ in enumerate(lines[:2]):
            fst = min(16.5, 16.5 * room / max(T.width(t_, 'lab6', 16.5), 1))
            out.append(text_el(tx, BAR_Y0 + 45 + i * 18, t_, 'lab6', round(fst, 1), pk['ink']))
    # Life in Paradise bar down the right edge (text reads upward)
    y_top = COL_Y0
    y_bot = START_BOX[1] - 8
    pk = PH['paradise']
    out.append(f'<rect x="{VBAR_X0}" y="{y_top:.1f}" width="{VBAR_X1-VBAR_X0}" height="{y_bot-y_top:.1f}" rx="10" fill="{pk["col"]}" stroke="#1D2A33" stroke-width="3"/>')
    cx = (VBAR_X0 + VBAR_X1) / 2
    ty = y_bot - 30
    out.append(f'<g transform="rotate(-90 {cx:.1f} {ty:.1f})">'
               + text_el(cx, ty - 2, pk['name'], 'lab8', 22, pk['ink'], 'start', spacing=1.2)
               + text_el(cx, ty + 18, 'Rounds 1–10. ' + pk['txt'][0], 'lab6', 17, pk['ink'], 'start')
               + '</g>')
    # start box
    x0, y0, x1, y1 = START_BOX
    out.append(f'<rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" rx="14" fill="#FFFFFF" stroke="#1D2A33" stroke-width="4"/>')
    out.append(icon('hurricane', x0 + 40, (y0 + y1) / 2, 56, '#1D2A33'))
    tx = x0 + 74
    fs = min(26, 26 * (x1 - tx - 12) / T.width('TRACKER', 'lab8', 26, 1.2))
    out.append(text_el(tx, y0 + 52, 'STORM', 'lab8', round(fs, 1), '#1D2A33', spacing=1.2))
    out.append(text_el(tx, y0 + 80, 'TRACKER', 'lab8', round(fs, 1), '#1D2A33', spacing=1.2))
    out.append(text_el(tx, y0 + 108, 'Start here', 'lab6', 19, C['ink_soft']))
    # direction arrows: up the right edge, then left along the top
    ax = (COL_X0 + COL_X1) / 2
    out.append(f'<path d="M{ax-14:.1f} {y0-2:.1f} L{ax:.1f} {y0-16:.1f} L{ax+14:.1f} {y0-2:.1f} Z" fill="#1D2A33"/>')
    return out


def draw_key(box):
    x0, y0, x1, y1 = box
    out = [R.panel_box(x0, y0, x1, y1, op=0.95)]
    pad = 20
    out.append(text_el(x0 + pad, y0 + 38, 'MAP KEY', 'lab8', 24, C['ink'], spacing=1.4))
    rows = [
        ('cat', 'beach', 'Beach *'), ('cat', 'tourist', 'Tourist spot *'), ('cat', 'bar', 'Bar'),
        ('gar', None, 'Garage'), ('boat', None, 'Boat, rounds 1–15'),
        ('sup', 'food', 'Food'), ('sup', 'home', 'Home Supplies'), ('sup', 'sand', 'Sandbags'),
        ('dlv', None, 'Caymankind drop-off'), ('shut', None, 'Closes at Shutdown'),
    ]
    colw = 212
    for i, (kind, key, label) in enumerate(rows):
        col, row = i // 5, i % 5
        cx = x0 + pad + col * colw
        cy = y0 + 70 + row * 36
        ix = cx + 16
        if kind == 'cat':
            ic = 'tree-palm' if key == 'beach' else D.CATS[key]['icon']
            out.append(f'<rect x="{ix-15}" y="{cy-15}" width="30" height="30" rx="7" fill="{D.CATS[key]["color"]}"/>')
            out.append(icon(ic, ix, cy, 20, '#FFFFFF', sw=2.3))
        elif kind in ('sup', 'dlv'):
            ic = D.SUPPLY[key]['icon'] if kind == 'sup' else 'heart-handshake'
            out.append(f'<rect x="{ix-15}" y="{cy-15}" width="30" height="30" rx="7" fill="{D.CATS["community"]["color"]}"/>')
            out.append(icon(ic, ix, cy, 20, '#FFFFFF', sw=2.3))
        elif kind == 'gar':
            h = 15
            house = [(ix - h, cy - h * 0.35), (ix, cy - h - 2), (ix + h, cy - h * 0.35), (ix + h, cy + h), (ix - h, cy + h)]
            out.append(f'<path d="{path_d(house + [house[0]])}" fill="{D.GARAGE_COLORS["red"]["fill"]}"/>')
            out.append(icon('garage', ix, cy + 2, 20, '#FFFFFF', sw=2.4))
        elif kind == 'boat':
            out.append(f'<rect x="{ix-14}" y="{cy-14}" width="28" height="28" rx="7" fill="{C["boat_tile"]}" stroke="{C["boat_edge"]}" stroke-width="2.5"/>')
            out.append(icon('sailboat', ix, cy, 17, C['boat_edge']))
        elif kind == 'shut':
            out.append(f'<circle cx="{ix}" cy="{cy}" r="13" fill="{C["ph4"]}"/>')
            out.append(icon('hurricane', ix, cy, 20, '#FFFFFF'))
        out.append(text_el(ix + 24, cy + 6.5, label, 'lab', 18, C['ink']))
    out.append(text_el(x0 + pad, y1 - 16, '* Daytime only. Green = community building.', 'lab5', 15.5, C['ink_soft']))
    nx = x0 + pad + 2 * colw + 18
    out.append(f'<line x1="{nx-14}" y1="{y0+22}" x2="{nx-14}" y2="{y1-22}" stroke="#1D2A33" stroke-opacity="0.18" stroke-width="2"/>')
    yy = y0 + 38
    out.append(text_el(nx, yy, 'TURNING IN', 'lab8', 20, C['ink'], spacing=1.2))
    for t_ in wrap('Places sit beside the road. Moving from the road into a place, or back out, counts as 1 square.',
                   'body', 16, x1 - nx - pad):
        yy += 20
        out.append(text_el(nx, yy, t_, 'body', 16, C['ink']))
    yy += 32
    out.append(text_el(nx, yy, 'SUPPLY RUNS', 'lab8', 20, C['ink'], spacing=1.2))
    for t_ in wrap('Pick up 1 card per stop; your car holds 2. Garage: +2 Preparation per card, 1 of each type. '
                   'Drop-off: +2 Caymankind per card.', 'body', 16, x1 - nx - pad):
        yy += 20
        out.append(text_el(nx, yy, t_, 'body', 16, C['ink']))
    return out


def draw_title(box):
    x0, y0, x1, y1 = box
    path = os.path.join(ART, 'title_logo.png')
    data = base64.b64encode(open(path, 'rb').read()).decode('ascii')
    return [f'<image href="data:image/png;base64,{data}" x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" preserveAspectRatio="xMidYMid meet"/>']


# ------------------------------------------------------------------ build
def build(coast_path, out_svg, proof=False):
    R.USED_ICONS.clear()
    coast = G.load_coast(coast_path)
    coast_union = unary_union(coast)
    squares, edges, routes = G.build_network()
    reserved = reserved_areas()
    place_spots(squares, routes, reserved, coast_union)
    cells = build_cells(squares, routes)

    land_routes = [r for r in routes if not r['boat']]
    road_union = unary_union([cells[n] for n in cells if not squares[n].get('boat')] +
                             [Point(v['x'], v['y']).buffer(ROAD_W / 2 + 10) for v in squares.values() if v['kind'] == 'junction'])
    spots = {k: v for k, v in squares.items() if v['kind'] in ('loc', 'garage')}
    drives = []
    for sid, v in spots.items():
        rd = squares[v['road']]
        drives.append((sid, LineString([(rd['x'], rd['y']), (v['x'], v['y'])])))

    # land = coastline + room around every road, driveway and place
    extra = [LineString(r['dense']).buffer(ROAD_W / 2 + 18, 16) for r in land_routes]
    extra += [Point(v['x'], v['y']).buffer(SPOT / 2 + 16, 16) for k, v in spots.items() if k != 'stingray_city']
    extra += [ln.buffer(20) for sid, ln in drives if sid != 'stingray_city']
    land = unary_union(coast + extra)
    land = land.buffer(14, join_style=1).buffer(-14, join_style=1)
    parts = sorted(land.geoms, key=lambda p: -p.area) if isinstance(land, MultiPolygon) else [land]
    main = Polygon(G.chaikin(list(parts[0].exterior.coords), n=2))
    land = unary_union([main] + [p for p in parts[1:] if p.area > 400])
    bleedbox = sbox(-G.BLEED, -G.BLEED, G.TRIM_W + G.BLEED, G.TRIM_H + G.BLEED)
    safe = sbox(30, 30, G.TRIM_W - 30, G.TRIM_H - 30)

    # North Sound lagoon inside the barrier reef
    reef_ll = [(-81.3628, 19.3915), (-81.3470, 19.3985), (-81.3210, 19.4040), (-81.2960, 19.4012),
               (-81.2790, 19.3890), (-81.2712, 19.3760)]
    reef_dense, _ = G.catmull_rom([G.proj(*p) for p in reef_ll], samples=16)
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

    # ---- sea
    sea = [f'<rect x="{-G.BLEED}" y="{-G.BLEED}" width="{W}" height="{H}" fill="url(#seaGrad)"/>']
    for dist, col, op in [(150, C['sea_mid'], 0.55), (95, C['sea_mid'], 0.9), (60, C['sea_light'], 0.75),
                          (32, C['sea_light'], 1.0), (15, C['sea_shallow'], 1.0)]:
        g = land.buffer(dist, 24).intersection(bleedbox)
        sea.append(f'<path d="{geom_d(g)}" fill="{col}" fill-opacity="{op}"/>')
    sea.append(f'<path d="{geom_d(sound)}" fill="{C["sound"]}"/>')
    st = squares['stingray_city']
    sea.append(f'<ellipse cx="{st["x"]:.1f}" cy="{st["y"]:.1f}" rx="78" ry="40" fill="#C9F1EA" transform="rotate(-20 {st["x"]:.1f} {st["y"]:.1f})"/>')
    sea.append(f'<path d="{path_d(reef_dense, close=False)}" fill="none" stroke="#FFFFFF" stroke-width="16" stroke-opacity="0.35" stroke-linecap="round"/>')
    sea.append(f'<path d="{path_d(reef_dense, close=False)}" fill="none" stroke="#FFFFFF" stroke-width="6" stroke-dasharray="18 7 4 7" stroke-linecap="round" opacity="0.95"/>')
    fr = land.buffer(52, 24)
    fr_line = fr.exterior if isinstance(fr, Polygon) else max(fr.geoms, key=lambda p: p.area).exterior
    fr_line = fr_line.difference(Polygon(sound.buffer(70).exterior)) if not sound.is_empty else fr_line
    for sg in (fr_line.geoms if hasattr(fr_line, 'geoms') else [fr_line]):
        if sg.length >= 60:
            sea.append(f'<path d="{path_d(sg.coords, close=False)}" fill="none" stroke="#E8FBFF" stroke-width="4" '
                       f'stroke-dasharray="1 10" stroke-linecap="round" opacity="0.75"/>')
    svg.append('<g id="sea">' + '\n'.join(sea) + '</g>')

    # ---- land
    lg = [f'<path d="{geom_d(land)}" fill="{C["sand"]}" stroke="#E2C98A" stroke-width="2"/>',
          f'<path d="{geom_d(land.buffer(-11, 16))}" fill="{C["land"]}"/>',
          f'<path d="{geom_d(land.buffer(-44, 16))}" fill="{C["land_in"]}" fill-opacity="0.85"/>']
    mg_ll = [(-81.345, 19.3025), (-81.300, 19.3050), (-81.262, 19.3190), (-81.236, 19.3300), (-81.262, 19.3420),
             (-81.300, 19.3320), (-81.335, 19.3120)]
    mg = Polygon([G.proj(*p) for p in mg_ll]).buffer(30, 16).intersection(land.buffer(-26))
    lg.append(f'<path d="{geom_d(mg)}" fill="{C["mangrove"]}" fill-opacity="0.75"/>')
    lg.append(f'<path d="{geom_d(mg)}" fill="url(#mangrovePat)"/>')
    svg.append('<g id="land">' + '\n'.join(lg) + '</g>')

    # ---- boat lanes (under everything on land)
    bl = []
    for r in routes:
        if r['boat']:
            bl.append(f'<path d="{smooth_d(r["dense"][::3] + [r["dense"][-1]])}" fill="none" stroke="#FFFFFF" stroke-width="7" '
                      f'stroke-dasharray="14 12" stroke-linecap="round" opacity="0.95"/>')
    # ---- driveways, road, squares
    rd_svg = []
    for sid, ln in drives:
        col = tint(spot_colour(sid), 0.55) if sid not in D.GARAGES else spot_colour(sid)
        if sid == 'stingray_city':
            rd_svg.append(f'<path d="{path_d(ln.coords, close=False)}" stroke="#FFFFFF" stroke-width="7" stroke-dasharray="10 8" fill="none"/>')
            continue
        rd_svg.append(f'<path d="{path_d(ln.coords, close=False)}" stroke="{ROAD_EDGE}" stroke-width="26" stroke-linecap="butt" fill="none"/>')
        rd_svg.append(f'<path d="{path_d(ln.coords, close=False)}" stroke="{col}" stroke-width="17" stroke-linecap="butt" fill="none"/>')
    land_cells = {n: g for n, g in cells.items() if not squares[n].get('boat')}
    outline = unary_union(list(land_cells.values())).buffer(3.5, join_style=2)
    rd_svg.append(f'<path d="{geom_d(outline)}" fill="{ROAD_EDGE}"/>')
    parity = {}
    for r in routes:
        for i, (nid, _) in enumerate(r['nodes']):
            parity.setdefault(nid, i % 2)
    for nid, g in land_cells.items():
        v = squares[nid]
        fill = CELL_A if parity.get(nid, 0) == 0 else CELL_B
        if v['kind'] == 'turnin':
            fill = tint(spot_colour(v['stop']), 0.16)
        rd_svg.append(f'<path d="{geom_d(g)}" fill="{fill}" stroke="{ROAD_EDGE}" stroke-width="2.5" stroke-linejoin="round"/>')
    for nid, g in cells.items():
        if squares[nid].get('boat'):
            rd_svg.append(f'<path d="{geom_d(g.buffer(-3, join_style=2))}" fill="{C["boat_tile"]}" stroke="{C["boat_edge"]}" stroke-width="3" stroke-linejoin="round"/>')
            c = g.centroid
            rd_svg.append(icon('sailboat', c.x, c.y, 26, C['boat_edge']))
    for nid, v in squares.items():
        if v['kind'] == 'junction':
            rr = ROAD_W / 2 + 9
            rd_svg.append(f'<circle cx="{v["x"]:.1f}" cy="{v["y"]:.1f}" r="{rr+3.5}" fill="{ROAD_EDGE}"/>')
            rd_svg.append(f'<circle cx="{v["x"]:.1f}" cy="{v["y"]:.1f}" r="{rr}" fill="{CELL_A}"/>')
            rd_svg.append(f'<circle cx="{v["x"]:.1f}" cy="{v["y"]:.1f}" r="{rr-11}" fill="none" stroke="{ROAD_EDGE}" stroke-width="2" stroke-dasharray="5 5" opacity="0.5"/>')
    sp_svg = []
    for sid, v in spots.items():
        sp_svg += draw_spot(sid, v)

    # ---- labels
    obstacles = unary_union([outline.buffer(4)] + [Point(v['x'], v['y']).buffer(SPOT / 2 + 8) for v in spots.values()]
                            + [ln.buffer(14) for _, ln in drives]
                            + [cells[n].buffer(6) for n in cells if squares[n].get('boat')])
    panels = unary_union(reserved)
    named = {k: Point(v['x'], v['y']) for k, v in spots.items()}
    placer = Placer2(obstacles, panels, safe, named)
    lab = []

    def crowd(k):
        a_ = spots[k]
        return sum(1 for j, b_ in spots.items() if j != k and math.hypot(b_['x'] - a_['x'], b_['y'] - a_['y']) < 220)

    for sid in sorted(spots, key=lambda k: -crowd(k)):
        v = spots[sid]
        x, y = v['x'], v['y']
        rd = squares[v['road']]
        # prefer the side away from the road
        away = math.degrees(math.atan2(y - rd['y'], x - rd['x']))
        comp = ['E', 'SE', 'S', 'SW', 'W', 'NW', 'N', 'NE'][int(((away + 22.5) % 360) // 45)]
        neighbours = {'E': ['E', 'NE', 'SE'], 'SE': ['SE', 'S', 'E'], 'S': ['S', 'SE', 'SW'], 'SW': ['SW', 'S', 'W'],
                      'W': ['W', 'NW', 'SW'], 'NW': ['NW', 'N', 'W'], 'N': ['N', 'NE', 'NW'], 'NE': ['NE', 'N', 'E']}
        pf = LABEL_PREFS.get(sid, {})
        prefs = pf.get('prefs', neighbours[comp])
        if v['kind'] == 'loc':
            lines = D.LOCATIONS[sid][0]
            ex = D.LOCATIONS[sid][4]
            w = max(T.width(s, 'lab', R.LAB_FS) for s in lines)
            h = len(lines) * R.LAB_LH
            badges = []
            if ex.get('deliver') and ex.get('supply'):
                badges.append('heart-handshake')
            if ex.get('shutdown') and D.LOCATIONS[sid][1] == 'community':
                badges.append('hurricane')
            bw = len(badges) * 26
            if badges:
                w = max(w, bw)
                h += 26
            k, x0, y0, sc = placer.place(x, y, w + 6, h + 4, prefs, pf.get('d', SPOT / 2 + 8), sid, pf.get('fixed'))
            v['label'] = (k, round(sc))
            anchor = 'start' if k in ('E', 'NE', 'SE') else 'end' if k in ('W', 'NW', 'SW') else 'middle'
            tx = x0 + 3 if anchor == 'start' else x0 + w + 3 if anchor == 'end' else x0 + (w + 6) / 2
            ty = y0 + 2 + R.LAB_FS * R.CAP + (R.LAB_LH - R.LAB_FS * R.CAP) / 2
            for i, s in enumerate(lines):
                lab.append(text_el(tx, ty + i * R.LAB_LH, s, 'lab', R.LAB_FS, C['ink'], anchor, C['halo'], 5.5))
            if badges:
                by = y0 + 2 + len(lines) * R.LAB_LH + 13
                bx = tx if anchor == 'start' else tx - bw if anchor == 'end' else tx - bw / 2
                for i, bdg in enumerate(badges):
                    bcx = bx + 13 + i * 26
                    if bdg == 'heart-handshake':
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
            k, x0, y0, sc = placer.place(x, y, w, h, prefs, pf.get('d', GSPOT / 2 + 8), sid, pf.get('fixed'))
            v['label'] = (k, round(sc))
            lab.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{w:.1f}" height="{h}" rx="14" fill="{gc["fill"]}" stroke="{ROAD_EDGE}" stroke-width="2.5"/>')
            lab.append(text_el(x0 + w / 2, y0 + h / 2 + fs * R.CAP / 2, s, 'lab8', fs, gc['ink'], 'middle', spacing=1.2))

    # district names in clear land
    dn = []
    inland = land.buffer(-10)
    for name, lon, lat in []:
        x, y = G.proj(lon, lat)
        fs = 44
        w = T.width(name, 'lab8', fs, 9)
        hh = fs * R.CAP
        best = None
        for dx in range(-260, 261, 20):
            for dy in range(-160, 161, 16):
                bx, by = x + dx, y + dy
                r = sbox(bx - w / 2, by - hh, bx + w / 2, by)
                if not inland.contains(r):
                    continue
                s_ = (r.intersection(placer.placed_union).area * 6 + r.intersection(obstacles).area * 3
                      + r.intersection(panels).area * 5 + r.intersection(placer.folds).area * 0.5 + 0.02 * (dx * dx + dy * dy))
                if best is None or s_ < best[0]:
                    best = (s_, bx, by)
        if best is None or best[0] > 1500:
            continue
        _, bx, by = best
        placer.placed_union = placer.placed_union.union(sbox(bx - w / 2, by - hh, bx + w / 2, by).buffer(20))
        dn.append(f'<text x="{bx:.1f}" y="{by:.1f}" {T.attrs("lab8")} font-size="{fs}" letter-spacing="9" fill="#3F6B3A" '
                  f'fill-opacity="0.36" text-anchor="middle">{esc(name)}</text>')

    deco = [d for d in R.draw_deco(land, sound) if 'Boats run in rounds' not in d]
    lane = [r for r in routes if r['name'] == 'boat_wb'][0]
    mx, my, mang = G.point_at(lane['dense'], lane['s'], lane['s'][-1] * 0.3)
    nxx, nyy = -math.sin(math.radians(mang)), math.cos(math.radians(mang))
    if Point(mx + nxx * 60, my + nyy * 60).distance(Point(G.proj(-81.3150, 19.3700))) > Point(mx - nxx * 60, my - nyy * 60).distance(Point(G.proj(-81.3150, 19.3700))):
        nxx, nyy = -nxx, -nyy
    deco.append(f'<g transform="rotate({mang:.1f} {mx + nxx * 62:.1f} {my + nyy * 62:.1f})">'
                + text_el(mx + nxx * 62, my + nyy * 62 + 6, 'Boats run in rounds 1–15', 'lab', 18, '#0B5874', 'middle', '#E9FBFF', 4.5) + '</g>')
    svg.append('<g id="districts">' + '\n'.join(dn) + '</g>')
    svg.append('<g id="deco">' + '\n'.join(deco) + '</g>')
    svg.append('<g id="boats">' + '\n'.join(bl) + '</g>')
    svg.append('<g id="roads">' + '\n'.join(rd_svg) + '</g>')
    svg.append('<g id="places">' + '\n'.join(sp_svg) + '</g>')
    svg.append('<g id="labels">' + '\n'.join(lab) + '</g>')

    pn = []
    for kind, bx in CARDS:
        pn += card_space(kind, bx)
    pn += draw_storm_track()
    pn += draw_key(KEY_BOX)
    pn += draw_title(TITLE_BOX)
    pn += R.draw_compass(*COMPASS)
    pn.append(text_el(42, G.TRIM_H - 58, 'Cayman Quest · prototype board v0.3 · Dec 2026', 'lab5', 14, '#FFFFFF', extra=' fill-opacity="0.75"'))
    pn.append(text_el(42, G.TRIM_H - 39, 'Coastline: © OpenStreetMap contributors (ODbL)', 'lab5', 14, '#FFFFFF', extra=' fill-opacity="0.75"'))
    svg.append('<g id="panels">' + '\n'.join(pn) + '</g>')

    if proof:
        gd = [f'<rect x="0" y="0" width="{G.TRIM_W}" height="{G.TRIM_H}" fill="none" stroke="#FF00FF" stroke-width="2"/>',
              f'<rect x="12.5" y="12.5" width="{G.TRIM_W-25}" height="{G.TRIM_H-25}" fill="none" stroke="#00AAFF" stroke-width="1.5" stroke-dasharray="8 6"/>']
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
{R.icon_defs(R.USED_ICONS)}
</defs>'''
    doc = (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
           f'width="27.25in" height="18.25in" viewBox="{vb}">\n{defs}\n' + '\n'.join(svg) + '\n</svg>')
    open(out_svg, 'w').write(doc)
    return squares, edges, routes


if __name__ == '__main__':
    coast_path, out_dir = sys.argv[1], sys.argv[2]
    proof = '--proof' in sys.argv
    sq, e, rt = build(coast_path, os.path.join(out_dir, 'board.svg'), proof=proof)
    R.write_html(os.path.join(out_dir, 'board.svg'), os.path.join(out_dir, 'board.html'))
    bad = [(k, v['score']) for k, v in sq.items() if v['kind'] in ('loc', 'garage') and v.get('score', 0) > 400]
    print('places with tight spots:', sorted(bad, key=lambda t: -t[1])[:12])
    lab = [(k, v['label']) for k, v in sq.items() if v.get('label') and v['label'][1] > 3000]
    print('labels with conflicts:', lab[:20])
