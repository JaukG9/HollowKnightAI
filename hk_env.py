import json, math, time
import numpy as np
import gymnasium as gym
from bridge import get_state
from controls import held, act, release_all, load_state

class HKEnv(gym.Env):
    def __init__(self):
        route = json.load(open('waypoints.json'))
        self.scene = route['scene']
        self.points = route['points']

        self.action_space = gym.spaces.MultiDiscrete([3, 2, 2])
        self.observation_space = gym.spaces.Box(-1, 1, (25,), np.float32)

    def reset(self, seed=None, options=None):
        super().reset(seed=seed)
        release_all()

        while True:
            load_state()
            time.sleep(7)
            s = get_state()

            if s['scene'] == self.scene and math.dist(self.points[0], (s['x'], s['y'])) < 2:
                break

        self.idx = 0
        self.stuck = 0
        self.hp = s['hp']

        return self.get_observation(s), {}

    def step(self, action):
        act(*action)
        time.sleep(0.1)
        s = get_state()

        won = s['scene'] != self.scene
        gained = 0 if won else self.advance(s)
        self.stuck = 0 if gained else self.stuck + 1
        damage = max(0, self.hp - s['hp'])
        self.hp = s['hp']

        reward = gained - 0.01 - damage + 50 * won
        finished = won or s['hp'] <= 1
        got_stuck = self.stuck >= 200

        return self.get_observation(s), float(reward), finished, got_stuck, {'won': won}

    def advance(self, s):
        old = self.idx
        for i in range(old + 1, min(old + 4, len(self.points))):
            if math.dist((s['x'], s['y']), self.points[i]) < 2:
                self.idx = i
        return self.idx - old

    def get_observation(self, s):
        next_point = min(self.idx + 1, len(self.points) - 1)
        wx, wy = self.points[next_point]

        values = [
            s['vx'] / 20,
            s['vy'] / 20,
            1.0 if s['grounded'] else 0.0,
            s['hp'] / 5,
            (wx - s['x']) / 10,
            (wx - s['y']) / 10,
            self.idx / len(self.points),
            1.0 if 'z' in held else 0.0,
            1.0 if 'x' in held else 0.0,
        ]
        values += [d / 15 for d in s["rays"]]

        return np.clip(np.array(values, dtype=np.float32), -1, 1)