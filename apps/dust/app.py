# dust/app.py - Dustline: turn-based isometric wasteland crawl for Picoware.
from picoware.system.vector import Vector
from picoware.system.buttons import (
    BUTTON_UP, BUTTON_DOWN, BUTTON_LEFT, BUTTON_RIGHT, BUTTON_CENTER, BUTTON_OK, BUTTON_ENTER,
    BUTTON_BACK, BUTTON_H, BUTTON_V, BUTTON_SPACE, BUTTON_PERIOD, BUTTON_N,
)
from dust import data
from dust.world import World
from dust.render import Renderer, rgb, INK, WHITE, RED, YELLOW, GREEN, CYAN

SELECT = (BUTTON_CENTER, BUTTON_OK, BUTTON_ENTER)
F_HINT, F_BODY, F_BIG = 0, 1, 2     # Picoware font sizes 5x8, 7x12, 11x16 (passed per call)
PANEL = rgb(28, 24, 30)
DIRS = {BUTTON_UP: (0, -1), BUTTON_RIGHT: (1, 0), BUTTON_DOWN: (0, 1), BUTTON_LEFT: (-1, 0)}


def V(x, y):
    return Vector(x, y)


class App:
    def __init__(self, vm):
        self.vm = vm
        self.d = vm.draw
        self.r = Renderer(self.d)
        self.w = None
        self.mode = "title"
        self.tl = []        # VATS targets
        self.ti = 0         # target index
        self.pi = 1         # body part index (torso)
        self.dirty = True

    # ---- text
    def t(self, x, y, s, color=WHITE, size=F_BODY):
        self.d.text(V(x, y), s, color, size)

    def center(self, y, s, color, size):
        f = self.d.get_font(size)
        cw = max(f.width + f.spacing, 5)
        self.t(max(0, (320 - cw * len(s)) // 2), y, s, color, size)

    # ---- HUD
    def bar(self, x, y, wd, val, mx, color, label):
        self.r.rect(x, y, wd, 11, INK)
        self.r.rect(x + 1, y + 1, max(0, (wd - 2) * val // mx), 9, color)
        self.t(x + 3, y + 2, "%s %d" % (label, val), WHITE, F_HINT)

    def hud(self):
        w = self.w
        self.r.rect(0, 0, 320, 24, PANEL)
        self.bar(4, 3, 98, w.hp, w.maxhp, rgb(190, 40, 40), "HP")
        self.bar(106, 3, 98, w.ap, w.maxap, rgb(40, 150, 70), "AP")
        self.t(210, 4, "%dc" % w.caps, YELLOW, F_BODY)
        self.t(262, 4, "+%d" % w.stims, WHITE, F_BODY)
        self.t(4, 15, "%s  kills %d  turn %d" % ("VATS" if self.mode == "vats" else "iso", w.kills, w.turns),
               rgb(150, 150, 160), F_HINT)
        self.r.rect(0, 294, 320, 26, PANEL)
        self.t(4, 296, w.msg[:44], YELLOW, F_BODY)
        if self.mode == "vats":
            hint = "L/R target  U/D part  Enter fire  Back done"
        else:
            hint = "Arrows move  V vats  H stim  Space wait  Back menu"
        self.t(3, 311, hint, rgb(170, 170, 180), F_HINT)

    # ---- screens
    def draw_title(self):
        d = self.d
        d.clear(color=rgb(30, 22, 18))
        self.center(40, "DUSTLINE", rgb(240, 170, 60), F_BIG)
        self.center(62, "isometric wasteland crawl", rgb(190, 150, 100), F_BODY)
        sp = data.SPECIAL
        self.center(92, "S%d P%d E%d C%d I%d A%d L%d" % tuple(sp[k] for k in "SPECIAL"), WHITE, F_BODY)
        lines = ("Reach the gate. Loot caps + stimpaks.",
                 "Arrows: walk (iso diagonals)",
                 "V / Enter: VATS aimed shot",
                 "H: stimpak   Space: wait",
                 "Bump an enemy to punch it.")
        for i, s in enumerate(lines):
            self.center(124 + i * 16, s, rgb(210, 200, 180), F_BODY)
        opts = ("Enter: new game",) if self.w is None or self.w.state != "play" else ("Enter: continue", "N: new game")
        for i, s in enumerate(opts):
            self.center(236 + i * 18, s, GREEN, F_BODY)
        self.center(296, "Back: exit app", rgb(130, 120, 110), F_HINT)
        d.swap()

    def draw_world(self):
        vt = None
        if self.mode == "vats" and self.tl:
            vt = self.tl[self.ti]
        self.r.frame(self.w, vt)
        self.hud()
        if self.mode == "vats" and self.tl:
            self.vats_panel(vt)
        elif self.w.state != "play":
            self.end_banner()
        self.d.swap()

    def vats_panel(self, e):
        w = self.w
        x, y = 4, 190
        self.r.rect(x, y, 150, 100, PANEL)
        self.t(x + 4, y + 3, "%s %d/%d" % (e.name, e.hp, e.maxhp), WHITE, F_BODY)
        for i, p in enumerate(data.PARTS):
            sel = i == self.pi
            c = CYAN if sel else rgb(160, 160, 170)
            self.t(x + 4, y + 22 + i * 18, "%s%-6s %d%%" % (">" if sel else " ", p[0], w.hit_chance(e, i)), c, F_BIG)
        self.t(x + 4, y + 80, "AP cost %d (have %d)" % (data.PISTOL_AP, w.ap), YELLOW if w.ap >= data.PISTOL_AP else RED, F_HINT)

    def end_banner(self):
        w = self.w
        self.r.rect(30, 120, 260, 80, PANEL)
        if w.state == "won":
            self.center(130, "YOU MADE IT", GREEN, F_BIG)
            self.center(154, "%d caps  %d kills  %d turns" % (w.caps, w.kills, w.turns), WHITE, F_BODY)
        else:
            self.center(130, "YOU DIED", RED, F_BIG)
            self.center(154, "%d caps  %d kills" % (w.caps, w.kills), WHITE, F_BODY)
        self.center(176, "Enter: title", YELLOW, F_BODY)

    def redraw(self):
        if self.mode == "title":
            self.draw_title()
        else:
            self.draw_world()
        self.dirty = False

    # ---- input
    def tick(self):
        b = self.vm.button
        if b == -1:
            if self.dirty:
                self.redraw()
            return
        self.vm.input_manager.reset()
        getattr(self, "key_" + self.mode)(b)
        self.redraw()

    def new_game(self):
        self.w = World(seed=(self.w.seed + 7919) if self.w else 12345)
        self.mode = "play"

    def key_title(self, b):
        if b == BUTTON_BACK:
            self.vm.back()
        elif b == BUTTON_N or (b in SELECT and (self.w is None or self.w.state != "play")):
            self.new_game()
        elif b in SELECT:
            self.mode = "play"

    def key_play(self, b):
        w = self.w
        if w.state != "play":
            if b in SELECT or b == BUTTON_BACK:
                self.mode = "title"
            return
        if b in DIRS:
            w.step(*DIRS[b])
        elif b in (BUTTON_SPACE, BUTTON_PERIOD):
            w.wait()
        elif b == BUTTON_H:
            w.use_stim()
        elif b in (BUTTON_V,) or b in SELECT:
            self.tl = w.vats_targets()
            if self.tl:
                self.ti, self.pi = 0, 1
                self.mode = "vats"
                w.msg = "VATS"
            else:
                w.msg = "No target in range."
        elif b == BUTTON_BACK:
            self.mode = "title"

    def key_vats(self, b):
        w = self.w
        n = len(self.tl)
        if b == BUTTON_LEFT:
            self.ti = (self.ti - 1) % n
        elif b == BUTTON_RIGHT:
            self.ti = (self.ti + 1) % n
        elif b == BUTTON_UP:
            self.pi = (self.pi - 1) % len(data.PARTS)
        elif b == BUTTON_DOWN:
            self.pi = (self.pi + 1) % len(data.PARTS)
        elif b in SELECT:
            w.fire(self.tl[self.ti], self.pi)
            self.tl = w.vats_targets()
            if not self.tl:
                self.leave_vats()
            else:
                self.ti = min(self.ti, len(self.tl) - 1)
        elif b in (BUTTON_BACK, BUTTON_V):
            self.leave_vats()

    def leave_vats(self):
        self.mode = "play"
        self.w.end_vats()
