from enum import IntEnum, auto

from .models import Pose


class FixedObstacleID(IntEnum):
    """
    Enum to identify fixed obstacles.
    """

    # Obstacles always available for test actions
    Test1 = auto()
    Test2 = auto()
    Test3 = auto()
    Test4 = auto()
    Test5 = auto()
    Test7 = auto()
    Test8 = auto()
    Test9 = auto()


class FixedObstacle(Pose):
    """
    Model for fixed obstacles.
    """

    id: FixedObstacleID
    length: float
    width: float
    enabled: bool = True
