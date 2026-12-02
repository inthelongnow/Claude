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
