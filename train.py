import time
from stable_baselines3 import PPO
from stable_baselines3.common.callbacks import CheckpointCallback
from hk_env import HKEnv
from controls import release_all

class SafeCheckpoint(CheckpointCallback):
    def _on_rollout_end(self):
        release_all()

model = PPO("MlpPolicy", HKEnv(), device="cpu", verbose=1, gamma=0.995, ent_coef=0.01, n_steps=2048, policy_kwargs=dict(net_arch=[256, 256]))

time.sleep(3)
try:
    model.learn(1_000_000, callback=SafeCheckpoint(10_000, "checkpoints"))
finally:
    release_all()
    model.save("ppo")