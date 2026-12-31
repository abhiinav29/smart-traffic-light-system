"""
visual_ui.py - upgraded "cool" interface for the Smart Traffic project.

Keep this file in the SAME folder as traffic_sim.py.
Run:  python visual_ui.py
"""

import random
import pygame
from traffic_sim import (Junction, Traffic, AdaptiveController, FixedController,
                         LANES, RUSH_START, RUSH_END)

# ---------------------------------------------------------------- layout
W, H = 1150, 700          # window size
PW = 840                  # width of the junction area (rest is the side panel)
CX, CY = 420, 350         # junction centre
ROAD, HALF = 120, 60
L, GAP, CAP = 26, 22, 9   # car spacing, gap to junction, max cars drawn per lane

# ---------------------------------------------------------------- colours
GRASS = (22, 46, 40)
ROAD_C = (52, 56, 66)
BOX_C = (60, 64, 76)
PANEL = (22, 28, 46)
CARD = (34, 42, 66)
WHITE = (235, 240, 250)
MUTED = (140, 150, 175)
RED, YEL, GRN, BLUE = (235, 64, 64), (250, 200, 40), (50, 220, 110), (70, 140, 255)
LANE_COL = {"North": (80, 150, 255), "East": (255, 160, 60),
            "South": (190, 110, 255), "West": (60, 210, 200)}
CAR_COLS = [(90, 160, 255), (255, 190, 70), (120, 220, 150),
            (200, 130, 255), (240, 240, 245), (255, 130, 160)]

# India drives on the left, so lanes sit on the left of each approach
TRAVEL = {"North": (0, 1), "South": (0, -1), "East": (-1, 0), "West": (1, 0)}
HOUSING = {"North": (CX + 70, CY - 170), "South": (CX - 106, CY + 74),
           "East": (CX + 74, CY + 68), "West": (CX - 110, CY - 166)}


def slot_rect(lane, k):
    """Rectangle of the k-th waiting car in a lane."""
    if lane == "North":
        return pygame.Rect(CX + 30 - 9, CY - HALF - GAP - 22 - k * L, 18, 22)
    if lane == "South":
        return pygame.Rect(CX - 30 - 9, CY + HALF + GAP + k * L, 18, 22)
    if lane == "East":
        return pygame.Rect(CX + HALF + GAP + k * L, CY + 30 - 9, 22, 18)
    return pygame.Rect(CX - HALF - GAP - 22 - k * L, CY - 30 - 9, 22, 18)


# ---------------------------------------------------------------- helpers
def text(s, msg, font, color, pos, anchor="topleft"):
    img = font.render(str(msg), True, color)
    r = img.get_rect(**{anchor: pos})
    s.blit(img, r)
    return r


def card(s, x, y, w, h):
    pygame.draw.rect(s, CARD, (x, y, w, h), border_radius=12)


def glow(s, color, center, r):
    g = pygame.Surface((r * 6, r * 6), pygame.SRCALPHA)
    for i in range(r * 3, r, -3):
        a = max(0, int(70 * (1 - (i - r) / (r * 2))))
        pygame.draw.circle(g, (*color, a), (r * 3, r * 3), i)
    s.blit(g, (center[0] - r * 3, center[1] - r * 3))


def draw_car(s, rect, color, emergency=False, tick=0):
    if emergency:
        color = (235, 50, 50) if (tick // 8) % 2 else (60, 110, 255)
    pygame.draw.rect(s, (8, 10, 16), rect.move(2, 3), border_radius=5)      # shadow
    pygame.draw.rect(s, color, rect, border_radius=5)
    roof = rect.inflate(-6, -10) if rect.h > rect.w else rect.inflate(-10, -6)
    pygame.draw.rect(s, tuple(int(c * 0.65) for c in color), roof, border_radius=4)
    if emergency:
        pygame.draw.rect(s, WHITE, rect, 2, border_radius=5)


class Button:
    def __init__(self, rect, label, action):
        self.rect, self.label, self.action = pygame.Rect(rect), label, action

    def draw(self, s, font, mouse):
        hover = self.rect.collidepoint(mouse)
        pygame.draw.rect(s, (70, 90, 150) if hover else (48, 60, 100), self.rect, border_radius=10)
        label = self.label() if callable(self.label) else self.label
        text(s, label, font, WHITE, self.rect.center, "center")


# ---------------------------------------------------------------- drawing the junction
def draw_world(s, j, st, fonts):
    tick = st["tick"]
    pygame.draw.rect(s, GRASS, (0, 0, PW, H))
    pygame.draw.rect(s, ROAD_C, (CX - HALF, 0, ROAD, H))
    pygame.draw.rect(s, ROAD_C, (0, CY - HALF, PW, ROAD))
    pygame.draw.rect(s, BOX_C, (CX - HALF, CY - HALF, ROAD, ROAD))

    edge = (120, 126, 142)
    for x in (CX - HALF, CX + HALF):
        pygame.draw.line(s, edge, (x, 0), (x, CY - HALF), 2)
        pygame.draw.line(s, edge, (x, CY + HALF), (x, H), 2)
    for y in (CY - HALF, CY + HALF):
        pygame.draw.line(s, edge, (0, y), (CX - HALF, y), 2)
        pygame.draw.line(s, edge, (CX + HALF, y), (PW, y), 2)

    for y in range(0, H, 30):                       # dashed centre lines
        if abs(y - CY) > HALF + 14:
            pygame.draw.rect(s, YEL, (CX - 2, y, 4, 16))
    for x in range(0, PW, 30):
        if abs(x - CX) > HALF + 14:
            pygame.draw.rect(s, YEL, (x, CY - 2, 16, 4))

    zebra = (205, 210, 222)                         # zebra crossings
    for i in range(8):
        o = 4 + i * 14
        pygame.draw.rect(s, zebra, (CX - HALF + o, CY - HALF - 14, 8, 10))
        pygame.draw.rect(s, zebra, (CX - HALF + o, CY + HALF + 4, 8, 10))
        pygame.draw.rect(s, zebra, (CX - HALF - 14, CY - HALF + o, 10, 8))
        pygame.draw.rect(s, zebra, (CX + HALF + 4, CY - HALF + o, 10, 8))

    # waiting cars
    for lane in LANES:
        q = list(j.queues[lane])
        for k, (arrived, is_emerg) in enumerate(q[:CAP]):
            draw_car(s, slot_rect(lane, k), CAR_COLS[arrived % len(CAR_COLS)], is_emerg, tick)
        if len(q) > CAP:
            r = slot_rect(lane, CAP)
            text(s, f"+{len(q) - CAP}", fonts["mid"], LANE_COL[lane], r.center, "center")

    # moving cars (cars that just got green)
    for c in st["moving"]:
        draw_car(s, pygame.Rect(int(c["x"]), int(c["y"]), c["w"], c["h"]),
                 c["color"], c["em"], tick)

    # traffic lights
    for lane in LANES:
        if lane == j.current and j.phase == "GREEN":
            state = "GREEN"
        elif lane == j.current and j.phase == "YELLOW":
            state = "YELLOW"
        else:
            state = "RED"
        hx, hy = HOUSING[lane]
        pygame.draw.rect(s, (12, 14, 22), (hx, hy, 36, 96), border_radius=10)
        pygame.draw.rect(s, (70, 76, 96), (hx, hy, 36, 96), 2, border_radius=10)
        for i, (col, name) in enumerate([(RED, "RED"), (YEL, "YELLOW"), (GRN, "GREEN")]):
            c = (hx + 18, hy + 16 + i * 32)
            if state == name:
                glow(s, col, c, 13)
                pygame.draw.circle(s, col, c, 12)
            else:
                pygame.draw.circle(s, tuple(v // 5 for v in col), c, 12)
        text(s, lane, fonts["small"], LANE_COL[lane], (hx + 18, hy + 104), "midtop")
        if lane == j.current and j.phase in ("GREEN", "YELLOW"):
            left = j.green_time - j.elapsed if j.phase == "GREEN" else j.timer
            text(s, max(left, 0), fonts["mid"], WHITE, (hx + 18, hy - 6), "midbottom")

    # banners
    if any(j.emergency_count.values()):
        flash = (tick // 10) % 2
        pygame.draw.rect(s, (200, 30, 30) if flash else (120, 20, 30),
                         (PW // 2 - 190, 14, 380, 36), border_radius=10)
        text(s, "EMERGENCY VEHICLE APPROACHING", fonts["mid"], WHITE, (PW // 2, 32), "center")
    rush = RUSH_START <= j.t % 3600 < RUSH_END
    pygame.draw.rect(s, (255, 140, 40) if rush else (50, 60, 90), (14, 14, 150, 30), border_radius=8)
    text(s, "RUSH HOUR" if rush else "NORMAL TRAFFIC", fonts["small"], WHITE, (89, 29), "center")


# ---------------------------------------------------------------- side panel
def draw_panel(s, j, st, fonts, buttons):
    pygame.draw.rect(s, PANEL, (PW, 0, W - PW, H))
    pygame.draw.line(s, (60, 70, 100), (PW, 0), (PW, H), 2)
    px, pw = PW + 20, W - PW - 40

    text(s, "SMART TRAFFIC AI", fonts["title"], WHITE, (px, 14))
    adaptive = j.controller.name == "Adaptive AI"
    pygame.draw.rect(s, GRN if adaptive else (255, 160, 60), (px, 52, pw, 28), border_radius=14)
    text(s, f"Mode: {j.controller.name}", fonts["small"], (10, 20, 20), (px + pw // 2, 66), "center")

    # phase card
    card(s, px, 92, pw, 92)
    pcol = {"GREEN": GRN, "YELLOW": YEL, "ALL_RED": RED}[j.phase]
    left = j.green_time - j.elapsed if j.phase == "GREEN" else j.timer
    text(s, max(left, 0), fonts["big"], pcol, (px + 50, 138), "center")
    text(s, j.phase.replace("_", " "), fonts["mid"], pcol, (px + 100, 112))
    lane = j.current or "-"
    text(s, f"Lane: {lane}", fonts["mid"], LANE_COL.get(lane, MUTED), (px + 100, 142))

    # stat cards
    m = j.metrics()
    stats = [("CARS SERVED", m["served"]), ("AVG WAIT", f"{m['avg_wait']:.1f}s"),
             ("MAX QUEUE", m["max_queue"]), ("AMBULANCE WAIT", f"{m['avg_emerg_wait']:.1f}s")]
    cw = (pw - 10) // 2
    for i, (label, value) in enumerate(stats):
        x, y = px + (i % 2) * (cw + 10), 196 + (i // 2) * 70
        card(s, x, y, cw, 62)
        text(s, label, fonts["tiny"], MUTED, (x + 12, y + 8))
        text(s, value, fonts["mid"], WHITE, (x + 12, y + 28))

    # queue bars
    text(s, "QUEUE PER LANE", fonts["tiny"], MUTED, (px, 342))
    for i, ln in enumerate(LANES):
        y = 362 + i * 26
        n = len(j.queues[ln])
        text(s, ln, fonts["small"], WHITE if ln == j.current else MUTED, (px, y))
        pygame.draw.rect(s, CARD, (px + 62, y + 3, pw - 110, 14), border_radius=7)
        fill = int(min(1, n / 20) * (pw - 110))
        if fill > 0:
            pygame.draw.rect(s, LANE_COL[ln], (px + 62, y + 3, fill, 14), border_radius=7)
        text(s, n, fonts["small"], WHITE, (px + pw, y), "topright")

    # mini chart
    text(s, "TOTAL QUEUE (last 150 s)", fonts["tiny"], MUTED, (px, 474))
    cy0, ch = 494, 78
    card(s, px, cy0, pw, ch)
    hist = j.queue_history[-150:]
    if len(hist) > 1:
        top = max(max(hist), 10)
        pts = [(px + 8 + i * (pw - 16) / (len(hist) - 1),
                cy0 + ch - 8 - (v / top) * (ch - 16)) for i, v in enumerate(hist)]
        pygame.draw.lines(s, BLUE, False, pts, 2)

    mouse = pygame.mouse.get_pos()
    for b in buttons:
        b.draw(s, fonts["small"], mouse)
    text(s, f"Speed x{st['speed']}   |   SPACE  E  F  UP/DOWN  ESC",
         fonts["tiny"], MUTED, (px + pw // 2, H - 12), "center")


# ---------------------------------------------------------------- simulation glue
def advance(st):
    """One simulated second, and spawn animated cars for those that left."""
    j = st["j"]
    lane = j.current
    w0, e0 = len(j.waits), len(j.emerg_waits)
    j.step()
    n, ne = len(j.waits) - w0, len(j.emerg_waits) - e0
    if lane is None:
        return
    for idx in range(n):
        r = slot_rect(lane, idx)
        dx, dy = TRAVEL[lane]
        st["moving"].append({"x": float(r.x), "y": float(r.y), "w": r.w, "h": r.h,
                             "dx": dx, "dy": dy, "em": idx < ne,
                             "color": CAR_COLS[(j.t + idx) % len(CAR_COLS)]})


def run_visual():
    pygame.init()
    screen = pygame.display.set_mode((W, H))
    pygame.display.set_caption("Smart Traffic Light Control System")
    clock = pygame.time.Clock()

    def font(size, bold=False):
        return pygame.font.SysFont("segoeui", size, bold=bold)
    fonts = {"title": font(26, True), "big": font(54, True), "mid": font(20, True),
             "small": font(15), "tiny": font(12)}

    traffic = Traffic(seed=42)
    ctrls = [AdaptiveController, FixedController]
    st = {"which": 0, "speed": 4, "paused": False, "acc": 0.0, "tick": 0, "moving": []}
    st["j"] = Junction(ctrls[0](), traffic)

    def toggle_pause():
        st["paused"] = not st["paused"]

    def emergency():
        st["j"].add_emergency(random.choice(LANES))

    def switch():
        st["which"] = 1 - st["which"]
        st["j"] = Junction(ctrls[st["which"]](), traffic)
        st["moving"].clear()

    def faster():
        st["speed"] = min(st["speed"] + 2, 40)

    def slower():
        st["speed"] = max(st["speed"] - 2, 1)

    px, pw = PW + 20, W - PW - 40
    bw = (pw - 16) // 3
    buttons = [
        Button((px, 590, bw, 38), lambda: "Resume" if st["paused"] else "Pause", toggle_pause),
        Button((px + bw + 8, 590, bw, 38), "Ambulance", emergency),
        Button((px + 2 * (bw + 8), 590, bw, 38), "Switch mode", switch),
        Button((px, 636, (pw - 8) // 2, 38), "Slower", slower),
        Button((px + (pw - 8) // 2 + 8, 636, (pw - 8) // 2, 38), "Faster", faster),
    ]
    keys = {pygame.K_SPACE: toggle_pause, pygame.K_e: emergency, pygame.K_f: switch,
            pygame.K_UP: faster, pygame.K_DOWN: slower}

    running = True
    while running:
        dt = clock.tick(30) / 1000.0
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key in keys:
                    keys[event.key]()
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for b in buttons:
                    if b.rect.collidepoint(event.pos):
                        b.action()

        if not st["paused"]:
            st["acc"] += dt * st["speed"]
            while st["acc"] >= 1:
                advance(st)
                st["acc"] -= 1
            move = min(120 + 25 * st["speed"], 500) * dt
            for c in st["moving"]:
                c["x"] += c["dx"] * move
                c["y"] += c["dy"] * move
            st["moving"] = [c for c in st["moving"]
                            if -60 < c["x"] < PW + 60 and -60 < c["y"] < H + 60]
        st["tick"] += 1

        draw_world(screen, st["j"], st, fonts)
        draw_panel(screen, st["j"], st, fonts, buttons)
        pygame.display.flip()
    pygame.quit()


if __name__ == "__main__":
    run_visual()