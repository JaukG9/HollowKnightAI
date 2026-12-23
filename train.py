import glob, math, os, time
from stable_baselines3 import PPO
from stable_baselines3.common.callbacks import CheckpointCallback
from hk_env import HKEnv
from controls import release_all, pause, resume

env = HKEnv()

class SafeCheckpoint(CheckpointCallback):
    start = (0, 0)
    moved = False

    # reset ep_rew_mean when the savestate moves
    def _on_step(self):
        if self.moved:
            self.model.ep_info_buffer.clear()
        self.moved = math.dist(self.start, env.start) > 2
        self.start = env.start
        return super()._on_step()

    def _on_rollout_end(self):
        release_all()
        pause()

    def _on_rollout_start(self):
        resume()

saves = glob.glob("checkpoints/*.zip") + glob.glob("ppo.zip")
if saves:
    newest = max(saves, key=os.path.getmtime)
    print("Continuing from", newest)
    model = PPO.load(newest, env, device="cpu")
else:
    model = PPO("MlpPolicy", env, device="cpu", verbose=1, gamma=0.995, ent_coef=0.01, n_steps=2048, policy_kwargs=dict(net_arch=[256, 256]))

resume()
time.sleep(3)
try:
    model.learn(1_000_000, callback=SafeCheckpoint(10_000, "checkpoints"), reset_num_timesteps=False)
finally:
    release_all()
    resume()
    model.save("ppo")