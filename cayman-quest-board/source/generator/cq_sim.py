"""Rough balance check: how good is each garage as a starting/home point?

Simulates one greedy player (no event cards or missions) for 20 rounds from a home square,
many times, and reports average scores. It is the same heuristic for every garage, so the
differences between garages are what matter, not the absolute numbers.

Rule variants:
  'asis'  - rules as written: Caymankind drop-offs can be used again and again.
  'once'  - each drop-off accepts a delivery from a given player once per game.
"""
import random, sys, statistics
import cq_geom as G
import cq_data as D

SUP_LOCS = {k: v[4]['supply'] for k, v in D.LOCATIONS.items() if v[4].get('supply')}
DROP = [k for k, v in D.LOCATIONS.items() if v[4].get('deliver')]
GT_LOCS = [k for k, v in D.LOCATIONS.items() if v[1] in ('beach', 'tourist', 'bar')]
TYPES = ('food', 'home', 'sand')


def all_pairs(adj):
    return {u: G.bfs(adj, u) for u in adj}


def is_open(loc, rnd, day):
    if loc not in D.LOCATIONS:
        return True
    cat = D.LOCATIONS[loc][1]
    ex = D.LOCATIONS[loc][4]
    if cat in ('beach', 'tourist') and (not day or rnd >= 16):
        return False
    if rnd >= 19 and (cat == 'bar' or ex.get('shutdown')):
        return False
    return True


class P:
    def __init__(self, home):
        self.home = home
        self.pos = home
        self.carry = []
        self.garage = set()
        self.visited = set()
        self.dropped = set()
        self.pts = 0
        self.acted_here = False      # acted at current square last phase (no re-scoring by staying)
        self.collected_turn = set()  # supply locations used this turn


def act_value(p, node, rnd, day, rule):
    """Best (value, action) available when ending a phase on `node`."""
    if not is_open(node, rnd, day):
        return 0.0, None
    if node == p.pos and p.acted_here:
        return 0.0, None
    best = (0.0, None)
    missing = [c for c in p.carry if c not in p.garage]
    if node == p.home and missing:
        best = max(best, (3.0 * len(set(missing)), ('home',)), key=lambda t: t[0])
    if node in GT_LOCS and node not in p.visited:
        best = max(best, (1.0, ('gt',)), key=lambda t: t[0])
    if node in SUP_LOCS and len(p.carry) < 2 and node not in p.collected_turn:
        t = SUP_LOCS[node]
        v = 1.0 + (0.5 if (t not in p.garage and t not in p.carry) else 0.0)
        best = max(best, (v, ('collect', t)), key=lambda t: t[0])
    if node in DROP and p.carry and not (rule == 'once' and node in p.dropped):
        v = sum(2.0 if c in p.garage else 1.2 for c in p.carry)
        best = max(best, (v, ('drop',)), key=lambda t: t[0])
    return best


def target_value(p, t, rule):
    v = 0.0
    if t == p.home:
        v = max(v, 3.0 * len({c for c in p.carry if c not in p.garage}))
    if t in GT_LOCS and t not in p.visited:
        v = max(v, 1.0)
    if t in SUP_LOCS and len(p.carry) < 2:
        v = max(v, 1.0 + (0.5 if SUP_LOCS[t] not in p.garage else 0.0))
    if t in DROP and p.carry and not (rule == 'once' and t in p.dropped):
        v = max(v, sum(2.0 if c in p.garage else 1.2 for c in p.carry))
    return v


def simulate(home, dist, rng, rule='once', rounds=20):
    p = P(home)
    interesting = set(GT_LOCS) | set(SUP_LOCS) | set(DROP) | {home}
    for rnd in range(1, rounds + 1):
        p.collected_turn = set()
        for day in (True, False):
            m = rng.randint(1, 6)
            remaining = (rounds - rnd) * 2 + (1 if day else 0)
            best = None
            for node, d in dist[p.pos].items():
                if d > m:
                    continue
                v, act = act_value(p, node, rnd, day, rule)
                pot = 0.0
                for t in interesting:
                    tv = target_value(p, t, rule)
                    if tv > 0:
                        pot = max(pot, tv / (1 + dist[node][t] / 3.5))
                late = 0.0
                dh = dist[node][p.home]
                if remaining <= 8:
                    late = -0.5 * max(0, dh - remaining * 3.0)
                if remaining <= 1:
                    late = -(0 if dh == 0 else 0.4 if dh <= 5 else 2.2 if dh <= 10 else 5.2) - (1.0 if dh > 0 else -3.0)
                sc = v + 0.55 * pot + late
                if best is None or sc > best[0]:
                    best = (sc, node, act)
            _, node, act = best
            if node != p.pos:
                p.acted_here = False
            p.pos = node
            if act:
                k = act[0]
                if k == 'gt':
                    p.visited.add(node); p.pts += 1
                elif k == 'collect':
                    p.carry.append(act[1]); p.collected_turn.add(node)
                elif k == 'home':
                    for c in list(p.carry):
                        if c not in p.garage:
                            p.garage.add(c); p.carry.remove(c); p.pts += 2
                elif k == 'drop':
                    p.pts += 2 * len(p.carry); p.carry = []; p.dropped.add(node)
                p.acted_here = True
            else:
                p.acted_here = False
    d = dist[p.pos][p.home]
    p.pts += 3 if d == 0 else 0 if d <= 5 else -2 if d <= 10 else -5
    if len(p.garage) == 3:
        p.pts += 3
    return p.pts, len(p.visited), len(p.garage)


def network():
    sq, edges, routes = G.build_network()
    adj = G.graph(sq, edges)
    return sq, adj, all_pairs(adj)


def report(n=400, seed=11, rules=('once', 'asis')):
    sq, adj, dist = network()
    print(f'squares: {len(sq)}  (locations {sum(1 for v in sq.values() if v["kind"]=="loc")}, '
          f'garages {sum(1 for v in sq.values() if v["kind"]=="garage")}, '
          f'plain {sum(1 for v in sq.values() if v["kind"] in ("road","junction"))})')
    print('longest shortest path between any two squares:', max(max(d.values()) for d in dist.values()))
    out = {}
    for rule in rules:
        rng = random.Random(seed)
        print(f'\nrule variant: {rule}')
        print(f'{"garage":8} {"avg":>6} {"sd":>5}  {"food":>4} {"home":>4} {"sand":>4} {"drop":>4}  {"locs<=7":>7} {"visits":>6} {"types":>5}')
        rows = []
        for g in D.GARAGES:
            res = [simulate(g, dist, rng, rule) for _ in range(n)]
            pts = [r[0] for r in res]
            near = {t: min(dist[g][k] for k, v in SUP_LOCS.items() if v == t) for t in TYPES}
            nd = min(dist[g][k] for k in DROP)
            w7 = sum(1 for k in D.LOCATIONS if dist[g][k] <= 7)
            rows.append((g, statistics.mean(pts), statistics.pstdev(pts), near, nd, w7,
                         statistics.mean(r[1] for r in res), statistics.mean(r[2] for r in res)))
        for g, m, sd, near, nd, w7, vis, ty in sorted(rows, key=lambda r: -r[1]):
            print(f'{D.GARAGES[g][0]:8} {m:6.1f} {sd:5.1f}  {near["food"]:4} {near["home"]:4} {near["sand"]:4} {nd:4}  {w7:7} {vis:6.1f} {ty:5.2f}')
        out[rule] = rows
    return out


def scan(n=200, seed=5, rule='once'):
    """Average score for a hypothetical garage on every plain road square."""
    sq, adj, dist = network()
    rng = random.Random(seed)
    res = {}
    for k, v in sq.items():
        if v['kind'] not in ('road', 'junction', 'garage') or v.get('boat'):
            continue
        pts = [simulate(k, dist, rng, rule)[0] for _ in range(n)]
        res[k] = statistics.mean(pts)
    return sq, res


if __name__ == '__main__':
    report(int(sys.argv[1]) if len(sys.argv) > 1 else 400)


# ---------------------------------------------------------------- boat link study
WB_GT = ['barkers', 'hell', 'turtle_centre', 'macabuca', 'kellys']        # West Bay places that score Good Times


def boat_open(boat, rnd, day):
    if boat == 'always':
        return True
    if boat == 'day':
        return day
    if boat == 'storm':
        return rnd < 16
    if boat == 'day+storm':
        return day and rnd < 16
    raise ValueError(boat)


def boat_network(include_link):
    sq, edges, routes = G.build_network(route_list=D.routes(include_link))
    adj = G.graph(sq, edges)
    sea = {k for k, v in sq.items() if v.get('boat')} | {'stingray_city'}
    road_adj = {k: {n for n in nb if n not in sea} for k, nb in adj.items() if k not in sea}
    full = all_pairs(adj)
    road = {u: G.bfs(road_adj, u) for u in road_adj}
    docks = [d for d in ('barkers', 'rum_point') if any(n in sea for n in adj[d])]
    return dict(sq=sq, adj=adj, sea=sea, full=full, road=road, docks=docks)


def simulate_boat(home, net, rng, boat='always', rule='once', rounds=20):
    p = P(home)
    full, road, sea = net['full'], net['road'], net['sea']
    interesting = set(GT_LOCS) | set(SUP_LOCS) | set(DROP) | {home}
    went_wb = False
    moved_total = 0
    full_rolls = 0
    for rnd in range(1, rounds + 1):
        p.collected_turn = set()
        for day in (True, False):
            m = rng.randint(1, 6)
            ok = boat_open(boat, rnd, day)
            if not ok and p.pos in sea:
                if boat in ('storm', 'day+storm') and rnd >= 16:
                    # boats stop for good: back to the nearest dock
                    p.pos = min(net['docks'], key=lambda dck: full[p.pos][dck])
                    p.acted_here = False
                else:
                    continue                      # stuck at sea until the boats run again
            dist = full if ok else road
            remaining = (rounds - rnd) * 2 + (1 if day else 0)
            best = None
            for node, d in dist[p.pos].items():
                if d > m:
                    continue
                v, act = act_value(p, node, rnd, day, rule)
                pot = 0.0
                for t in interesting:
                    if t not in dist[node]:
                        continue
                    tv = target_value(p, t, rule)
                    if tv > 0:
                        pot = max(pot, tv / (1 + dist[node][t] / 3.5))
                late = 0.0
                dh = dist[node].get(home, 99) if node not in sea else 99
                if boat == 'always':
                    dh = full[node][home]
                if remaining <= 8:
                    late = -0.5 * max(0, dh - remaining * 3.0)
                if remaining <= 1:
                    late = -(0 if dh == 0 else 0.4 if dh <= 5 else 2.2 if dh <= 10 else 5.2) - (1.0 if dh > 0 else -3.0)
                sc = v + 0.55 * pot + late
                if best is None or sc > best[0]:
                    best = (sc, node, act)
            _, node, act = best
            step = dist[p.pos][node]
            moved_total += step
            if step == m:
                full_rolls += 1
            if node != p.pos:
                p.acted_here = False
            p.pos = node
            if node in WB_GT:
                went_wb = True
            if act:
                k = act[0]
                if k == 'gt':
                    p.visited.add(node); p.pts += 1
                elif k == 'collect':
                    p.carry.append(act[1]); p.collected_turn.add(node)
                elif k == 'home':
                    for c in list(p.carry):
                        if c not in p.garage:
                            p.garage.add(c); p.carry.remove(c); p.pts += 2
                elif k == 'drop':
                    p.pts += 2 * len(p.carry); p.carry = []; p.dropped.add(node)
                p.acted_here = True
            else:
                p.acted_here = False
    # end of game: road distance home (boats count only if they still run)
    if boat == 'always':
        d = full[p.pos][home]
    elif p.pos in sea:
        dck = min(net['docks'], key=lambda x: full[p.pos][x])
        d = full[p.pos][dck] + road[dck][home]
    else:
        d = road[p.pos][home]
    adj_end = 3 if d == 0 else 0 if d <= 5 else -2 if d <= 10 else -5
    p.pts += adj_end
    if len(p.garage) == 3:
        p.pts += 3
    wb_visits = sum(1 for x in p.visited if x in WB_GT)
    return dict(pts=p.pts, end=adj_end, far=d > 10, wb=wb_visits, went_wb=went_wb, visits=len(p.visited),
                moved=moved_total, full=full_rolls)


def boat_study(n=1500, seed=99):
    import json
    base = boat_network(False)
    link = boat_network(True)
    variants = [('No boat link (v0.1)', base, 'always'), ('Link, boats always run', link, 'always'),
                ('Link, daytime only', link, 'day'), ('Link, stops at round 16', link, 'storm'),
                ('Link, daytime only + stops at round 16', link, 'day+storm')]
    west = {'g_red', 'g_blue'}
    out = []
    for label, net, boat in variants:
        rng = random.Random(seed)
        per = {}
        allr = []
        for g in D.GARAGES:
            rs = [simulate_boat(g, net, rng, boat) for _ in range(n)]
            per[D.GARAGES[g][0]] = round(statistics.mean(r['pts'] for r in rs), 1)
            for r in rs:
                r['g'] = g
            allr += rs
        east = [r for r in allr if r['g'] not in west]
        row = dict(variant=label, mean=round(statistics.mean(r['pts'] for r in allr), 1),
                   spread=round(max(per.values()) - min(per.values()), 1), per=per,
                   end_adj=round(statistics.mean(r['end'] for r in allr), 2),
                   far_pct=round(100 * statistics.mean(1 if r['far'] else 0 for r in allr), 1),
                   east_wb_visits=round(statistics.mean(r['wb'] for r in east), 2),
                   east_went_wb_pct=round(100 * statistics.mean(1 if r['went_wb'] else 0 for r in east), 1))
        out.append(row)
        print(json.dumps(row))
    for net, nm in ((base, 'base'), (link, 'link')):
        road_only = all(u in net['road'] for u in net['road'])
        print(nm, 'squares', len(net['sq']), 'longest trip (boats running)', max(max(d.values()) for d in net['full'].values()),
              'garages->all locations avg', round(statistics.mean(net['full'][g][k] for g in D.GARAGES for k in D.LOCATIONS), 1))
    return out


# ---------------------------------------------------------------- board scale study
def scaled_network(k, include_link=True):
    """Same map with roughly k times as many squares between places (extra plain squares on edges)."""
    import hashlib
    net = boat_network(include_link)
    adj0, sea0 = net['adj'], net['sea']
    adj = {u: set() for u in adj0}
    sea = set(sea0)
    seen = set()
    extra = k - 1.0
    for u in adj0:
        for v in adj0[u]:
            e = tuple(sorted((u, v)))
            if e in seen:
                continue
            seen.add(e)
            h = int(hashlib.md5(('%s|%s' % e).encode()).hexdigest(), 16) % 1000 / 1000.0
            n_ins = int(extra) + (1 if h < (extra - int(extra)) else 0)
            chain = [e[0]] + [f'{e[0]}~{e[1]}~{i}' for i in range(n_ins)] + [e[1]]
            for a, b in zip(chain, chain[1:]):
                adj.setdefault(a, set()).add(b)
                adj.setdefault(b, set()).add(a)
            if n_ins and (e[0] in sea0 or e[1] in sea0):
                sea.update(chain[1:-1])
    road_adj = {x: {y for y in nb if y not in sea} for x, nb in adj.items() if x not in sea}
    full = {x: G.bfs(adj, x) for x in adj}
    road = {x: G.bfs(road_adj, x) for x in road_adj}
    return dict(sq=adj, adj=adj, sea=sea, full=full, road=road, docks=net['docks'])


def scale_study(scales=(1.0, 1.25, 1.5, 2.0), n=800, seed=7, boat='storm'):
    import json
    west = {'g_red', 'g_blue'}
    out = []
    for k in scales:
        net = scaled_network(k)
        rng = random.Random(seed)
        per, allr = {}, []
        for g in D.GARAGES:
            rs = [simulate_boat(g, net, rng, boat) for _ in range(n)]
            per[D.GARAGES[g][0]] = statistics.mean(r['pts'] for r in rs)
            for r in rs:
                r['g'] = g
            allr += rs
        east = [r for r in allr if r['g'] not in west]
        row = dict(scale=k, squares=len(net['adj']),
                   cross_road=net['road']['barkers']['gun_bay'],
                   longest_road=max(max(net['road'][u].values()) for u in net['road']),
                   mean=round(statistics.mean(r['pts'] for r in allr), 1),
                   gt_places=round(statistics.mean(r['visits'] for r in allr), 1),
                   far_pct=round(100 * statistics.mean(1 if r['far'] else 0 for r in allr), 1),
                   east_wb_pct=round(100 * statistics.mean(1 if r['went_wb'] else 0 for r in east), 1),
                   spread=round(max(per.values()) - min(per.values()), 1),
                   moved=round(statistics.mean(r.get('moved', 0) / 40 for r in allr), 2),
                   full_roll_pct=round(100 * statistics.mean(r.get('full', 0) / 40 for r in allr), 1))
        out.append(row)
        print(json.dumps(row), flush=True)
    return out
