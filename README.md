# ROS 2 Gazebo SLAM & Nav2 Robot

**By Kevin Ihab Maher**

A ROS 2 Jazzy simulation project featuring a custom differential-drive robot that maps a Gazebo street environment with SLAM Toolbox, localizes with AMCL, and navigates around obstacles to a goal using Nav2.

## Overview

The robot starts at one end of a 20 x 12 m street world. A central building blocks the direct route, so the robot must build a map, localize itself on the saved map, and plan a detour around the obstacle to reach the green goal marker.

Verified run: `./run.sh goal 12 0 0` completed successfully in about 36 seconds with 0 recoveries.

## Robot

Custom URDF robot (`my_robot`), not a TurtleBot:

- Body: 0.60 x 0.40 x 0.15 m box, 5 kg
- Drive: differential drive, two continuous-joint wheels
- Wheel radius: 0.10 m
- Wheel separation: 0.45 m
- Front and rear caster balls for stability
- 2D LiDAR: 360 samples, 10 Hz, 0.12-8.0 m range, published on `/scan`
- Odometry and TF published by the Gazebo DiffDrive plugin

## System components

| Component | Role |
|---|---|
| Gazebo (`gz sim`) | Street world, robot physics, LiDAR simulation |
| `ros_gz_bridge` | Bridges `/cmd_vel`, `/odom`, `/joint_states`, `/clock`, `/tf`, `/scan` |
| `robot_state_publisher` | Publishes the robot model and link transforms |
| SLAM Toolbox | Builds the occupancy map from LiDAR scans |
| AMCL + map server | Localizes the robot on the saved map |
| Nav2 | Global/local planning and obstacle avoidance |
| RViz2 | Map, robot model, LaserScan, and path visualization |

## Repository structure

```text
ros2-gazebo-slam-nav2/
├── config/
│   ├── nav2_params.yaml
│   └── slam_params.yaml
├── launch/
│   └── sim.launch.py
├── maps/
│   ├── detour_street.pgm
│   └── detour_street.yaml
├── scripts/
│   └── setup_configs.py
├── urdf/
│   └── robot.urdf
├── worlds/
│   └── detour_street.sdf
├── run.sh
├── LICENSE
└── README.md
```

## Requirements

- Ubuntu with ROS 2 Jazzy
- Gazebo Sim (`gz`)
- Nav2 (`nav2_bringup`, `nav2_map_server`)
- SLAM Toolbox
- RViz2
- `ros_gz_bridge`, `ros_gz_sim`, `robot_state_publisher`, `teleop_twist_keyboard`

## Setup

Clone this repository into a ROS 2 workspace as `robot_description`:

```bash
mkdir -p ~/ros2_ws/src
cd ~/ros2_ws/src
git clone https://github.com/KevinEhab/ros2-gazebo-slam-nav2.git robot_description
cd robot_description
chmod +x run.sh
```

Generate the configuration files once if needed:

```bash
./run.sh setup
```

If Gazebo opens with a gray screen in a virtual machine, use software rendering:

```bash
export LIBGL_ALWAYS_SOFTWARE=1
```

## Mapping workflow

Run each step in its own terminal, in order:

```bash
./run.sh sim       # Gazebo + robot + bridges
./run.sh rviz      # RViz2 visualization
./run.sh slam      # SLAM Toolbox mapping
./run.sh teleop    # drive with the keyboard
./run.sh savemap   # save maps/detour_street.yaml + .pgm
```

In RViz2, set Fixed Frame to `map`, add RobotModel (`/robot_description`), LaserScan (`/scan`, Best Effort), and Map (`/map`, Transient Local).

## Navigation workflow

After mapping, restart the simulation and run:

```bash
./run.sh sim
./run.sh rviz
./run.sh localize  # saved map + AMCL
./run.sh initpose  # initial pose at (0, 0)
./run.sh nav2      # Nav2 navigation stack
./run.sh check     # verify the 5 Nav2 lifecycle nodes are active
./run.sh goal 12 0 0
```

The goal command sends a `NavigateToPose` action goal. The robot plans a path around the central building and drives to the goal marker.

## Notes

- Simulation time is used throughout (`use_sim_time:=true`) so ROS nodes stay synchronized with Gazebo.
- The saved map is included in `maps/`, so navigation can be run without remapping.
- Teleop keys only work when the teleop terminal has focus.

## License

This project is available under the MIT License. See [`LICENSE`](LICENSE).
