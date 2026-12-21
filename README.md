# ROS 2 Gazebo SLAM & Nav2 Robot

Individual robotics simulation project by Kevin Ihab Maher

This ROS 2 Jazzy project configures a differential-drive robot for SLAM Toolbox mapping, AMCL localization and Nav2 route planning in Gazebo.

## Overview

The robot starts at one end of a 20 x 12 m street world. A central building blocks the direct route, so the robot must build a map, localize itself on the saved map, and plan a detour around the obstacle to reach the green goal marker.

## Recorded navigation run

Nav2 reported **SUCCEEDED** with `error_code: 0` for one simulated goal. The [movement clip (MP4)](media/robot_moving.mp4) shows the robot approaching the central building and moving along its side. The clip covers part of the run.

| Gazebo street scene | RViz2 occupancy map |
|:---:|:---:|
| <img src="images/gazebo_robot.png" width="245" alt="Blue robot facing the central building between two parked cars"> | ![RViz2 map showing the robot and three obstacles](images/rviz_map.png) |

### Planned detour

The blue line on `/plan` passes to the left of the building in this RViz2 view. It shows the planner's proposed route. The screenshots do not record the full trajectory.

![RViz2 planned path bending around the building alongside Nav2 feedback](images/rviz_path_to_goal.png)

### Goal result

The last visible feedback reports **36.148 seconds** of navigation time, **0 recoveries** and approximately **0.103 m** remaining. The success message follows that sample. The terminal does not show a separate completion time or identify the exact configuration revision.

![Nav2 action feedback and successful terminal result](images/terminal_goal_succeeded.png)

## Map and footprint checks

![Saved occupancy map and configured footprint](images/map_and_footprint.png)

The saved occupancy map has 404 × 281 cells at 0.05 m per cell. The geometry check confirms that the local and global costmaps both use a 0.60 × 0.50 m rectangle. The wheels extend 0.05 m beyond the body on each side.

The map markers show the configured start and goal positions for the default navigation example.

To check the geometry and regenerate the image without ROS, run these commands from the repository root in a Python 3.12 environment.

```bash
python -m pip install -r requirements.txt
python scripts/check_geometry.py
```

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

## Simulation requirements

- Ubuntu 24.04 with ROS 2 Jazzy and python3-yaml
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

Configuration files are included. To regenerate them from installed Jazzy defaults, run the following command. It overwrites both YAML files in `config/`.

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

Stop SLAM and the previous simulation first. From the project root, start each long-running command in a separate terminal. Wait for AMCL before setting the initial pose. Confirm the five checked nodes are active before sending the goal.

```bash
./run.sh sim
./run.sh rviz
./run.sh localize  # saved map + AMCL
./run.sh initpose  # initial pose at (0, 0)
./run.sh nav2      # Nav2 navigation stack
./run.sh check     # verify the 5 Nav2 lifecycle nodes are active
./run.sh goal 12 0 0
```

The goal command sends a `NavigateToPose` action goal. To save feedback and the result for a new run, use `./run.sh goal 12 0 0 2>&1 | tee nav2-goal.log` in place of the last command.

## Notes

- The visualization, localization and navigation commands enable simulation time.
- The saved map is included in `maps/`, so navigation can be run without remapping.
- Teleop keys only work when the teleop terminal has focus.

## License

This project is available under the MIT License. See [`LICENSE`](LICENSE).
