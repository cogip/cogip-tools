import asyncio
from typing import TYPE_CHECKING

from colorzero import Color

from cogip.tools.planner.actions.action import Action
from cogip.tools.planner.actions.strategy import Strategy
from cogip.tools.planner.actions.utils import set_countdown_color
from cogip.tools.planner.avoidance.avoidance import AvoidanceStrategy
from cogip.tools.planner.pose import Pose

if TYPE_CHECKING:
    from ..planner import Planner


class Pami3Action(Action):
    """
    Action for PAMI 3.
    """

    def __init__(self, planner: "Planner", strategy: Strategy, start_delay: int, wait: bool = True):
        super().__init__("PAMI 3 action", planner, strategy, interruptable=False)
        self.wait = wait
        self.before_action_func = self.before_action
        self.start_delay = start_delay
        self.initial_delay = 15

    def set_avoidance(self, new_strategy: AvoidanceStrategy):
        self.logger.info(f"{self.name}: set avoidance to {new_strategy.name}")
        self.planner.shared_properties.avoidance_strategy = new_strategy.val

    async def before_action(self):
        self.start_pose = self.pose_current.model_copy()

        pose1 = Pose(
            x=self.start_pose.x,
            y=-1400,
            max_speed_linear=100,
            max_speed_angular=100,
            bypass_final_orientation=True,
            before_pose_func=self.before_pose1,
            after_pose_func=self.after_pose1,
        )
        self.poses.append(pose1)
        self.logger.info(f"{self.name}: pose1: x={pose1.x: 5.2f} y={pose1.y: 5.2f} O={pose1.O: 3.2f}°")

        pose2 = Pose(
            x=self.start_pose.x,
            y=-1200,
            max_speed_linear=100,
            max_speed_angular=100,
            bypass_final_orientation=True,
            before_pose_func=self.before_pose2,
            after_pose_func=self.after_pose2,
        )
        self.poses.append(pose2)
        self.logger.info(f"{self.name}: pose2: x={pose2.x: 5.2f} y={pose2.y: 5.2f} O={pose2.O: 3.2f}°")

    async def before_pose1(self):
        self.logger.info(f"{self.name}: before_pose1")
        self.set_avoidance(AvoidanceStrategy.Disabled)
        await asyncio.sleep(self.initial_delay)

    async def after_pose1(self):
        self.logger.info(f"{self.name}: after_pose1")
        self.set_avoidance(AvoidanceStrategy.AvoidanceCpp)

    async def before_pose2(self):
        self.logger.info(f"{self.name}: before_pose2")
        if self.wait:
            await self.planner.pami_event.wait()

        self.planner.led.color = Color("lightblue")
        await set_countdown_color(self.planner, "orange")
        await asyncio.sleep(self.start_delay)
        self.planner.led.color = Color("green")
        await set_countdown_color(self.planner, "green")

    async def after_pose2(self):
        self.logger.info(f"{self.name}: after_pose2")
        self.planner.led.color = Color("red")
        await set_countdown_color(self.planner, "red")
        self.strategy.clear()
        self.planner.flag_motor.on()

    def weight(self) -> float:
        return 9_999_999.0


class Pami4Action(Action):
    """
    Action for PAMI 4.

    Plan:
    """

    def __init__(self, planner: "Planner", strategy: Strategy, start_delay: int, wait: bool = True):
        super().__init__("PAMI 4 action", planner, strategy, interruptable=False)
        self.wait = wait
        self.before_action_func = self.before_action
        self.start_delay = start_delay
        self.initial_delay = 5

    def set_avoidance(self, new_strategy: AvoidanceStrategy):
        self.logger.info(f"{self.name}: set avoidance to {new_strategy.name}")
        self.planner.shared_properties.avoidance_strategy = new_strategy.val

    async def before_action(self):
        self.start_pose = self.pose_current.model_copy()

        pose1 = Pose(
            x=self.start_pose.x,
            y=-1400,
            max_speed_linear=100,
            max_speed_angular=100,
            bypass_final_orientation=True,
            before_pose_func=self.before_pose1,
            after_pose_func=self.after_pose1,
        )
        self.poses.append(pose1)
        self.logger.info(f"{self.name}: pose1: x={pose1.x: 5.2f} y={pose1.y: 5.2f} O={pose1.O: 3.2f}°")

        pose2 = Pose(
            x=self.start_pose.x,
            y=-1200,
            max_speed_linear=100,
            max_speed_angular=100,
            bypass_final_orientation=True,
            before_pose_func=self.before_pose2,
            after_pose_func=self.after_pose2,
        )
        self.poses.append(pose2)
        self.logger.info(f"{self.name}: pose2: x={pose2.x: 5.2f} y={pose2.y: 5.2f} O={pose2.O: 3.2f}°")

    async def before_pose1(self):
        self.logger.info(f"{self.name}: before_pose1")
        self.set_avoidance(AvoidanceStrategy.Disabled)
        await asyncio.sleep(self.initial_delay)

    async def after_pose1(self):
        self.logger.info(f"{self.name}: after_pose1")
        self.set_avoidance(AvoidanceStrategy.AvoidanceCpp)

    async def before_pose2(self):
        self.logger.info(f"{self.name}: before_pose2")
        if self.wait:
            await self.planner.pami_event.wait()

        self.planner.led.color = Color("lightblue")
        await set_countdown_color(self.planner, "orange")
        await asyncio.sleep(self.start_delay)
        self.planner.led.color = Color("green")
        await set_countdown_color(self.planner, "green")

    async def after_pose2(self):
        self.logger.info(f"{self.name}: after_pose2")
        self.planner.led.color = Color("red")
        await set_countdown_color(self.planner, "red")
        self.strategy.clear()
        self.planner.flag_motor.on()

    def weight(self) -> float:
        return 9_999_999.0


class Pami5Action(Action):
    """
    Action for PAMI 5.
    """

    def __init__(self, planner: "Planner", strategy: Strategy, start_delay: int, wait: bool = True):
        super().__init__("PAMI 5 action", planner, strategy, interruptable=False)
        self.wait = wait
        self.before_action_func = self.before_action
        self.start_delay = start_delay
        self.initial_delay = 10

    def set_avoidance(self, new_strategy: AvoidanceStrategy):
        self.logger.info(f"{self.name}: set avoidance to {new_strategy.name}")
        self.planner.shared_properties.avoidance_strategy = new_strategy.val

    async def before_action(self):
        self.start_pose = self.pose_current.model_copy()

        pose1 = Pose(
            x=self.start_pose.x,
            y=-1400,
            max_speed_linear=100,
            max_speed_angular=100,
            bypass_final_orientation=True,
            before_pose_func=self.before_pose1,
            after_pose_func=self.after_pose1,
        )
        self.poses.append(pose1)
        self.logger.info(f"{self.name}: pose1: x={pose1.x: 5.2f} y={pose1.y: 5.2f} O={pose1.O: 3.2f}°")

        pose2 = Pose(
            x=self.start_pose.x,
            y=-1200,
            max_speed_linear=100,
            max_speed_angular=100,
            bypass_final_orientation=True,
            before_pose_func=self.before_pose2,
            after_pose_func=self.after_pose2,
        )
        self.poses.append(pose2)
        self.logger.info(f"{self.name}: pose2: x={pose2.x: 5.2f} y={pose2.y: 5.2f} O={pose2.O: 3.2f}°")

    async def before_pose1(self):
        self.logger.info(f"{self.name}: before_pose1")
        self.set_avoidance(AvoidanceStrategy.Disabled)
        await asyncio.sleep(self.initial_delay)

    async def after_pose1(self):
        self.logger.info(f"{self.name}: after_pose1")
        self.set_avoidance(AvoidanceStrategy.AvoidanceCpp)

    async def before_pose2(self):
        self.logger.info(f"{self.name}: before_pose2")
        if self.wait:
            await self.planner.pami_event.wait()

        self.planner.led.color = Color("lightblue")
        await set_countdown_color(self.planner, "orange")
        await asyncio.sleep(self.start_delay)
        self.planner.led.color = Color("green")
        await set_countdown_color(self.planner, "green")

    async def after_pose2(self):
        self.logger.info(f"{self.name}: after_pose2")
        self.planner.led.color = Color("red")
        await set_countdown_color(self.planner, "red")
        self.strategy.clear()
        self.planner.flag_motor.on()

    def weight(self) -> float:
        return 9_999_999.0


class Pami6Action(Action):
    """
    Action for PAMI 6.
    """

    def __init__(self, planner: "Planner", strategy: Strategy, start_delay: int, wait: bool = True):
        super().__init__("PAMI 6 action", planner, strategy, interruptable=False)
        self.wait = wait
        self.before_action_func = self.before_action
        self.start_delay = start_delay
        self.initial_delay = 0

    def set_avoidance(self, new_strategy: AvoidanceStrategy):
        self.logger.info(f"{self.name}: set avoidance to {new_strategy.name}")
        self.planner.shared_properties.avoidance_strategy = new_strategy.val

    async def before_action(self):
        self.start_pose = self.pose_current.model_copy()

        pose1 = Pose(
            x=self.start_pose.x,
            y=-1400,
            max_speed_linear=100,
            max_speed_angular=100,
            bypass_final_orientation=True,
            before_pose_func=self.before_pose1,
            after_pose_func=self.after_pose1,
        )
        self.poses.append(pose1)
        self.logger.info(f"{self.name}: pose1: x={pose1.x: 5.2f} y={pose1.y: 5.2f} O={pose1.O: 3.2f}°")

        pose2 = Pose(
            x=self.start_pose.x,
            y=-1200,
            max_speed_linear=100,
            max_speed_angular=100,
            bypass_final_orientation=True,
            before_pose_func=self.before_pose2,
            after_pose_func=self.after_pose2,
        )
        self.poses.append(pose2)
        self.logger.info(f"{self.name}: pose2: x={pose2.x: 5.2f} y={pose2.y: 5.2f} O={pose2.O: 3.2f}°")

    async def before_pose1(self):
        self.logger.info(f"{self.name}: before_pose1")
        self.set_avoidance(AvoidanceStrategy.Disabled)
        await asyncio.sleep(self.initial_delay)

    async def after_pose1(self):
        self.logger.info(f"{self.name}: after_pose1")
        self.set_avoidance(AvoidanceStrategy.AvoidanceCpp)

    async def before_pose2(self):
        self.logger.info(f"{self.name}: before_pose2")
        if self.wait:
            await self.planner.pami_event.wait()

        self.planner.led.color = Color("lightblue")
        await set_countdown_color(self.planner, "orange")
        await asyncio.sleep(self.start_delay)
        self.planner.led.color = Color("green")
        await set_countdown_color(self.planner, "green")

    async def after_pose2(self):
        self.logger.info(f"{self.name}: after_pose2")
        self.planner.led.color = Color("red")
        await set_countdown_color(self.planner, "red")
        self.strategy.clear()
        self.planner.flag_motor.on()

    def weight(self) -> float:
        return 9_999_999.0


class Pami3Strategy(Strategy):
    def __init__(self, planner: "Planner"):
        super().__init__(planner)
        self.append(Pami3Action(planner, self, start_delay=5))


class Pami4Strategy(Strategy):
    def __init__(self, planner: "Planner"):
        super().__init__(planner)
        self.append(Pami4Action(planner, self, start_delay=0))


class Pami5Strategy(Strategy):
    def __init__(self, planner: "Planner"):
        super().__init__(planner)
        self.append(Pami5Action(planner, self, start_delay=5))


class Pami6Strategy(Strategy):
    def __init__(self, planner: "Planner"):
        super().__init__(planner)
        self.append(Pami6Action(planner, self, start_delay=0))


# Standalone strategies


class Pami3StandaloneStrategy(Strategy):
    def __init__(self, planner: "Planner"):
        super().__init__(planner)
        action = Pami3Action(planner, self, start_delay=0, wait=False)
        action.initial_delay = 0
        self.append(action)


class Pami4StandaloneStrategy(Strategy):
    def __init__(self, planner: "Planner"):
        super().__init__(planner)
        action = Pami4Action(planner, self, start_delay=0, wait=False)
        action.initial_delay = 0
        self.append(action)


class Pami5StandaloneStrategy(Strategy):
    def __init__(self, planner: "Planner"):
        super().__init__(planner)
        action = Pami5Action(planner, self, start_delay=0, wait=False)
        action.initial_delay = 0
        self.append(action)


class Pami6StandaloneStrategy(Strategy):
    def __init__(self, planner: "Planner"):
        super().__init__(planner)
        action = Pami6Action(planner, self, start_delay=0, wait=False)
        action.initial_delay = 0
        self.append(action)
