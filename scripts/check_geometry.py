"""Check the published footprint and plot the saved map without starting ROS."""
from ast import literal_eval
from pathlib import Path
import xml.etree.ElementTree as ET

import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from PIL import Image
import yaml

root = Path(__file__).resolve().parents[1]
robot = ET.parse(root / "urdf/robot.urdf")
world = ET.parse(root / "worlds/detour_street.sdf")
nav = yaml.safe_load((root / "config/nav2_params.yaml").read_text())
body = robot.find(".//link[@name='base_link']/collision/geometry/box")
length, width, _ = map(float, body.get("size").split())
wheels = []
for side in ("left", "right"):
    joint = robot.find(f".//joint[@name='{side}_wheel_joint']/origin")
    x, y, _ = map(float, joint.get("xyz").split())
    wheel = robot.find(f".//link[@name='{side}_wheel_link']/collision/geometry/cylinder")
    wheels.append((x, y, float(wheel.get("radius")), float(wheel.get("length"))))

half_width = max(width / 2, *(abs(y) + t / 2 for _, y, _, t in wheels))
half_length = max(length / 2, *(abs(x) + r for x, _, r, _ in wheels))
for key in ("global_costmap", "local_costmap"):
    points = literal_eval(nav[key][key]["ros__parameters"]["footprint"])
    assert set(map(tuple, points)) == {(i * half_length, j * half_width)
                                      for i in (-1, 1) for j in (-1, 1)}, key

meta = yaml.safe_load((root / "maps/detour_street.yaml").read_text())
image = Image.open(root / "maps" / meta["image"])
x0, y0, angle = meta["origin"]
assert angle == 0
scale = meta["resolution"]
goal = list(map(float, world.find(".//model[@name='goal_marker']/pose").text.split()))
fig, (ax, robot_ax) = plt.subplots(1, 2, figsize=(12, 5), width_ratios=[1.6, 1])
ax.imshow(image, cmap="gray", vmin=0, vmax=255, interpolation="nearest",
          extent=(x0, x0 + image.width * scale, y0, y0 + image.height * scale))
for x, y, label, color in [(0, 0, "Start", "#165d9c"), (*goal[:2], "Goal", "#007755")]:
    ax.scatter(x, y, color=color, s=55)
    ax.annotate(label, (x, y), xytext=(0, 10), textcoords="offset points",
                ha="center", color=color, weight="bold")
ax.set(title="Saved map with nominal positions", xlabel="x (m)", ylabel="y (m)")
robot_ax.add_patch(Rectangle((-length/2, -width/2), length, width, color="#b9dbe8"))
for x, y, r, t in wheels:
    robot_ax.add_patch(Rectangle((x-r, y-t/2), 2*r, t, color="#144663"))
robot_ax.add_patch(Rectangle((-half_length, -half_width), 2*half_length, 2*half_width,
                             fill=False, edgecolor="#ac4728", linewidth=2, linestyle="--"))
robot_ax.text(0, 0, f"{2*half_length:.2f} × {2*half_width:.2f} m", ha="center")
robot_ax.set(xlim=(-.36, .36), ylim=(-.32, .32), aspect="equal", xlabel="x (m)",
             ylabel="y (m)", title="Nav2 footprint around body and wheels")
fig.tight_layout()
(root / "images").mkdir(exist_ok=True)
fig.savefig(root / "images/map_and_footprint.png", dpi=150)
print("Both costmaps match the body and wheel envelope.")
