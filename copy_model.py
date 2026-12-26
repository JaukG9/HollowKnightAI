import glob, os, shutil

# copy the newest model to every route that doesn't have one yet
newest = max(glob.glob("checkpoints/*/*.zip") + glob.glob("models/*.zip"), key=os.path.getmtime)
print("Newest model:", newest)

for route in glob.glob("routes/*.json"):
    name = os.path.basename(route)[:-5]
    if glob.glob(f"checkpoints/{name}/*.zip") + glob.glob(f"models/ppo_{name}.zip"):
        continue

    shutil.copy2(newest, f"models/ppo_{name}.zip")
    print("Copied to", name)
