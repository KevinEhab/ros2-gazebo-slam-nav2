#!/usr/bin/env bash

cd "$(dirname "$(readlink -f "$0")")" || exit 1

if [[ ! -r /opt/ros/jazzy/setup.bash ]]; then
    echo "ROS 2 Jazzy is required. Install it under /opt/ros/jazzy." >&2
    exit 1
fi
source /opt/ros/jazzy/setup.bash || exit 1
[ -f "../../install/setup.bash" ] && source "../../install/setup.bash"

MAP_NAME="detour_street"

case "$1" in
  setup)
    python3 scripts/setup_configs.py ;;
  sim)
    ros2 launch launch/sim.launch.py ;;
  rviz)
    rviz2 --ros-args -p use_sim_time:=true ;;
  teleop)
    ros2 run teleop_twist_keyboard teleop_twist_keyboard \
      --ros-args -p stamped:=false -r cmd_vel:=/cmd_vel ;;
  slam)
    ros2 launch slam_toolbox online_async_launch.py \
      slam_params_file:="$PWD/config/slam_params.yaml" use_sim_time:=true ;;
  savemap)
    mkdir -p maps
    ros2 run nav2_map_server map_saver_cli -f "$PWD/maps/$MAP_NAME" \
      --ros-args -p use_sim_time:=true -p save_map_timeout:=20.0
    ls -lh "maps/$MAP_NAME".{yaml,pgm} ;;
  localize)
    ros2 launch nav2_bringup localization_launch.py \
      map:="$PWD/maps/$MAP_NAME.yaml" params_file:="$PWD/config/nav2_params.yaml" \
      use_sim_time:=true ;;
  initpose)
    ros2 topic pub -t 5 -r 2 /initialpose geometry_msgs/msg/PoseWithCovarianceStamped \
      '{header: {frame_id: map}, pose: {pose: {position: {x: 0.0, y: 0.0, z: 0.0}, orientation: {w: 1.0}}, covariance: [0.25,0,0,0,0,0, 0,0.25,0,0,0,0, 0,0,0,0,0,0, 0,0,0,0,0,0, 0,0,0,0,0,0, 0,0,0,0,0,0.07]}}' ;;
  nav2)
    ros2 launch nav2_bringup navigation_launch.py \
      params_file:="$PWD/config/nav2_params.yaml" use_sim_time:=true \
      autostart:=true use_composition:=False ;;
  check)
    for n in controller_server planner_server bt_navigator velocity_smoother collision_monitor; do
      echo "===== $n ====="; ros2 lifecycle get "/$n"
    done ;;
  goal)
    X=${2:-12.0}; Y=${3:-0.0}; YAW=${4:-0.0}
    read -r QZ QW < <(python3 -c 'import math, sys; y=float(sys.argv[1]); print(math.sin(y/2), math.cos(y/2))' "$YAW") || exit 1
    ros2 action send_goal /navigate_to_pose nav2_msgs/action/NavigateToPose \
      "{pose: {header: {frame_id: map}, pose: {position: {x: $X, y: $Y, z: 0.0}, orientation: {x: 0.0, y: 0.0, z: $QZ, w: $QW}}}}" \
      --feedback ;;
  *)
    cat << 'USAGE'
Steps (each in its own terminal, in this order):
  setup     once: generate config files from the Jazzy defaults
  sim       Gazebo + robot + bridges + robot_state_publisher
  rviz      RViz2 (use_sim_time)
  teleop    drive the robot with the keyboard
  slam      SLAM Toolbox (mapping)
  savemap   save maps/detour_street.{yaml,pgm}
  localize  map_server + AMCL         (after savemap: stop slam, restart sim)
  initpose  publish the initial pose  (or use 2D Pose Estimate in RViz2)
  nav2      Nav2 navigation stack
  check     verify the 5 Nav2 nodes are active
  goal X Y [YAW]   send a NavigateToPose goal, default 12 0 0
USAGE
    ;;
esac
