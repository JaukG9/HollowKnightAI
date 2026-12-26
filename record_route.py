import json, math
from bridge import get_state
from hk_env import SCENE

ROUTE_NAME = SCENE

s = get_state()
start_scene = s["scene"]
points = [(s["x"], s["y"])]

print("start")

while s["scene"] == start_scene:
    if math.dist(points[-1], (s["x"], s["y"])) > 2:
        points.append((s["x"], s["y"]))

    s = get_state()

json.dump({"scene": start_scene, "next": s["scene"], "points": points}, open(f"routes/{ROUTE_NAME}.json", "w"))
print(len(points), f"routes/{ROUTE_NAME}.json")