# run once: copies the old model into one that has spikes and upslash
import glob, os
from stable_baselines3 import PPO
from hk_env import HKEnv

newest = max(glob.glob("checkpoints/*.zip") + glob.glob("ppo.zip"), key=os.path.getmtime)
old = PPO.load(newest, device="cpu")
assert old.observation_space.shape == (45,), f"{newest} is already converted"

model = PPO("MlpPolicy", HKEnv(), device="cpu", verbose=1, gamma=0.995, ent_coef=0.01, n_steps=2048, policy_kwargs=dict(net_arch=[256, 256]))
model.num_timesteps = old.num_timesteps

weights = model.policy.state_dict()
for name, w in old.policy.state_dict().items():
    if w.shape == (256, 45):
        weights[name][:] = 0 # ignores spikes until it learns about them
        weights[name][:, :45] = w
    elif name.startswith("action_net"):
        weights[name][:7] = w
        weights[name][7] = w[6] # upslash starts as a copy of the normal slash
    else:
        weights[name][:] = w
weights["action_net.bias"][7] -= 1 # but used less often

model.policy.load_state_dict(weights)
model.save("checkpoints/rl_model_spikes")
print("Converted", newest)
