from typing import TYPE_CHECKING

from cogip.models.actuators import (
    PositionalActuatorCommand,
    PositionalActuatorEnum,
)
from . import logger

if TYPE_CHECKING:
    from cogip.tools.planner.planner import Planner


async def actuators_init(planner: "Planner"):
    """
    Send actuators initialization command to the firmware.
    """
    pass


# Positional Motors
async def positional_motor_command(
    planner: "Planner",
    motor: PositionalActuatorEnum,
    command: int,
    speed: int = 100,
    timeout: int = 2000,
) -> float:
    logger.info(f"actuators: Sending positional motor command: {motor.name}={command} speed={speed} timeout={timeout}")
    await planner.sio_ns.emit(
        "actuator_command",
        PositionalActuatorCommand(
            id=motor,
            command=command,
            speed=speed,
            timeout=timeout,
        ).model_dump(),
    )
    return 0
