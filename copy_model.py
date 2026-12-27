import glob, os, shutil

# copy the newest model to every route that doesn't have one yet
model = "models/ppo_kings_pass.zip"
print("Newest model:", model)

for route in glob.glob("routes/*.json"):
    name = os.path.basename(route)[:-5]
    if glob.glob(f"checkpoints/{name}/*.zip") + glob.glob(f"models/ppo_{name}.zip"):
        continue

    shutil.copy2(model, f"models/ppo_{name}.zip")
    print("Copied to", name)