import glob, os, sys
from stable_baselines3 import PPO
import hk_env
from hk_env import HKEnv, SCENE, FIGHTS
from fight_env import FightEnv
from controls import release_all, resume

# load the newest model
newest = max(glob.glob(f"checkpoints/{SCENE}/*.zip") + glob.glob(f"models/ppo_{SCENE}.zip"), key=os.path.getmtime)
print("Playing", newest)
model = PPO.load(newest, device="cpu")

# number of runs, like: python play.py 10
runs = int(sys.argv[1]) if len(sys.argv) > 1 else 1
wins = 0

# let the knight go
hk_env.END_SECTIONS = False
env = FightEnv() if SCENE in FIGHTS else HKEnv()
resume()
try:
    for run in range(runs):
        obs, _ = env.reset(options={"spot": 0})
        done = False

        # run the model until it dies, wins, or gets stuck
        while not done:
            action, _ = model.predict(obs)
            obs, _, finished, got_stuck, info = env.step(action)
            done = finished or got_stuck

        wins += info["won"]
        print(f"Run {run + 1}:", "Won!" if info["won"] else env.result())

    print(f"Won {wins} of {runs}")
finally:
    release_all()