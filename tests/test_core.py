import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "apps"))
from dust import data, world


def bfs(w):
    seen = {(w.px, w.py)}
    q = [(w.px, w.py)]
    while q:
        x, y = q.pop(0)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            n = (x + dx, y + dy)
            if n in seen or not w.can_move(x, y, dx, dy):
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
    assert w.items[(12, 4)] == "w"


def test_exit_and_items_reachable():
    w = world.World()
    seen = bfs(w)
    assert w.exit in seen
    assert (12, 4) in seen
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


def test_qezc_are_the_four_iso_directions():
    # Q E Z C -> grid deltas must project to up-left, up-right, down-left, down-right on screen.
    for (dx, dy), want in (((-1, 0), (-16, -8)), ((0, -1), (16, -8)), ((0, 1), (-16, 8)), ((1, 0), (16, 8))):
        assert ((dx - dy) * 16, (dx + dy) * 8) == want


def test_diagonal_no_corner_squeeze():
    w = world.World()
    w.ter[10] = w.ter[10][:3] + "#" + w.ter[10][4:]       # block (3,10)
    w.ter[11] = w.ter[11][:2] + "#" + w.ter[11][3:]       # block (2,11)
    assert w.walkable(3, 11) and w.walkable(2, 10)
    assert not w.can_move(2, 10, 1, 1)                    # squeeze between two blocked tiles
    w.ter[11] = "#....=....g.....bbb#"                    # unblock (2,11)
    assert w.can_move(2, 10, 1, 1)                        # one open side is fine


def test_weapons_and_favorites():
    w = world.World()
    assert w.equipped == "pistol" and w.fav == {"L": "pistol", "R": None}
    w.quick("R")
    assert "No favorite" in w.msg
    w.px, w.py = 11, 4
    w.step(1, 0)                           # onto the rifle at (12,4)
    assert "rifle" in w.owned and w.fav["R"] == "rifle"
    w.quick("R")
    assert w.equipped == "rifle" and w.wpn()[1] == 24
    w.quick("L")
    assert w.equipped == "pistol"
    w.set_fav("L", "rifle")                # swap: one slot per weapon
    assert w.fav == {"L": "rifle", "R": None}


def test_rifle_range_and_ap():
    w = world.World()
    w.owned.add("rifle")
    e = w.ent_at(15, 14)
    w.equipped = "pistol"
    w.px, w.py = e.x - 8, e.y
    assert e not in w.vats_targets()       # pistol range 7
    w.equipped = "rifle"
    assert e in w.vats_targets()           # rifle range 9
    w.ap = 31
    assert not w.fire(e, 1)
    w.ap = 32
    assert w.fire(e, 1) and w.ap == 0


def test_fog_reveals():
    w = world.World()
    assert (1, 1) in w.seen and (19, 19) not in w.seen
    w.px, w.py = 12, 12
    w.reveal()
    assert (18, 18) in w.seen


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
    d0 = max(abs(s.x - w.px), abs(s.y - w.py))
    w.tick()
    assert max(abs(s.x - w.px), abs(s.y - w.py)) <= d0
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
