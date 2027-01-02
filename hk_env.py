import json, math, random
import numpy as np
import gymnasium as gym
from bridge import wait
from controls import held, act, release_all, load_state, teleport, send, hurt

# locations + controls for training
with open("locations.json", "r") as locations:
    location_info = json.load(locations)

SCENE = "crossroads_33_1"
SPOTS = location_info["SPOTS"]
WEIGHTS = location_info["WEIGHTS"]
ORDER = location_info["ORDER"]
FIGHTS = location_info["FIGHTS"]
END_SECTIONS = True
SHOW_POINTS = True

class HKEnv(gym.Env):
    def __init__(self):
        route = json.load(open(f"routes/{SCENE}.json"))
        self.scene = route["scene"]
        self.next_scene = route["next"]
        self.points = route["points"]
        shown = self.points if SHOW_POINTS else []
        send(",".join(["points"] + [f"{x},{y}" for x, y in shown]))  # draw the points
        self.rates = [0.0] * len(SPOTS[SCENE])

        self.action_space = gym.spaces.MultiDiscrete([3, 2, 4, 2])
        self.observation_space = gym.spaces.Box(-1, 1, (108,), np.float32)

    def reset(self, seed=None, options=None):
        super().reset(seed=seed)
        release_all()

        # practice the spots that fail the most
        self.spot = random.choices(range(len(SPOTS[SCENE])),
            [w * (1.1 - r) for w, r in zip(WEIGHTS[SCENE], self.rates)])[0]
        if options:
            self.spot = options["spot"]

        self.idx = SPOTS[SCENE][self.spot]

        while True:
            load_state()
            if wait(1)["scene"] != self.scene:
                continue

            teleport(*self.points[self.idx])
            if not options and random.random() < 0.3:
                hurt(random.randint(1, 2), 66)  # practice healing

            s = wait(1)

            if s["scene"] == self.scene and s["hp"] > 1 and math.dist(self.points[self.idx], (s["x"], s["y"])) < 2:
                break

        self.closest = self.idx
        self.stuck = 0
        self.rested = False
        self.hp = s["hp"]
        self.hits = s["hits"]
        self.enemy_hits = s["enemy_hits"]
        self.soul = s["soul"]
        self.last = self.progress(s)

        return self.get_observation(s), {}

    def step(self, action):
        jumped = action[1] == 1 and "z" not in held                 # holding jump is not penalized
        free = self.in_range and action[2] == 1                     # normal slashes are free when they can reach an enemy
        slashed = action[2] in (1, 2) and "x" not in held and not free
        upslashed = slashed and action[2] == 2 and self.in_range    # a normal slash would have worked
        wasted = slashed and not self.near_wall                     # no enemy or door in reach
        healing = action[2] == 3 and self.can_heal
        failed_heal = action[2] == 3 and not self.can_heal
        resting = action[3] == 1 and self.can_rest
        rested = False

        if healing:
            s = self.heal()
            jumped = False
        elif resting:
            s, rested = self.rest()
            jumped = False
        else:
            act(action[0], action[1], 0 if failed_heal else action[2], 0)
            s = wait(0.1)

        left = s["scene"] != self.scene
        won = s["scene"] == self.next_scene
        gained = 0 if left else self.advance(s)
        self.stuck = 0 if gained else self.stuck + 1
        damage = max(0, self.hp - s["hp"])
        healed = healing and s["hp"] > self.hp
        self.hp = s["hp"]
        hits = s["hits"] - self.hits                # doors, spikes, lifeblood...
        self.hits = s["hits"]
        wall_hits = hits if self.near_wall else 0   # breakable walls are worth a bit more
        enemy_hits = s["enemy_hits"] - self.enemy_hits
        self.enemy_hits = s["enemy_hits"]
        soul = max(0, s["soul"] - self.soul)
        self.soul = s["soul"]

        # don't penalize recovery (just the initial fall)
        closer = 0
        if not left:
            self.closest = self.find_closest(s)
            progress = self.progress(s)
            closer = progress - self.last
            self.last = progress

        died = not left and s["hp"] <= 1

        reward = (gained + closer - 0.02 - 0.1 * jumped - 0.2 * slashed - 0.3 * wasted - 0.1 * upslashed + 0.5 * hits
            + 0.25 * wall_hits + 2.5 * enemy_hits - 5 * damage - 40 * died + 50 * won)
        reward += 2.5 * healed + 0.03 * soul - 0.2 * failed_heal
        reward += (-10 if self.rested else 25) if rested else 0

        self.rested = self.rested or rested
        finished = left or died
        got_stuck = self.stuck >= 120
        passed = won or (self.spot + 1 < len(SPOTS[SCENE]) and self.idx >= SPOTS[SCENE][self.spot + 1])
        mastered = self.rates[self.spot] >= 0.9
        stopped = got_stuck or (END_SECTIONS and passed and not left and not mastered)

        if finished or stopped:
            self.rates[self.spot] += 0.1 * (passed - self.rates[self.spot])

        return self.get_observation(s), float(reward), finished, stopped, {"won": won}

    # hold the heal button until it heals, gets hit, or 2 seconds pass
    def heal(self):
        for _ in range(20):
            act(0, 0, 3, 0)
            s = wait(0.1)
            if s["hp"] != self.hp:
                break

        release_all()
        return s

    def rest(self):
        act(0, 0, 0, 1)
        rested = wait(3)["resting"]
        act(0, 1, 0, 0)
        s = wait(1)
        release_all()
        return s, rested

    def advance(self, s):
        old = self.idx
        for i in range(old + 1, min(old + 11, len(self.points))):
            if math.dist((s["x"], s["y"]), self.points[i]) < 2:
                self.idx = i

        return self.idx - old

    def find_closest(self, s):
        pos = (s["x"], s["y"])

        # the route passes close to itself, so check the furthest waypoint first
        if math.dist(self.points[self.idx], pos) < 3:
            return self.idx

        return min(range(self.idx + 1), key=lambda i: math.dist(self.points[i], pos))

    def next_point(self):
        return min(self.idx + 1, self.closest + 2, len(self.points) - 1)

    def progress(self, s):
        # 0.2 per waypoint, and 0.1 per unit of distance to the next one
        return 0.2 * self.closest - 0.1 * math.dist(self.points[self.next_point()], (s["x"], s["y"]))

    def get_observation(self, s):
        at = min(self.idx, self.closest + 1)
        wx, wy = self.points[self.next_point()]

        values = [
            s["vx"] / 20,
            s["vy"] / 20,
            s["grounded"],
            s["hp"] / 5,
            (wx - s["x"]) / 10,
            (wy - s["y"]) / 10,
            at / len(self.points),
            "z" in held,
            "x" in held
        ]
        values += [d / 15 for d in s["rays"]]
        values += [e / 15 for e in s["enemies"]]
        values += [d / 15 for d in s["spikes"]]
        values += s["names"]                        # 1 = vengefly, -1 = crawlid
        values += [d / 15 for d in s["breakable"]]  # closest door or breakable floor
        self.near_wall = max(abs(d) for d in s["breakable"]) < 4

        # 1 if a normal slash can reach an enemy (3.3 units, plus a bit for the enemy's width)
        enemies = zip(s["enemies"][::2], s["enemies"][1::2])
        self.in_range = any(abs(x) < 3.5 and abs(y) < 1.5 for x, y in enemies)
        values.append(1.0 if self.in_range else 0.0)

        # healing takes 33 soul and only works on the ground
        self.can_heal = s["grounded"] and s["soul"] >= 33 and s["hp"] < 5
        values += [s["soul"] / 99, 1.0 if self.can_heal else 0.0]

        # benching time
        x, y = s["bench"]
        self.can_rest = abs(x) < 1.3 and abs(y) < 1 and s["grounded"]
        values += [x / 15, y / 15, self.can_rest, self.rested]

        for enemy in s["fight_enemies"]:
            values += [float(e) / 30 for e in enemy[:4]]

        values += [a / 30 for a in s["attacks"]]

        return np.clip(np.array(values, dtype=np.float32), -1, 1)

    def result(self):
        return f"Got to waypoint {self.idx} of {len(self.points) - 1}"