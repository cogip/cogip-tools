import sys
from typing import Annotated

import typer

from cogip.scservo_sdk import COMM_SUCCESS
from . import logger
from .common import get_servo_context, init_servo


def cmd_read(
    ctx: typer.Context,
    id: Annotated[
        int,
        typer.Argument(
            help="ID of the servo.",
            envvar="SCSERVO_ID",
        ),
    ],
):
    port, baud_rate = get_servo_context(ctx)

    port_handler, packet_handler = init_servo(port, baud_rate)

    logger.info("Set Servo mode")
    result, error = packet_handler.ServoMode(id)
    if result != COMM_SUCCESS:
        logger.error(packet_handler.getTxRxResult(result))
        sys.exit(1)
    if error != 0:
        logger.warning(packet_handler.getRxPacketError(error))

    # Read servo current position
    current_position, current_speed, result, error = packet_handler.ReadPosSpeed(id)
    if result != COMM_SUCCESS:
        logger.error(packet_handler.getTxRxResult(result))
        sys.exit(1)

    logger.info(f"[ID:{id:03d}] Position={current_position} Speed={current_speed}")

    if error != 0:
        logger.warning(packet_handler.getRxPacketError(error))

    # Close port
    port_handler.closePort()
