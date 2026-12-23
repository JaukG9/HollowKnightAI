import time
from hk_env import HKEnv
from controls import release_all

env = HKEnv()
time.sleep(3)

try:
    for ep in range(100):
        env.reset()
        total = 0
        done = False

        while not done:
            _, reward, finished, got_stuck, info = env.step(env.action_space.sample())
            total += reward
            done = finished or got_stuck

        print(ep, round(total, 2), env.idx, info["won"])
finally:
    release_all()