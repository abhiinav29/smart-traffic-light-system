"""
traffic_sim.py - simulation logic for the Smart Traffic project.

Run:  python traffic_sim.py   (compares Adaptive vs Fixed timing)
"""

import random
from collections import deque

LANES = ["North", "East", "South", "West"]
RATES = {"North": 0.18, "East": 0.12, "South": 0.15, "West": 0.08}  # cars per second
RUSH_START, RUSH_END = 120, 420   # rush hour window, in seconds of each hour
RUSH_FACTOR = 1.6                 # extra traffic during rush hour
YELLOW_TIME, ALL_RED_TIME = 3, 2
MIN_GREEN, MAX_GREEN = 5, 30


class Traffic:
    """Creates arrivals. The same second always gives the same cars,
    so both controllers are tested on identical traffic."""

    def __init__(self, seed=42):
        self.seed = seed

    def arrivals(self, t):
        rng = random.Random(self.seed * 100003 + t)
        factor = RUSH_FACTOR if RUSH_START <= t % 3600 < RUSH_END else 1
        return [lane for lane in LANES if rng.random() < RATES[lane] * factor]


class FixedController:
    """Old style signal: every lane gets 20 s in turn."""
    name = "Fixed Timer"
    adaptive = False

    def __init__(self):
        self.index = -1

    def choose(self, junction):
        self.index = (self.index + 1) % len(LANES)
        return LANES[self.index], 20


class AdaptiveController:
    """Rule based: favours long queues and long waits."""
    name = "Adaptive AI"
    adaptive = True

    def choose(self, junction):
        def score(lane):
            q = junction.queues[lane]
            oldest = junction.t - min(a for a, _ in q) if q else 0
            urgent = 1000 if junction.emergency_count[lane] else 0
            return urgent + len(q) + 0.2 * oldest

        lane = max(LANES, key=score)
        green = max(MIN_GREEN, min(MAX_GREEN, len(junction.queues[lane]) + 2))
        return lane, green


class Junction:
    def __init__(self, controller, traffic):
        self.controller, self.traffic = controller, traffic
        self.queues = {lane: deque() for lane in LANES}   # (arrival time, is emergency)
        self.emergency_count = {lane: 0 for lane in LANES}
        self.t = 0
        self.current = None
        self.phase = "ALL_RED"
        self.timer = ALL_RED_TIME
        self.green_time = self.elapsed = 0
        self.waits, self.emerg_waits, self.queue_history = [], [], []
        self.max_queue = 0

    def add_emergency(self, lane):
        self.queues[lane].appendleft((self.t, True))
        self.emergency_count[lane] += 1

    def step(self):
        """Advance the simulation by one second."""
        self.t += 1
        for lane in self.traffic.arrivals(self.t):
            self.queues[lane].append((self.t, False))
        self.max_queue = max(self.max_queue, max(len(q) for q in self.queues.values()))

        if self.phase == "GREEN":
            self._green()
        else:
            self.timer -= 1
            if self.timer <= 0:
                if self.phase == "YELLOW":
                    self.phase, self.timer = "ALL_RED", ALL_RED_TIME
                else:
                    self.current, self.green_time = self.controller.choose(self)
                    self.phase, self.elapsed = "GREEN", 0

        self.queue_history.append(sum(len(q) for q in self.queues.values()))

    def _green(self):
        self.elapsed += 1
        q = self.queues[self.current]
        if q:                                   # one car leaves per second
            arrived, emergency = q.popleft()
            self.waits.append(self.t - arrived)
            if emergency:
                self.emerg_waits.append(self.t - arrived)
                self.emergency_count[self.current] -= 1

        done = self.elapsed >= self.green_time
        if self.controller.adaptive:
            waiting_elsewhere = any(n for lane, n in self.emergency_count.items()
                                    if lane != self.current)
            cleared = not q and self.elapsed >= MIN_GREEN
            preempt = waiting_elsewhere and not self.emergency_count[self.current]
            done = done or cleared or preempt
        if done:
            self.phase, self.timer = "YELLOW", YELLOW_TIME

    def metrics(self):
        def avg(values):
            return sum(values) / len(values) if values else 0.0

        return {"served": len(self.waits), "avg_wait": avg(self.waits),
                "max_queue": self.max_queue, "avg_emerg_wait": avg(self.emerg_waits)}


def compare(seconds=3600):
    for controller in (AdaptiveController, FixedController):
        j = Junction(controller(), Traffic(seed=42))
        for t in range(seconds):
            if t % 300 == 150:                  # an ambulance every 5 minutes
                j.add_emergency(LANES[(t // 300) % 4])
            j.step()
        m = j.metrics()
        print(f"{controller.name:12} served={m['served']}  avg wait={m['avg_wait']:.1f}s  "
              f"max queue={m['max_queue']}  ambulance wait={m['avg_emerg_wait']:.1f}s")


if __name__ == "__main__":
    compare()
