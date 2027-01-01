import secrets
from typing import TYPE_CHECKING

from cogip import models
from cogip.cpp.libraries.models import MotionDirection
from cogip.models.artifacts import FixedObstacle, FixedObstacleID
from cogip.tools.planner.actions.action import Action
from cogip.tools.planner.actions.strategy import Strategy
from cogip.tools.planner.actions.utils import get_relative_pose
from cogip.tools.planner.avoidance.avoidance import AvoidanceStrategy
from cogip.tools.planner.pose import Pose

if TYPE_CHECKING:
    from ..planner import Planner


class TestRelativePoseAction(Action):
    """
    Relative pose unit test action.
    """

    def __init__(self, planner: "Planner", strategy: Strategy):
        super().__init__("TestRelativePose action", planner, strategy)
        self.before_action_func = self.before_action
        self.after_action_func = self.after_action

    async def before_action(self):
        self.logger.info(f"{self.name}: before_action")
        self.avoidance_strategy_backup = self.planner.shared_properties.avoidance_strategy
        self.planner.shared_properties.avoidance_strategy = AvoidanceStrategy.Disabled.val
        self.robot_width = self.planner.shared_properties.robot_width
        self.planner.shared_properties.robot_width = 0
        self.fixed_obstacles = self.planner.game_context.fixed_obstacles
        self.fixed_obstacles_backup = dict(self.fixed_obstacles)
        self.fixed_obstacles.clear()

        self.centers = [
            models.Pose(x=0, y=0, O=0),
            models.Pose(x=500, y=500, O=secrets.randbelow(360) - 180),
            models.Pose(x=-500, y=500, O=secrets.randbelow(360) - 180),
            models.Pose(x=-500, y=-500, O=secrets.randbelow(360) - 180),
            models.Pose(x=500, y=-500, O=secrets.randbelow(360) - 180),
        ]
        await self.generate_poses()

    async def after_action(self):
        self.logger.info(f"{self.name}: after_action")
        self.restore()

    def restore(self) -> None:
        self.planner.shared_properties.robot_width = self.robot_width
        self.planner.shared_properties.avoidance_strategy = self.avoidance_strategy_backup
        self.fixed_obstacles.clear()
        self.fixed_obstacles.update(self.fixed_obstacles_backup)

    async def generate_poses(self):
        if not self.centers:
            return

        ref_pose = self.centers.pop(0)

        self.fixed_obstacles[FixedObstacleID.Test1] = FixedObstacle(
            **ref_pose.model_dump(),
            length=10,
            width=self.robot_width * 2,
            id=FixedObstacleID.Test1,
        )
        self.fixed_obstacles[FixedObstacleID.Test2] = FixedObstacle(
            **get_relative_pose(
                ref_pose,
                front_offset=0,
                angular_offset=90,
            ).model_dump(),
            length=10,
            width=self.robot_width * 3,
            id=FixedObstacleID.Test2,
        )

        pose1 = Pose(
            **get_relative_pose(
                ref_pose,
                front_offset=-self.robot_width / 2,
                side_offset=-self.robot_width / 2,
                angular_offset=0,
            ).model_dump(),
            motion_direction=MotionDirection.FORWARD_ONLY,
        )
        self.poses.append(pose1)

        pose2 = Pose(
            **get_relative_pose(
                ref_pose,
                front_offset=-self.robot_width / 2,
                side_offset=self.robot_width / 2,
                angular_offset=0,
            ).model_dump(),
            motion_direction=MotionDirection.FORWARD_ONLY,
        )
        self.poses.append(pose2)

        pose3 = Pose(
            **get_relative_pose(
                ref_pose,
                front_offset=self.robot_width / 2,
                side_offset=self.robot_width / 2,
                angular_offset=180,
            ).model_dump(),
            motion_direction=MotionDirection.FORWARD_ONLY,
        )
        self.poses.append(pose3)

        pose4 = Pose(
            **get_relative_pose(
                ref_pose,
                front_offset=self.robot_width / 2,
                side_offset=-self.robot_width / 2,
                angular_offset=180,
            ).model_dump(),
            motion_direction=MotionDirection.FORWARD_ONLY,
        )
        self.poses.append(pose4)

        pose4.after_pose_func = self.generate_poses

    def weight(self) -> float:
        return 1000000.0


class TestRelativePoseStrategy(Strategy):
    def __init__(self, planner: "Planner"):
        super().__init__(planner)
        self.append(TestRelativePoseAction(planner, self))
