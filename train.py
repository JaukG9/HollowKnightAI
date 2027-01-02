import glob, os, time
from stable_baselines3 import PPO
from stable_baselines3.common.callbacks import CheckpointCallback
from hk_env import HKEnv, SCENE, SPOTS, FIGHTS
from fight_env import FightEnv
from controls import release_all, pause, resume

env = FightEnv() if SCENE in FIGHTS else HKEnv()

class SafeCheckpoint(CheckpointCallback):
    def _on_rollout_end(self):
        release_all()
        pause()
        print(" | ".join(f"{s}: {r:.0%}" for s, r in zip(SPOTS.get(SCENE, ["won"]), env.rates)))

    def _on_rollout_start(self):
        resume()

saves = glob.glob(f"checkpoints/{SCENE}/*.zip") + glob.glob(f"models/ppo_{SCENE}.zip")
if saves:
    newest = max(saves, key=os.path.getmtime)
    print("Continuing from", newest)
    model = PPO.load(newest, env, device="cpu", n_steps=8192, batch_size=256)
else:
    model = PPO("MlpPolicy", env, device="cpu", verbose=1, gamma=0.995, ent_coef=0.01, n_steps=2048,
        policy_kwargs=dict(net_arch=[256, 256]))

resume()
time.sleep(3)
try:
    model.learn(1_000_000, callback=SafeCheckpoint(10_000, f"checkpoints/{SCENE}"), reset_num_timesteps=False)
finally:
    release_all()
    resume()
    model.save(f"models/ppo_{SCENE}")