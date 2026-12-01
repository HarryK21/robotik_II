#!/usr/bin/env python3

import sys
import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.signals import SignalHandlerOptions
from rclpy.action import ActionClient
from action_msgs.msg import GoalStatus

from nav2_msgs.action import NavigateToPose
from geometry_msgs.msg import Point, Quaternion

# Define your two predetermined poses here (in the 'map' frame)
POSES = [
    {
        "name": "Pose A",
        "position": Point(x=1.0, y=1.0, z=0.0),
        "orientation": Quaternion(x=0.0, y=0.0, z=0.0, w=1.0)  # Facing +X (0 rad)
    },
    {
        "name": "Pose B",
        "position": Point(x=2.0, y=2.5, z=0.0),
        "orientation": Quaternion(x=0.0, y=0.0, z=1.0, w=0.0)  # Facing -X (pi rad)
    }
]


def main():
    global node
    global nav_to_pose_client

    # No spin() here, so let Ctrl + C raise KeyboardInterrupt while the context is still valid
    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)

    node = rclpy.create_node('two_pose_patrol')

    # Create Action Client object with desired message type and action name
    nav_to_pose_client = ActionClient(node, NavigateToPose, 'navigate_to_pose')

    try:
        # Wait for action server to come up
        while not nav_to_pose_client.wait_for_server(timeout_sec=2.0):
            print("Server still not available; waiting...")

        pose_index = 0

        while rclpy.ok():
            current_pose = POSES[pose_index]
            print(f"\n--- Navigating to {current_pose['name']} ---")

            goal_handle = sendGoal(current_pose["position"], current_pose["orientation"])
            status = checkResult(goal_handle)

            if status == GoalStatus.STATUS_SUCCEEDED:
                # Toggle between index 0 and 1
                pose_index = (pose_index + 1) % len(POSES)
            else:
                print(f"Navigation to {current_pose['name']} failed with status: {status}. Retrying...")

    except (KeyboardInterrupt, ExternalShutdownException):
        pass

    nav_to_pose_client.destroy()
    node.destroy_node()
    rclpy.try_shutdown()


def sendGoal(position, orientation):
    global node
    global nav_to_pose_client

    goal = NavigateToPose.Goal()
    goal.pose.header.frame_id = "map"
    goal.pose.header.stamp = node.get_clock().now().to_msg()

    goal.pose.pose.position = position
    goal.pose.pose.orientation = orientation

    print(f"Sending goal => X: {position.x}, Y: {position.y}")

    send_goal_future = nav_to_pose_client.send_goal_async(goal)
    rclpy.spin_until_future_complete(node, send_goal_future)

    goal_handle = send_goal_future.result()

    if not goal_handle.accepted:
        print("Goal was rejected")
        nav_to_pose_client.destroy()
        node.destroy_node()
        rclpy.shutdown()
        sys.exit(0)

    print("Goal Accepted!")
    return goal_handle


def checkResult(goal_handle):
    get_result_future = goal_handle.get_result_async()
    rclpy.spin_until_future_complete(node, get_result_future)

    status = get_result_future.result().status

    if status == GoalStatus.STATUS_SUCCEEDED:
        print("Reached Goal!!!")

    return status


if __name__ == '__main__':
    main()
