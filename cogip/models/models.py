"""
This module contains all data models used in the monitor.

The models are based on [Pydantic](https://pydantic-docs.helpmanual.io/) models,
allowing them to be loaded from/exported to JSON strings/files.
All values are automatically verified and converted to the expected data type,
an exception being raised if impossible.
"""

import math
from typing import Annotated, ClassVar

import numpy as np
from numpy.typing import ArrayLike
from pydantic import BaseModel, Field, model_validator

from cogip.cpp.libraries.models import MotionDirection
from cogip.cpp.libraries.models import Pose as SharedPose
from cogip.cpp.libraries.models import PoseOrder as SharedPoseOrder
from cogip.models import Camp
from cogip.protobuf import PB_PathPose, PB_SpeedOrder


class MenuEntry(BaseModel):
    """
    Represents one entry in a firmware's shell menu

    Attributes:
        cmd: Command name
        desc: Description of the command

    Examples:
        The following line shows how to initialize this class from a JSON
        string received on the serial port:
        ```py
        MenuEntry.model_validate_json("{\\"cmd\\": \\"_state\\", \\"desc\\": \\"Print current state\\"}")
        ```
    """

    cmd: str
    desc: str


class ShellMenu(BaseModel):
    """
    Represents a firmware's shell menu.

    Attributes:
        name: Name of the menu
        entries: List of the menu entries

    Examples:
        The following line shows how to initialize this class from a JSON
        string received on the serial port:
        ```py
        ShellMenu.model_validate_json(
            "{\\"name\\": \\"planner\\","
            " \\"entries\\": ["
            "    {\\"cmd\\": \\"_help_json\\", \\"desc\\": \\"Display available commands in JSON format\\"},"
            "    {\\"cmd\\": \\"_state\\", \\"desc\\": \\"Print current state\\"}
            "]}"
        )
        ```
    """

    name: str
    entries: list[MenuEntry]


class Vertex(BaseModel):
    """
    Represents a point in 2D/3D coordinates.

    Attributes:
        x: X position
        y: Y position
        z: Z position (optional)
    """

    x: float = 0.0
    y: float = 0.0
    z: float = 0.0

    def __hash__(self):
        return hash((type(self),) + tuple(self.__dict__.values()))


class Pose(Vertex):
    """
    A position on the table.

    The pose will be mirrored according to the Camp color by default (i.e., if `mirrored` is None).
    In this case, `mirrored` will be set to True after construction.
    If `mirrored` is not `None`, the given parameters do not need further adaptation.

    **Warning:**
        All Poses must be recreated if the Camp color changes, as the mirroring depends on it.

    Attributes:
        x: X position
        y: Y position
        O: Rotation
        mirrored: Whether the pose should be mirrored according to the Camp color (default: None)
    """

    O: float | None = 0.0  # noqa
    mirrored: bool | None = None
    _camp: ClassVar[Camp] = Camp()

    @model_validator(mode="after")
    def validate_parameters(self):
        if self.mirrored is not None:
            return self
        self.y = self._camp.adapt_y(self.y)
        if self.O is not None:
            self.O = self._camp.adapt_angle(self.O)
        self.mirrored = True
        return self


class Speed(BaseModel):
    """
    A speed value.

    Attributes:
        distance: Linear speed
        angle: Angular speed
    """

    distance: float = 0.0
    angle: float = 0.0


class SpeedOrder(BaseModel):
    """
    A speed order to send to the robot.

    Attributes:
        linear_speed_mm_s: Linear speed in mm/s (signed)
        angular_speed_deg_s: Angular speed in deg/s (signed)
        duration_ms: Duration in milliseconds
    """

    linear_speed_mm_s: int = 0
    angular_speed_deg_s: int = 0
    duration_ms: int = 0

    def copy_pb(self, pb_speed_order: PB_SpeedOrder) -> None:
        """
        Copy data into a Protobuf message.

        Arguments:
            pb_speed_order: Protobuf message to fill
        """
        pb_speed_order.linear_speed_mm_s = self.linear_speed_mm_s
        pb_speed_order.angular_speed_deg_s = self.angular_speed_deg_s
        pb_speed_order.duration_ms = self.duration_ms


class PathPose(Pose):
    """
    Class representing a position in a path.

    Attributes:
        x: X coordinate
        y: Y coordinate
        O: 0-orientation
        mirrored: Whether the pose should be mirrored according to the Camp color (default: None)
        max_speed_linear: max linear speed in percentage of the robot max linear speed
        max_speed_angular: max angular speed in percentage of the robot max angular speed
        motion_direction: motion direction mode (bidirectional, forward_only, or backward_only)
        bypass_anti_blocking: send pose_reached if robot is blocked
        timeout_ms: max time is milliseconds to reach the pose, the robot stops if timeout is reached, 0 for no timeout
        bypass_final_orientation: do not set orientation pose order
        is_intermediate: whether this pose is an intermediate pose in a path
        stop_before_distance: distance to stop before reaching the pose
    """

    max_speed_linear: int = 66
    max_speed_angular: int = 66
    motion_direction: MotionDirection = MotionDirection.BIDIRECTIONAL
    bypass_anti_blocking: bool = False
    timeout_ms: int = 0
    bypass_final_orientation: bool = False
    is_intermediate: bool = False
    stop_before_distance: float = 0.0

    @property
    def pose(self) -> Pose:
        return Pose(**self.model_dump())

    def copy_pb(self, pb_path_pose: PB_PathPose) -> None:
        """
        Copy data in a Protobuf message.

        Arguments:
            pb_path_pose: Protobuf message to fill
        """
        pb_path_pose.pose.x = round(self.x)
        pb_path_pose.pose.y = round(self.y)
        pb_path_pose.pose.O = round(self.O) if self.O is not None else 0
        pb_path_pose.max_speed_ratio_linear = self.max_speed_linear
        pb_path_pose.max_speed_ratio_angular = self.max_speed_angular
        pb_path_pose.motion_direction = int(self.motion_direction.value)  # ty: ignore[invalid-assignment]
        pb_path_pose.bypass_anti_blocking = self.bypass_anti_blocking
        pb_path_pose.timeout_ms = self.timeout_ms
        pb_path_pose.bypass_final_orientation = self.bypass_final_orientation
        pb_path_pose.is_intermediate = self.is_intermediate

    def to_shared(self, shared_pose_order: SharedPoseOrder | None) -> None:
        """
        Copy data in a Protobuf message.

        Arguments:
            shared_pose_order: Protobuf message to fill
        """
        if shared_pose_order is None:
            return
        shared_pose_order.x = round(self.x)
        shared_pose_order.y = round(self.y)
        shared_pose_order.angle = round(self.O) if self.O is not None else 0
        shared_pose_order.max_speed_linear = self.max_speed_linear
        shared_pose_order.max_speed_angular = self.max_speed_angular
        shared_pose_order.motion_direction = self.motion_direction
        shared_pose_order.bypass_anti_blocking = self.bypass_anti_blocking
        shared_pose_order.bypass_final_orientation = self.bypass_final_orientation
        shared_pose_order.timeout_ms = self.timeout_ms
        shared_pose_order.is_intermediate = self.is_intermediate
        shared_pose_order.stop_before_distance = self.stop_before_distance

    @classmethod
    def from_shared(cls, shared_pose: SharedPose | SharedPoseOrder) -> "PathPose":
        """
        Create a PathPose from a SharedPoseOrder.

        Arguments:
            shared_pose: SharedPoseOrder to convert

        Returns:
            A PathPose instance with the data from the SharedPoseOrder.
        """
        path_pose = cls(
            x=shared_pose.x,
            y=shared_pose.y,
            O=shared_pose.angle,  # noqa
            mirrored=True,
        )
        if isinstance(shared_pose, SharedPoseOrder):
            path_pose.max_speed_linear = shared_pose.max_speed_linear
            path_pose.max_speed_angular = shared_pose.max_speed_angular
            path_pose.motion_direction = shared_pose.motion_direction
            path_pose.bypass_anti_blocking = shared_pose.bypass_anti_blocking
            path_pose.timeout_ms = shared_pose.timeout_ms
            path_pose.bypass_final_orientation = shared_pose.bypass_final_orientation
            path_pose.is_intermediate = shared_pose.is_intermediate
            path_pose.stop_before_distance = shared_pose.stop_before_distance

        return path_pose


class DynObstacleRect(BaseModel):
    """
    A dynamic rectangle obstacle created by the robot.

    Attributes:
        x: X coordinate of the obstacle center
        y: Y coordinate of the obstacle center
        angle: Orientation of the obstacle
        length_x: length along X axis
        length_y: length along Y axis
        bb: bounding box
    """

    x: float
    y: float
    angle: float
    length_x: float
    length_y: float
    bb: list[Vertex] = []

    def contains(self, point: Vertex) -> bool:
        half_length_x = self.length_x / 2
        half_length_y = self.length_y / 2

        return (self.x - half_length_x <= point.x <= self.x + half_length_x) and (
            self.y - half_length_y <= point.y <= self.y + half_length_y
        )

    def create_bounding_box(self, bb_radius: float, nb_vertices: int = 4):
        half_length_x = self.length_x / 2
        half_length_y = self.length_y / 2

        self.bb = [
            Vertex(x=self.x - half_length_x - bb_radius, y=self.y + half_length_y + bb_radius),
            Vertex(x=self.x + half_length_x + bb_radius, y=self.y + half_length_y + bb_radius),
            Vertex(x=self.x + half_length_x + bb_radius, y=self.y - half_length_y - bb_radius),
            Vertex(x=self.x - half_length_x - bb_radius, y=self.y - half_length_y - bb_radius),
        ]

    def __hash__(self):
        """
        Hash function to allow this class to be used as a key in a dict.
        """
        return hash((type(self), self.x, self.y, self.angle))


class DynRoundObstacle(BaseModel):
    """
    A dynamic round obstacle created by the robot.

    Attributes:
        x: Center X position
        y: Center Y position
        radius: Radius of the obstacle
        bb: bounding box
    """

    x: float
    y: float
    radius: float
    bb: list[Vertex] = []

    def contains(self, point: Vertex) -> bool:
        return (point.x - self.x) * (point.x - self.x) + (point.y - self.y) * (point.y - self.y) <= self.radius**2

    def create_bounding_box(self, bb_radius, nb_vertices):
        self.bb = [
            Vertex(
                x=self.x + bb_radius * math.cos(tmp := (i * 2 * math.pi) / nb_vertices),
                y=self.y + bb_radius * math.sin(tmp),
            )
            for i in reversed(range(nb_vertices))
        ]

    def __hash__(self):
        """
        Hash function to allow this class to be used as a key in a dict.
        """
        return hash((type(self), self.x, self.y, self.radius, tuple(self.bb)))


DynObstacle = DynRoundObstacle | DynObstacleRect
DynObstacleList = list[DynObstacle]


class RobotState(BaseModel):
    """
    This contains information about robot state,
    like mode, cycle, positions, speed, path and obstacles.
    It is given by the firmware through the serial port.

    Attributes:
        pose_order: Position to reach
        cycle: Current cycle
        speed_current: Current speed
        speed_order: Speed order
        path: Computed path
    """

    pose_current: Annotated[Pose, Field(default_factory=Pose)]
    pose_order: Annotated[Pose, Field(default_factory=Pose)]
    cycle: int = 0
    speed_current: Speed = Speed()
    speed_order: Speed = Speed()


class Obstacle(BaseModel):
    """
    Contains the properties of an obstacle added on the table.

    Attributes:
        x: X position
        y: Y position
        rotation: Rotation
        length: Length
        width: Width
        height: Height
        bb: bounding box
    """

    x: int = 0
    y: int = 1000
    rotation: int = 0
    length: int = 200
    width: int = 200
    height: int = 600


ObstacleList = list[Obstacle]


class CameraExtrinsicParameters(BaseModel):
    """Model representing camera extrinsic properties"""

    x: float
    y: float
    z: float
    roll: float = 0.0
    pitch: float = 0.0
    yaw: float = 0.0

    @property
    def tvec(self) -> ArrayLike:
        return np.array([self.x, self.y, self.z])

    @property
    def rvec(self) -> ArrayLike:
        return np.array([self.roll, self.pitch, self.yaw])


class PowerRailsStatus(BaseModel):
    """
    Model representing the status of power rails.

    Attributes:
        p3V3_pgood: 3.3V power good status (True = OK, False = fault)
        p5V0_pgood: 5.0V power good status (True = OK, False = fault)
        p7V5_pgood: 7.5V power good status (True = OK, False = fault)
        pxVx_pgood: Variable voltage power good status (True = OK, False = fault)
    """

    p3V3_pgood: bool = False
    p5V0_pgood: bool = False
    p7V5_pgood: bool = False
    pxVx_pgood: bool = False


class EmergencyStopStatus(BaseModel):
    """
    Model representing the emergency stop button status.

    Attributes:
        emergency_stop_engaged: Emergency stop button status (True = engaged, False = released)
    """

    emergency_stop_engaged: bool = False


class PowerSourceStatus(BaseModel):
    """
    Model representing the power source validity status.

    Attributes:
        battery_valid: Battery validity status (True = connected, False = disconnected)
        dc_supply_valid: DC supply validity status (True = connected, False = disconnected)
    """

    battery_valid: bool = False
    dc_supply_valid: bool = False


class RailMeasure(BaseModel):
    """
    Model representing the voltage and current measured on a power rail.

    Attributes:
        voltage_mv: Rail voltage in millivolts
        current_ma: Rail current in milliamps
    """

    voltage_mv: int = 0
    current_ma: int = 0


class PowerRailsMeasures(BaseModel):
    """
    Model representing the measures of power rails.

    Attributes:
        p3V3: 3.3V rail measure
        p5V0: 5.0V rail measure
        p7V5: 7.5V rail measure
        pxVx: Variable voltage rail measure
        p12V0: 12.0V rail measure
    """

    p3V3: RailMeasure = RailMeasure()
    p5V0: RailMeasure = RailMeasure()
    p7V5: RailMeasure = RailMeasure()
    pxVx: RailMeasure = RailMeasure()
    p12V0: RailMeasure = RailMeasure()
