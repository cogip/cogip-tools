import sys
from typing import Annotated

import typer

from cogip.scservo_sdk import COMM_SUCCESS, MAX_ID
from . import logger
from .common import init_servo

SCSCL_ID = 5  # EEPROM address of the servo ID


def cmd_set_id(
    ctx: typer.Context,
    old_id: Annotated[int, typer.Argument(min=0, max=MAX_ID, help="Current ID of the servo.")],
    new_id: Annotated[int, typer.Argument(min=0, max=MAX_ID, help="New ID of the servo.")],
):
    """Change the ID of a servo, stored in its EEPROM."""
    ctx_dict = ctx.ensure_object(dict)
    port_handler, packet_handler = init_servo(ctx_dict.get("port"), ctx_dict.get("baud_rate"))

    _, result, _ = packet_handler.ping(old_id)
    if result != COMM_SUCCESS:
        logger.error(f"[ID:{old_id:03d}] {packet_handler.getTxRxResult(result)}")
        sys.exit(1)

    _, result, _ = packet_handler.ping(new_id)
    if old_id != new_id and result == COMM_SUCCESS:
        logger.error(f"[ID:{new_id:03d}] already used by another servo")
        sys.exit(1)

    # The EEPROM must be unlocked to be written, and locked again to keep the ID on power off
    packet_handler.unLockEprom(old_id)
    result, error = packet_handler.write1ByteTxRx(old_id, SCSCL_ID, new_id)
    if result != COMM_SUCCESS:
        logger.error(packet_handler.getTxRxResult(result))
        sys.exit(1)
    packet_handler.LockEprom(new_id)

    _, result, _ = packet_handler.ping(new_id)
    if result != COMM_SUCCESS:
        logger.error(f"[ID:{new_id:03d}] no answer after the change")
        sys.exit(1)

    logger.info(f"ID changed: {old_id} -> {new_id}")
    port_handler.closePort()
