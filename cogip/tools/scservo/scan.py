from typing import Annotated

import typer

from cogip.scservo_sdk import COMM_SUCCESS, MAX_ID
from . import logger
from .common import init_servo


def cmd_scan(
    ctx: typer.Context,
    first: Annotated[int, typer.Option("--first", min=0, max=MAX_ID, help="First ID to ping.")] = 0,
    last: Annotated[int, typer.Option("--last", min=0, max=MAX_ID, help="Last ID to ping.")] = MAX_ID,
):
    """Ping every ID in a range and list the servos that answer."""
    ctx_dict = ctx.ensure_object(dict)
    port_handler, packet_handler = init_servo(ctx_dict.get("port"), ctx_dict.get("baud_rate"))

    found = 0
    for id in range(first, last + 1):
        model_number, result, _ = packet_handler.ping(id)
        if result == COMM_SUCCESS:
            logger.info(f"[ID:{id:03d}] SC Servo model number: {model_number}")
            found += 1

    logger.info(f"{found} servo(s) found")
    port_handler.closePort()
