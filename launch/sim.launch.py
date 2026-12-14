
import os

from launch import LaunchDescription
from launch.actions import ExecuteProcess, SetEnvironmentVariable, TimerAction
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.dirname(PKG)
URDF = os.path.join(PKG, "urdf", "robot.urdf")
WORLD = os.path.join(PKG, "worlds", "detour_street.sdf")


def _with_src(var):
    """Add ros2_ws/src to a path variable so Gazebo finds our files."""
    parts = [SRC] + [p for p in os.environ.get(var, "").split(os.pathsep) if p]
    return os.pathsep.join(parts)


def generate_launch_description():
    with open(URDF) as f:
        robot_description = f.read()

    
    gazebo = ExecuteProcess(cmd=["gz", "sim", "-r", WORLD], output="screen")

  
    spawn = TimerAction(
        period=6.0,
        actions=[
            Node(
                package="ros_gz_sim",
                executable="create",
                arguments=["-world", "empty", "-file", URDF,
                           "-name", "my_robot", "-x", "0", "-y", "0", "-z", "0.3"],
                output="screen",
            )
        ],
    )

   
    bridge = Node(
        package="ros_gz_bridge",
        executable="parameter_bridge",
        arguments=[
            "/cmd_vel@geometry_msgs/msg/Twist]gz.msgs.Twist",
            "/odom@nav_msgs/msg/Odometry[gz.msgs.Odometry",
            "/joint_states@sensor_msgs/msg/JointState[gz.msgs.Model",
            "/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock",
            "/model/my_robot/tf@tf2_msgs/msg/TFMessage[gz.msgs.Pose_V",
            "/scan@sensor_msgs/msg/LaserScan[gz.msgs.LaserScan",
        ],
        remappings=[("/model/my_robot/tf", "/tf")],
        output="screen",
    )

 
    rsp = Node(
        package="robot_state_publisher",
        executable="robot_state_publisher",
        parameters=[{
            "use_sim_time": True,
            "robot_description": ParameterValue(robot_description, value_type=str),
        }],
        output="screen",
    )

    return LaunchDescription([
        SetEnvironmentVariable("GZ_SIM_RESOURCE_PATH", _with_src("GZ_SIM_RESOURCE_PATH")),
        SetEnvironmentVariable("GZ_FILE_PATH", _with_src("GZ_FILE_PATH")),
        gazebo,
        bridge,
        rsp,
        spawn,
    ])
