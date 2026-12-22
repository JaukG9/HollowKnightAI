import json, math
from bridge import get_state

s = get_state()
start_scene = s["scene"]
points = [(s["x"], s["y"])]

while s["scene"] == start_scene:
    if math.dist(points[-1], (s["x"], s["y"])) > 2:
        points.append((s["x"], s["y"]))

    s = get_state()

json.dump({"scene": start_scene, "points": points}, open("waypoints.json", "w"))
print(len(points), "waypoints")