"""Geometry for the Cayman Quest board: projection/warp, coastline, road squares, graph."""
import json, math
from collections import deque
from shapely.geometry import Polygon, MultiPolygon, LineString, Point
from shapely.ops import unary_union

import cq_data as D

# ---------------- board units: 1 unit = 0.01 inch (trim space) ----------------
TRIM_W, TRIM_H = 2700, 1800
BLEED = 12.5
FOLDS_X = [900, 1800]
FOLDS_Y = [900]

# ---------------- projection: a "rubber sheet" that gives busy George Town more room ----------------
LON_C, LAT_C = -81.381, 19.309
KX = 111.32 * math.cos(math.radians(LAT_C))
KY = 110.57


def to_km(lon, lat):
    return ((lon - LON_C) * KX, (lat - LAT_C) * KY)


def from_km(x, y):
    return (LON_C + x / KX, LAT_C + y / KY)


def pchip(xs, ys):
    """Monotone cubic interpolation (Fritsch-Carlson); extrapolates linearly."""
    n = len(xs)
    h = [xs[i + 1] - xs[i] for i in range(n - 1)]
    dl = [(ys[i + 1] - ys[i]) / h[i] for i in range(n - 1)]
    m = [0.0] * n
    m[0], m[-1] = dl[0], dl[-1]
    for i in range(1, n - 1):
        if dl[i - 1] * dl[i] <= 0:
            m[i] = 0.0
        else:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / dl[i - 1] + w2 / dl[i])

    def f(x):
        if x <= xs[0]:
            return ys[0] + m[0] * (x - xs[0])
        if x >= xs[-1]:
            return ys[-1] + m[-1] * (x - xs[-1])
        lo, hi = 0, n - 1
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if xs[mid] <= x:
                lo = mid
            else:
                hi = mid
        i = lo
        t = (x - xs[i]) / h[i]
        h00 = 2 * t ** 3 - 3 * t ** 2 + 1
        h10 = t ** 3 - 2 * t ** 2 + t
        h01 = -2 * t ** 3 + 3 * t ** 2
        h11 = t ** 3 - t ** 2
        return h00 * ys[i] + h10 * h[i] * m[i] + h01 * ys[i + 1] + h11 * h[i] * m[i + 1]
    return f


LON_K = [-81.428, -81.398, -81.375, -81.335, -81.270, -81.083]
X_K   = [70,      390,     660,     1040,    1435,    2350]
LAT_K = [19.263, 19.290, 19.310, 19.340, 19.370, 19.398]
Y_KW  = [1722,   1418,   1185,   945,    705,    478]
FX = pchip(LON_K, X_K)
FYW = pchip(LAT_K, Y_KW)
LAT_E0, Y_E0, K_E = 19.325, 905.0, 7350.0     # east of Red Bay: gentler vertical scale
W_LON0, W_LON1 = -81.350, -81.285


def fye(lat):
    return Y_E0 + (LAT_E0 - lat) * K_E


def wgt(lon):
    if lon <= W_LON0:
        return 1.0
    if lon >= W_LON1:
        return 0.0
    t = (lon - W_LON0) / (W_LON1 - W_LON0)
    return 1 - (t * t * (3 - 2 * t))


def proj(lon, lat):
    w = wgt(lon)
    return (FX(lon), w * FYW(lat) + (1 - w) * fye(lat))


def fisheye(x, y):   # kept for the coastline pipeline (km in, km out)
    return (x, y)


# ---------------- coastline ----------------
def chaikin(coords, n=3, closed=True):
    pts = list(coords)
    if closed and pts[0] == pts[-1]:
        pts = pts[:-1]
    for _ in range(n):
        out = []
        m = len(pts)
        rng = range(m) if closed else range(m - 1)
        for i in rng:
            p, q = pts[i], pts[(i + 1) % m]
            out.append((0.75 * p[0] + 0.25 * q[0], 0.75 * p[1] + 0.25 * q[1]))
            out.append((0.25 * p[0] + 0.75 * q[0], 0.25 * p[1] + 0.75 * q[1]))
        if not closed:
            out = [pts[0]] + out + [pts[-1]]
        pts = out
    if closed:
        pts.append(pts[0])
    return pts


def load_coast(path):
    polys = json.load(open(path))
    km = []
    for p in polys:
        ring = [to_km(lon, lat) for lon, lat in p[0]]
        km.append(Polygon(ring).buffer(0))
    u = unary_union(km)
    # morphological closing joins West Bay to the Seven Mile strip and removes canal slivers
    u = u.buffer(0.30, join_style=1).buffer(-0.30, join_style=1)
    geoms = list(u.geoms) if isinstance(u, MultiPolygon) else [u]
    out = []
    for g in geoms:
        if g.area < 0.05:
            continue
        ext = LineString(g.exterior.coords).segmentize(0.08)
        pts = [proj(*from_km(x, y)) for x, y in ext.coords]
        bp = Polygon(pts).buffer(0)
        bp = bp.buffer(10, join_style=1).buffer(-10, join_style=1).simplify(1.2)
        if isinstance(bp, MultiPolygon):
            bp = max(bp.geoms, key=lambda q: q.area)
        sm = chaikin(list(bp.exterior.coords), n=3)
        out.append(Polygon(sm))
    out.sort(key=lambda q: -q.area)
    return out


# ---------------- smooth road curves ----------------
def catmull_rom(P, samples=24):
    """Centripetal Catmull-Rom through points P. Returns dense pts and index of each control point."""
    n = len(P)
    if n == 2:
        dense = [(P[0][0] + (P[1][0] - P[0][0]) * t / samples, P[0][1] + (P[1][1] - P[0][1]) * t / samples)
                 for t in range(samples + 1)]
        return dense, [0, samples]
    ext = [(2 * P[0][0] - P[1][0], 2 * P[0][1] - P[1][1])] + list(P) + [(2 * P[-1][0] - P[-2][0], 2 * P[-1][1] - P[-2][1])]
    dense, idx = [], []
    for i in range(1, n):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]

        def tj(ti, a, b):
            return ti + max(math.hypot(b[0] - a[0], b[1] - a[1]), 1e-6) ** 0.5
        t0 = 0.0
        t1 = tj(t0, p0, p1)
        t2 = tj(t1, p1, p2)
        t3 = tj(t2, p2, p3)
        if i == 1:
            idx.append(0)
        for k in range(samples + (1 if i == n - 1 else 0)):
            if k == 0 and i > 1:
                continue
            t = t1 + (t2 - t1) * k / samples
            A1 = [((t1 - t) * p0[j] + (t - t0) * p1[j]) / (t1 - t0) for j in (0, 1)]
            A2 = [((t2 - t) * p1[j] + (t - t1) * p2[j]) / (t2 - t1) for j in (0, 1)]
            A3 = [((t3 - t) * p2[j] + (t - t2) * p3[j]) / (t3 - t2) for j in (0, 1)]
            B1 = [((t2 - t) * A1[j] + (t - t0) * A2[j]) / (t2 - t0) for j in (0, 1)]
            B2 = [((t3 - t) * A2[j] + (t - t1) * A3[j]) / (t3 - t1) for j in (0, 1)]
            C = [((t2 - t) * B1[j] + (t - t1) * B2[j]) / (t2 - t1) for j in (0, 1)]
            dense.append((C[0], C[1]))
        idx.append(len(dense) - 1)
    return dense, idx


def arclen(pts):
    s = [0.0]
    for a, b in zip(pts, pts[1:]):
        s.append(s[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    return s


def point_at(pts, s, d):
    """Position and tangent angle (deg) at arc length d."""
    if d <= 0:
        i = 0
    elif d >= s[-1]:
        i = len(s) - 2
    else:
        lo, hi = 0, len(s) - 1
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if s[mid] <= d:
                lo = mid
            else:
                hi = mid
        i = lo
    a, b = pts[i], pts[i + 1]
    seg = max(s[i + 1] - s[i], 1e-9)
    t = min(max((d - s[i]) / seg, 0), 1)
    x = a[0] + (b[0] - a[0]) * t
    y = a[1] + (b[1] - a[1]) * t
    ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    return x, y, ang


# ---------------- build the network of squares ----------------
PITCH = 80          # target centre-to-centre spacing of road squares (0.80")
MIN_GAP = 76        # minimum spacing between consecutive squares


def stop_pos(sid, overrides):
    if sid in overrides:
        return overrides[sid]
    if sid in D.LOCATIONS:
        _, _, lon, lat, _ = D.LOCATIONS[sid]
    elif sid in D.GARAGES:
        _, lon, lat = D.GARAGES[sid]
    else:
        lon, lat = D.JUNCTIONS[sid]
    return proj(lon, lat)


def road_id(sid):
    """Places sit beside the road: the road square you turn in from is 'rd:<place>'."""
    return 'rd:' + sid if (sid in D.LOCATIONS or sid in D.GARAGES) else sid


def build_network(overrides=None, seg_counts=None, route_list=None):
    """Road squares (with x, y, ang), place spots (positions set later by the renderer), edges and routes.

    Every place (location or garage) is its own space beside the road, joined to one road square
    (its turn-in) by a single step.
    """
    route_list = D.routes() if route_list is None else route_list
    overrides = overrides or {}
    seg_counts = dict(getattr(D, 'SEG_COUNTS', {})) if seg_counts is None else seg_counts
    use, boat_use = {}, {}
    for name, pts, opt in route_list:
        for p in pts:
            if isinstance(p, str):
                use[p] = use.get(p, 0) + 1
                boat_use[p] = boat_use.get(p, 0) + (1 if opt.get('boat') else 0)
    squares, edges, routes = {}, [], []
    for name, pts, opt in route_list:
        boat = bool(opt.get('boat'))
        ctrl = [stop_pos(p, overrides) if isinstance(p, str) else proj(*p) for p in pts]
        dense, idx = catmull_rom(ctrl)
        s = arclen(dense)
        stops = [(p, s[idx[k]]) for k, p in enumerate(pts) if isinstance(p, str)]
        pos = [a_ for _, a_ in stops]
        fixed = [k == 0 or k == len(stops) - 1 or use[sid] > 1 for k, (sid, _) in enumerate(stops)]
        for _ in range(400):
            moved = False
            for k in range(len(pos) - 1):
                gap = pos[k + 1] - pos[k]
                if gap < MIN_GAP - 0.5:
                    need = MIN_GAP - gap
                    if not fixed[k] and not fixed[k + 1]:
                        pos[k] -= need / 2; pos[k + 1] += need / 2
                    elif not fixed[k + 1]:
                        pos[k + 1] += need
                    elif not fixed[k]:
                        pos[k] -= need
                    moved = True
            if not moved:
                break
        for k, (sid, _) in enumerate(stops):
            if fixed[k]:
                continue
            lo = pos[k - 1] + 70 if k > 0 else -1e9
            hi = pos[k + 1] - 70 if k < len(pos) - 1 else 1e9
            pos[k] = _fold_shift(dense, s, pos[k], lo, hi, clear=36)
        seq = []
        prev = None
        for k, (sid, _) in enumerate(stops):
            rid = road_id(sid)
            if k > 0:
                a_, b_ = pos[k - 1], pos[k]
                key = f'{name}:{stops[k-1][0]}>{sid}'
                nfill = seg_counts.get(key)
                if nfill is None:
                    nfill = max(0, int(round((b_ - a_) / PITCH)) - 1)
                    while nfill > 0 and (b_ - a_) / (nfill + 1) < 68:
                        nfill -= 1
                ds = [a_ + (b_ - a_) * j / (nfill + 1) for j in range(nfill + 2)]
                for j in range(1, nfill + 1):
                    ds[j] = _fold_shift(dense, s, ds[j], ds[j - 1] + 66, ds[j + 1] - 66)
                for j in range(1, nfill + 1):
                    x, y, ang = point_at(dense, s, ds[j])
                    qid = f'{name}#{k}.{j}'
                    squares[qid] = dict(x=x, y=y, ang=ang, kind='road', stop=None, boat=boat, route=name)
                    edges.append((prev, qid))
                    seq.append((qid, ds[j]))
                    prev = qid
            if rid not in squares:
                if fixed[k]:
                    x, y = stop_pos(sid, overrides)
                    _, _, ang = point_at(dense, s, pos[k])
                else:
                    x, y, ang = point_at(dense, s, pos[k])
                kind = 'junction' if sid in D.JUNCTIONS else 'turnin'
                squares[rid] = dict(x=x, y=y, ang=ang, kind=kind, stop=sid, route=name,
                                    boat=boat_use.get(sid, 0) == use.get(sid, 0) and boat_use.get(sid, 0) > 0)
                if sid in D.LOCATIONS or sid in D.GARAGES:
                    squares[sid] = dict(x=None, y=None, ang=0.0, kind='loc' if sid in D.LOCATIONS else 'garage',
                                        stop=sid, road=rid, boat=False, route=name)
                    edges.append((rid, sid))
            if prev is not None:
                edges.append((prev, rid))
            seq.append((rid, pos[k]))
            prev = rid
        routes.append(dict(name=name, dense=dense, s=s, boat=boat, stops=[sid for sid, _ in stops], nodes=seq,
                           ends=[use[stops[0][0]] == 1 and stops[0][0] not in D.JUNCTIONS,
                                 use[stops[-1][0]] == 1 and stops[-1][0] not in D.JUNCTIONS],
                           span=(s[idx[0]], s[idx[-1]])))
    return squares, edges, routes


FOLD_CLEAR = 34


def _fold_dist(x, y):
    return min([abs(x - fx) for fx in FOLDS_X] + [abs(y - fy) for fy in FOLDS_Y])


def _fold_shift(dense, s, d, lo, hi, clear=None):
    """Smallest shift along the road that keeps a square off the fold creases."""
    clear = clear or FOLD_CLEAR
    x, y, _ = point_at(dense, s, d)
    if _fold_dist(x, y) >= clear:
        return d
    best = None
    for step in range(2, 40, 2):
        for sgn in (1, -1):
            nd = d + sgn * step
            if nd < lo or nd > hi or nd < 0 or nd > s[-1]:
                continue
            nx, ny, _ = point_at(dense, s, nd)
            if _fold_dist(nx, ny) >= clear:
                return nd
            if best is None or _fold_dist(nx, ny) > best[0]:
                best = (_fold_dist(nx, ny), nd)
    return best[1] if best and best[0] > _fold_dist(x, y) else d


def graph(squares, edges):
    adj = {k: set() for k in squares}
    for a, b in edges:
        adj[a].add(b); adj[b].add(a)
    return adj


def bfs(adj, src):
    dist = {src: 0}
    q = deque([src])
    while q:
        u = q.popleft()
        for v in adj[u]:
            if v not in dist:
                dist[v] = dist[u] + 1
                q.append(v)
    return dist


def check_crowding(squares, min_d=70):
    ids = [k for k, v in squares.items() if v.get('x') is not None]
    bad = []
    for i in range(len(ids)):
        for j in range(i + 1, len(ids)):
            a, b = squares[ids[i]], squares[ids[j]]
            d = math.hypot(a['x'] - b['x'], a['y'] - b['y'])
            if d < min_d:
                bad.append((round(d), ids[i], ids[j]))
    return sorted(bad)
