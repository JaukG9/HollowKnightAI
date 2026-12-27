import numpy as np
import gymnasium as gym
from bridge import wait
from hk_env import SCENE, FIGHTS
from controls import held, act, release_all, load_state, full_health

MAX_STEPS = 1800  # 3 mins max

class FightEnv(gym.Env):
    def __init__(self):
        self.fight = FIGHTS[SCENE]
        self.rates = [0]
        size = 59 + 3 * len(self.fight["moves"])
        self.action_space = gym.spaces.MultiDiscrete([3, 2, 4])
        self.observation_space = gym.spaces.Box(-1, 1, (size,), np.float32)

    def reset(self, seed=None, options=None):
        # restart the attempt
        super().reset(seed=seed)
        release_all()

        load_state()
        s = wait(11.48)

        # walk to the trigger area
        while abs(s["x"] - self.fight["start_x"]) > 0.5:
            act(2 if s["x"] < self.fight["start_x"] else 1, 0, 1)
            full_health()
            s = wait(0.1)

        # start the fight with full health
        release_all()
        full_health()
        s = wait(0.1)

        self.steps = 0
        self.damage_dealt = 0
        self.last = s
        self.killed = self.num_killed(s)

        return self.get_observation(s), {}

    def step(self, action):
        failed_heal = action[2] == 3 and not self.can_heal
        if action[2] == 3 and self.can_heal:
            s = self.heal()
        else:
            act(action[0], action[1], 0 if failed_heal else action[2])
            s = wait(0.1)

        damage = s["damage_dealt"] - self.last["damage_dealt"]
        damage = damage if damage < 100 else 0
        health_loss = self.last["hp"] - s["hp"]
        if health_loss < 0:
            health_loss *= 0.5  # healing earns back half of a hit
        won = self.num_killed(s) - self.killed >= self.fight["kills"]
        died = s["hp"] <= 1
        self.last = s
        self.steps += 1
        self.damage_dealt += damage

        reward = 0.5 * damage - 2.5 * health_loss - 6 * died + 100 * won - 0.01
        finished = won or died
        stopped = self.steps >= MAX_STEPS

        if finished or stopped:
            self.rates[0] += 0.1 * (won - self.rates[0])

        return self.get_observation(s), float(reward), finished, stopped, {"won": won}

    def heal(self):
        for i in range(20):
            act(0, 0, 3)
            s = wait(0.1)
            if s["hp"] != self.last["hp"]:
                break

        release_all()
        return s

    def num_killed(self, s):
        return sum(name.startswith(self.fight["enemy"]) for name in s["killed"])

    def result(self):
        return f"Dealt {self.damage_dealt} damage"

    def get_observation(self, s):
        self.can_heal = s["grounded"] and s["soul"] >= 33 and s["hp"] < 5
        values = [
            s["vx"] / 20,
            s["vy"] / 20,
            s["grounded"],
            s["facing"],
            s["hp"] / 5,
            s["soul"] / 99,
            self.can_heal,
            "z" in held,
            "x" in held
        ]
        values += [d / 15 for d in s["rays"]]

        for enemy in s["fight_enemies"]:
            dx, dy, vx, vy, hp, invincible = [float(e) for e in enemy[:6]]
            values += [dx / 30, dy / 30, vx / 30, vy / 30, hp / 200, invincible]
            values += [enemy[6].startswith(m) for m in self.fight["moves"]]

        values += [a / 30 for a in s["attacks"]]

        return np.clip(np.array(values, dtype=np.float32), -1, 1)