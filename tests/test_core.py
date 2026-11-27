import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "apps"))
from dust import data, world


def bfs(w):
    seen = {(w.px, w.py)}
    q = [(w.px, w.py)]
    while q:
        x, y = q.pop(0)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (x + dx, y + dy)
            if n in seen or not w.walkable(*n):
                continue
            if abs(w.height(*n) - w.height(x, y)) > 1:
                continue
            seen.add(n)
            q.append(n)
    return seen


def test_map_shape():
    assert len({len(r) for r in data.LEVEL}) == 1
    w = world.World()
    assert (w.w, w.h) == (20, 20)
    assert w.exit == (18, 10)
    assert len(w.ents) == 5


def test_exit_and_items_reachable():
    w = world.World()
    seen = bfs(w)
    assert w.exit in seen
    for pos in w.items:
        assert pos in seen, pos
    for e in w.ents:
        assert (e.x, e.y) in seen


def test_walk_and_block():
    w = world.World()
    w.step(-1, 0)
    assert (w.px, w.py) == (1, 1) and "Blocked" in w.msg and w.turns == 0
    w.step(1, 0)
    assert (w.px, w.py) == (2, 1) and w.turns == 1


def test_height_step():
    w = world.World()
    w.px, w.py = 6, 14      # sand next to the h1 mesa at x7
    w.step(1, 0)
    assert (w.px, w.py) == (7, 14)


def test_los_blocked_by_wall():
    w = world.World()
    assert w.los(1, 1, 5, 1)
    assert not w.los(14, 8, 18, 8)   # building (h2) between


def test_vats_kill_and_loot():
    w = world.World(seed=1)
    e = w.ents[0]
    w.px, w.py = e.x - 2, e.y
    assert w.walkable(w.px, w.py)
    assert e in w.vats_targets()
    e.hp = 1
    for _ in range(40):
        w.ap = w.maxap
        w.fire(e, 1)
        if not e.alive:
            break
    assert not e.alive and w.kills == 1 and w.caps > 0


def test_ap_gate():
    w = world.World()
    e = w.ents[0]
    w.ap = 5
    assert not w.fire(e, 1) and "AP" in w.msg


def test_enemy_chases_and_player_can_die():
    w = world.World(seed=7)
    s = w.ents[0]
    w.px, w.py = s.x + 5, s.y
    w.px = min(w.px, 12)
    d0 = abs(s.x - w.px) + abs(s.y - w.py)
    w.tick()
    assert abs(s.x - w.px) + abs(s.y - w.py) <= d0
    w.hp = 1
    s.x, s.y = w.px - 1, w.py
    for _ in range(30):
        w.tick()
        if w.state == "dead":
            break
    assert w.state == "dead"


def test_stim_and_win():
    w = world.World()
    w.hp = 10
    w.use_stim()
    assert w.hp == 50 and w.stims == 0
    w.px, w.py = 17, 10
    w.step(1, 0)
    assert w.state == "won"


if __name__ == "__main__":
    n = 0
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f(); n += 1
    print(n, "tests passed")
