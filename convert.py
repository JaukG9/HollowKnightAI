import glob, os
from stable_baselines3 import PPO
from hk_env import HKEnv, SCENE

# used to convert the model to a new model with a different number of inputs or actions
newest = max(glob.glob(f"checkpoints/{SCENE}/*.zip") + glob.glob(f"models/ppo_{SCENE}.zip"), key=os.path.getmtime)
old = PPO.load(newest, device="cpu")
assert old.observation_space.shape == (80,), f"{newest} doesn't have 80 inputs"

model = PPO("MlpPolicy", HKEnv(), device="cpu", verbose=1, gamma=0.995, ent_coef=0.01, n_steps=2048,
    policy_kwargs=dict(net_arch=[256, 256]))
model.num_timesteps = old.num_timesteps

weights = model.policy.state_dict()
for name, w in old.policy.state_dict().items():
    weights[name][:] = 0  # new inputs and actions start at 0
    weights[name][tuple(slice(n) for n in w.shape)] = w

model.policy.load_state_dict(weights)
model.save(f"checkpoints/{SCENE}/rl_model_attacks")
print("Converted", newest)
