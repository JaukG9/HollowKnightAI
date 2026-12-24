import glob, os
from stable_baselines3 import PPO
from hk_env import HKEnv

# used to convert the model to a new model with a different number of inputs
newest = max(glob.glob("checkpoints/*.zip") + glob.glob("ppo.zip"), key=os.path.getmtime)
old = PPO.load(newest, device="cpu")
assert old.observation_space.shape == (71,), f"{newest} doesn't have 71 inputs"

model = PPO("MlpPolicy", HKEnv(), device="cpu", verbose=1, gamma=0.995, ent_coef=0.01, n_steps=2048, policy_kwargs=dict(net_arch=[256, 256]))
model.num_timesteps = old.num_timesteps

weights = model.policy.state_dict()
for name, w in old.policy.state_dict().items():
    if w.shape == (256, 71):
        weights[name][:] = 0
        weights[name][:,:71] = w
    else:
        weights[name][:] = w

model.policy.load_state_dict(weights)
model.save("checkpoints/rl_model_breakables")
print("Converted", newest)
