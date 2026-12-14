#!/usr/bin/env python3\


import os
import subprocess
import sys

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
CFG = os.path.join(PKG, "config")

FOOTPRINT = "[[0.30, 0.20], [0.30, -0.20], [-0.30, -0.20], [-0.30, 0.20]]"  #


def share(pkg):
    prefix = subprocess.check_output(["ros2", "pkg", "prefix", pkg], text=True).strip()
    return os.path.join(prefix, "share", pkg)


def load(path):
    with open(path) as f:
        return yaml.safe_load(f)


def save(data, path):
    with open(path, "w") as f:
        yaml.dump(data, f, sort_keys=False, default_flow_style=False)
    print("wrote", path)


def need(d, *keys):
    """Walk d[keys...] and fail loudly if a key is missing (so nothing is silently skipped)."""
    for k in keys:
        if not isinstance(d, dict) or k not in d:
            sys.exit(f"ERROR: key path not found in default file: {' > '.join(keys)}")
        d = d[k]
    return d


def patch_slam(cfg):
    p = need(cfg, "slam_toolbox", "ros__parameters")
    p.update({
        "odom_frame": "odom", "map_frame": "map", "base_frame": "base_link",
        "scan_topic": "/scan", "mode": "mapping", "resolution": 0.05,
        "min_laser_range": 0.12, "max_laser_range": 8.0,
        "use_scan_matching": True,
        "minimum_travel_distance": 0.1, "minimum_travel_heading": 0.1,
    })


def set_scan_ranges(costmap_params):
    for layer_name in costmap_params.get("plugins", []):
        layer = costmap_params.get(layer_name, {})
        for src in layer.get("observation_sources", "").split():
            s = layer.get(src)
            if isinstance(s, dict):
                s["obstacle_max_range"] = 6.0
                s["raytrace_max_range"] = 7.0
                print(f"  {layer_name}.{src}: obstacle_max_range=6.0, raytrace_max_range=7.0")


def patch_nav2(cfg):

    amcl = need(cfg, "amcl", "ros__parameters")
    amcl.update({
        "global_frame_id": "map", "odom_frame_id": "odom", "base_frame_id": "base_link",
        "scan_topic": "/scan",
        "robot_model_type": "nav2_amcl::DifferentialMotionModel",
        "laser_min_range": 0.12, "laser_max_range": 8.0, "tf_broadcast": True,
    })


    for name in ("local_costmap", "global_costmap"):
        cm = need(cfg, name, name, "ros__parameters")
        cm.pop("robot_radius", None)
        cm["footprint"] = FOOTPRINT
        need(cm, "inflation_layer")["inflation_radius"] = 0.55
        print(name)
        set_scan_ranges(cm)
    lc = need(cfg, "local_costmap", "local_costmap", "ros__parameters")
    lc["width"] = 8
    lc["height"] = 8


    cs = need(cfg, "controller_server", "ros__parameters")
    fp = need(cs, "FollowPath")
    fp.update({"vx_max": 0.4, "vx_min": -0.1, "wz_max": 1.0,
               "ax_max": 1.0, "ax_min": -1.0, "az_max": 2.0})
    need(fp, "CostCritic")["consider_footprint"] = True
    pc = need(cs, "progress_checker")
    pc["required_movement_radius"] = 0.15
    pc["movement_time_allowance"] = 15.0


    vs = need(cfg, "velocity_smoother", "ros__parameters")
    vs["max_velocity"] = [0.4, 0.0, 1.0]
    vs["min_velocity"] = [-0.1, 0.0, -1.0]
    vs["max_accel"] = [1.0, 0.0, 2.0]
    vs["max_decel"] = [-1.0, 0.0, -2.0]


    need(cfg, "collision_monitor", "ros__parameters")["base_frame_id"] = "base_link"


def main():
    os.makedirs(CFG, exist_ok=True)
    if len(sys.argv) == 3:
        slam_src, nav2_src = sys.argv[1], sys.argv[2]
    else:
        slam_src = os.path.join(share("slam_toolbox"), "config", "mapper_params_online_async.yaml")
        nav2_src = os.path.join(share("nav2_bringup"), "params", "nav2_params.yaml")

    slam = load(slam_src)
    patch_slam(slam)
    save(slam, os.path.join(CFG, "slam_params.yaml"))

    nav2 = load(nav2_src)
    patch_nav2(nav2)
    save(nav2, os.path.join(CFG, "nav2_params.yaml"))
    print("Done.")


if __name__ == "__main__":
    main()
