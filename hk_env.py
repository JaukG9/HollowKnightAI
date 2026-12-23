import json, math
import numpy as np
import gymnasium as gym
from bridge import wait
from controls import held, act, release_all, load_state

class HKEnv(gym.Env):
    def __init__(self):
        route = json.load(open('waypoints.json'))
        self.scene = route['scene']
        self.points = route['points']
        self.start = (0, 0)

        self.action_space = gym.spaces.MultiDiscrete([3, 2, 2])
        self.observation_space = gym.spaces.Box(-1, 1, (45,), np.float32)

    def reset(self, seed=None, options=None):
        super().reset(seed=seed)
        release_all()

        while True:
            load_state()
            s = wait(7)

            last, self.start = self.start, (s['x'], s['y'])
            dists = [math.dist(p, self.start) for p in self.points]
            if s['scene'] == self.scene and math.dist(last, self.start) < 2 and min(dists) < 2:
                break

        self.idx = dists.index(min(dists))
        self.closest = self.idx
        self.stuck = 0
        self.hp = s['hp']

        return self.get_observation(s), {}

    def step(self, action):
        act(*action)
        s = wait(0.1)

        won = s['scene'] != self.scene
        gained = 0 if won else self.advance(s)
        self.stuck = 0 if gained else self.stuck + 1
        damage = max(0, self.hp - s['hp'])
        self.hp = s['hp']

        # going back costs a bit, and recovering gives it back
        last = self.closest
        if not won:
            self.closest = min(range(self.idx + 1), key=lambda i: math.dist(self.points[i], (s['x'], s['y'])))

        reward = gained + 0.2 * (self.closest - last) - 0.01 - damage + 50 * won
        finished = won or s['hp'] <= 1
        got_stuck = self.stuck >= 200

        return self.get_observation(s), float(reward), finished, got_stuck, {'won': won}

    def advance(self, s):
        old = self.idx
        for i in range(old + 1, min(old + 11, len(self.points))):
            if math.dist((s['x'], s['y']), self.points[i]) < 2:
                self.idx = i
        return self.idx - old

    def get_observation(self, s):
        at = min(self.idx, self.closest + 1)
        next_point = min(at + 1, len(self.points) - 1)
        wx, wy = self.points[next_point]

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

        return np.clip(np.array(values, dtype=np.float32), -1, 1)