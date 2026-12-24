import glob, os
from stable_baselines3 import PPO
import hk_env
from hk_env import HKEnv
from controls import release_all, resume

# load the newest model
newest = max(glob.glob("checkpoints/*.zip") + glob.glob("ppo.zip"), key=os.path.getmtime)
print("Playing", newest)
model = PPO.load(newest, device="cpu")

# let the knight go
hk_env.END_SECTIONS = False
env = HKEnv()
resume()
try:
    obs, _ = env.reset(options={'spot': 0})  # start at spot 0 (start of the path)
    done = False

    # run the model until it dies or wins
    while not done:
        action, _ = model.predict(obs)
        obs, _, finished, got_stuck, info = env.step(action)
        done = finished or got_stuck

    print("Won!" if info["won"] else f"Got to waypoint {env.idx} of {len(env.points) - 1}")
finally:
    release_all()