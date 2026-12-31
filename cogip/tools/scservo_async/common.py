from pathlib import Path

import typer

from cogip.scservo_async_sdk import SCServoDriver


def get_servo_context(ctx: typer.Context) -> tuple[Path, int]:
    ctx_dict = ctx.ensure_object(dict)
    port = ctx_dict.get("port")
    baud_rate = ctx_dict.get("baud_rate")
    if not isinstance(port, Path):
        raise RuntimeError("SCServo serial port is not initialized")
    if not isinstance(baud_rate, int):
        raise RuntimeError("SCServo baud rate is not initialized")
    return port, baud_rate


async def get_driver(port: Path, baud_rate: int) -> SCServoDriver:
    driver = SCServoDriver(str(port), baud_rate)
    await driver.open()
    return driver
