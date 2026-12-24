import json, math, random
import numpy as np
import gymnasium as gym
from bridge import wait
from controls import held, act, release_all, load_state, teleport, send

# waypoints on solid ground right before each hard part
SPOTS = [0, 51, 88, 149, 207]
WEIGHTS = [1, 1, 1, 1, 1]
END_SECTIONS = True
SHOW_POINTS = False

class HKEnv(gym.Env):
    def __init__(self):
        route = json.load(open('waypoints.json'))
        self.scene = route['scene']
        self.points = route['points']
        shown = self.points if SHOW_POINTS else []
        send(','.join(['points'] + [f'{x},{y}' for x, y in shown]))  # draw the points
        self.rates = [0] * len(SPOTS)

        self.action_space = gym.spaces.MultiDiscrete([3, 2, 3])
        self.observation_space = gym.spaces.Box(-1, 1, (74,), np.float32)

    def reset(self, seed=None, options=None):
        super().reset(seed=seed)
        release_all()

        # practice the spots that fail the most
        self.spot = random.choices(range(len(SPOTS)), [w * (1.1 - r) for w, r in zip(WEIGHTS, self.rates)])[0]
        if options:
            self.spot = options['spot']
        self.idx = SPOTS[self.spot]

        while True:
            load_state()
            wait(1)
            teleport(*self.points[self.idx])
            s = wait(1)

            if s['scene'] == self.scene and s['hp'] > 1 and math.dist(self.points[self.idx], (s['x'], s['y'])) < 2:
                break

        self.closest = self.idx
        self.stuck = 0
        self.hp = s['hp']
        self.hits = s['hits']
        self.enemy_hits = s['enemy_hits']
        self.last = self.progress(s)

        return self.get_observation(s), {}

    def step(self, action):
        jumped = action[1] == 1 and 'z' not in held  # holding jump is not penalized
        free = self.in_range and action[2] == 1     # normal slashes are free when they can reach an enemy
        slashed = action[2] > 0 and 'x' not in held and not free
        upslashed = slashed and action[2] == 2 and self.in_range  # a normal slash would have worked
        act(*action)
        s = wait(0.1)

        won = s['scene'] != self.scene
        gained = 0 if won else self.advance(s)
        self.stuck = 0 if gained else self.stuck + 1
        damage = max(0, self.hp - s['hp'])
        self.hp = s['hp']
        hits = s['hits'] - self.hits  # doors, spikes, lifeblood...
        self.hits = s['hits']
        enemy_hits = s['enemy_hits'] - self.enemy_hits
        self.enemy_hits = s['enemy_hits']

        # don't penalize recovery (just the initial fall)
        closer = 0
        if not won:
            self.closest = self.find_closest(s)
            progress = self.progress(s)
            closer = progress - self.last
            self.last = progress

        died = not won and s['hp'] <= 1
        reward = gained + closer - 0.01 - 0.075 * jumped - 0.25 * slashed - 0.1 * upslashed + 0.5 * hits + 1.5 * enemy_hits - 2 * damage - 15 * died + 50 * won
        finished = won or died
        got_stuck = self.stuck >= 200
        passed = won or (self.spot + 1 < len(SPOTS) and self.idx >= SPOTS[self.spot + 1])
        stopped = got_stuck or (END_SECTIONS and passed and not won)

        if finished or stopped:
            self.rates[self.spot] += 0.1 * (passed - self.rates[self.spot])

        return self.get_observation(s), float(reward), finished, stopped, {'won': won}

    def advance(self, s):
        old = self.idx
        for i in range(old + 1, min(old + 11, len(self.points))):
            if math.dist((s['x'], s['y']), self.points[i]) < 2:
                self.idx = i
        return self.idx - old

    def find_closest(self, s):
        pos = (s['x'], s['y'])
        # the route passes close to itself, so check the furthest waypoint first
        if math.dist(self.points[self.idx], pos) < 3:
            return self.idx
        return min(range(self.idx + 1), key=lambda i: math.dist(self.points[i], pos))

    def next_point(self):
        return min(self.idx + 1, self.closest + 2, len(self.points) - 1)

    def progress(self, s):
        # 0.2 per waypoint, and 0.1 per unit of distance to the next one
        return 0.2 * self.closest - 0.1 * math.dist(self.points[self.next_point()], (s['x'], s['y']))

    def get_observation(self, s):
        at = min(self.idx, self.closest + 1)
        wx, wy = self.points[self.next_point()]

        values = [
            s['vx'] / 20,
            s['vy'] / 20,
            1.0 if s['grounded'] else 0.0,
            s['hp'] / 5,
            (wx - s['x']) / 10,
            (wy - s['y']) / 10,
            at / len(self.points),
            1.0 if 'z' in held else 0.0,
            1.0 if 'x' in held else 0.0,
        ]
        values += [d / 15 for d in s["rays"]]
        values += [e / 15 for e in s["enemies"]]
        values += [d / 15 for d in s["spikes"]]
        values += s["names"]                        # 1 = vengefly, -1 = crawlid
        values += [d / 15 for d in s["breakable"]]  # closest door or breakable floor

        # 1 if a normal slash can reach an enemy (3.3 units, plus a bit for the enemy's width)
        enemies = zip(s["enemies"][::2], s["enemies"][1::2])
        self.in_range = any(abs(x) < 3.5 and abs(y) < 1.5 for x, y in enemies)
        values.append(1.0 if self.in_range else 0.0)

        return np.clip(np.array(values, dtype=np.float32), -1, 1)