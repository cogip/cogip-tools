#!/usr/bin/env python3
import asyncio
import logging
from pathlib import Path
from typing import Annotated, Optional, cast

import typer
from watchfiles import PythonFilter, run_process

from . import logger
from .actions import StrategyEnum
from .avoidance.avoidance import AvoidanceStrategy
from .planner import Planner
from .properties import properties_schema
from .start_positions import StartPositionEnum
from .table import TableEnum


def changes_callback(changes):
    logger.info(f"Changes detected: {changes}")


def run(*args, **kwargs) -> None:
    planner = Planner(*args, **kwargs)
    asyncio.run(planner.connect())


properties = properties_schema["properties"]

robot_width_minimum = cast(int, properties["robot_width"]["minimum"])
robot_width_maximum = cast(int, properties["robot_width"]["maximum"])
robot_width_default = cast(int, properties["robot_width"]["default"])
robot_width_description = cast(str, properties["robot_width"]["description"])
robot_length_minimum = cast(int, properties["robot_length"]["minimum"])
robot_length_maximum = cast(int, properties["robot_length"]["maximum"])
robot_length_default = cast(int, properties["robot_length"]["default"])
robot_length_description = cast(str, properties["robot_length"]["description"])
obstacle_radius_minimum = cast(int, properties["obstacle_radius"]["minimum"])
obstacle_radius_maximum = cast(int, properties["obstacle_radius"]["maximum"])
obstacle_radius_default = cast(int, properties["obstacle_radius"]["default"])
obstacle_radius_description = cast(str, properties["obstacle_radius"]["description"])
obstacle_bb_margin_minimum = cast(float, properties["obstacle_bb_margin"]["minimum"])
obstacle_bb_margin_maximum = cast(float, properties["obstacle_bb_margin"]["maximum"])
obstacle_bb_margin_default = cast(float, properties["obstacle_bb_margin"]["default"])
obstacle_bb_margin_description = cast(str, properties["obstacle_bb_margin"]["description"])
obstacle_bb_vertices_minimum = cast(int, properties["obstacle_bb_vertices"]["minimum"])
obstacle_bb_vertices_maximum = cast(int, properties["obstacle_bb_vertices"]["maximum"])
obstacle_bb_vertices_default = cast(int, properties["obstacle_bb_vertices"]["default"])
obstacle_bb_vertices_description = cast(str, properties["obstacle_bb_vertices"]["description"])
table_margin_minimum = cast(int, properties["table_margin"]["minimum"])
table_margin_maximum = cast(int, properties["table_margin"]["maximum"])
table_margin_default = cast(int, properties["table_margin"]["default"])
table_margin_description = cast(str, properties["table_margin"]["description"])
obstacle_updater_interval_minimum = cast(float, properties["obstacle_updater_interval"]["minimum"])
obstacle_updater_interval_maximum = cast(float, properties["obstacle_updater_interval"]["maximum"])
obstacle_updater_interval_default = cast(float, properties["obstacle_updater_interval"]["default"])
obstacle_updater_interval_description = cast(str, properties["obstacle_updater_interval"]["description"])
path_refresh_interval_minimum = cast(float, properties["path_refresh_interval"]["minimum"])
path_refresh_interval_maximum = cast(float, properties["path_refresh_interval"]["maximum"])
path_refresh_interval_default = cast(float, properties["path_refresh_interval"]["default"])
path_refresh_interval_description = cast(str, properties["path_refresh_interval"]["description"])
bypass_detector_default = cast(bool, properties["bypass_detector"]["default"])
bypass_detector_description = cast(str, properties["bypass_detector"]["description"])
disable_fixed_obstacles_default = cast(bool, properties["disable_fixed_obstacles"]["default"])
disable_fixed_obstacles_description = cast(str, properties["disable_fixed_obstacles"]["description"])
goap_depth_minimum = cast(int, properties["goap_depth"]["minimum"])
goap_depth_maximum = cast(int, properties["goap_depth"]["maximum"])
goap_depth_default = cast(int, properties["goap_depth"]["default"])
goap_depth_description = cast(str, properties["goap_depth"]["description"])


def main_opt(
    id: Annotated[
        int,
        typer.Option(
            "-i",
            "--id",
            ge=1,
            le=9,
            help="Robot ID.",
            envvar=["ROBOT_ID"],
        ),
    ],
    server_url: Annotated[
        Optional[str],  # noqa
        typer.Option(
            help="Socket.IO Server URL",
            envvar="COGIP_SOCKETIO_SERVER_URL",
        ),
    ] = None,
    robot_width: Annotated[
        int,
        typer.Option(
            ge=robot_width_minimum,
            le=robot_width_maximum,
            help=robot_width_description,
            envvar="PLANNER_ROBOT_WIDTH",
        ),
    ] = robot_width_default,
    robot_length: Annotated[
        int,
        typer.Option(
            ge=robot_length_minimum,
            le=robot_length_maximum,
            help=robot_length_description,
            envvar="PLANNER_ROBOT_LENGTH",
        ),
    ] = robot_length_default,
    obstacle_radius: Annotated[
        int,
        typer.Option(
            ge=obstacle_radius_minimum,
            le=obstacle_radius_maximum,
            help=obstacle_radius_description,
            envvar="PLANNER_OBSTACLE_RADIUS",
        ),
    ] = obstacle_radius_default,
    obstacle_bb_margin: Annotated[
        float,
        typer.Option(
            ge=obstacle_bb_margin_minimum,
            le=obstacle_bb_margin_maximum,
            help=obstacle_bb_margin_description,
            envvar="PLANNER_OBSTACLE_BB_MARGIN",
        ),
    ] = obstacle_bb_margin_default,
    obstacle_bb_vertices: Annotated[
        int,
        typer.Option(
            ge=obstacle_bb_vertices_minimum,
            le=obstacle_bb_vertices_maximum,
            help=obstacle_bb_vertices_description,
            envvar="PLANNER_OBSTACLE_BB_VERTICES",
        ),
    ] = obstacle_bb_vertices_default,
    table_margin: Annotated[
        int,
        typer.Option(
            ge=table_margin_minimum,
            le=table_margin_maximum,
            help=table_margin_description,
            envvar="PLANNER_TABLE_MARGIN",
        ),
    ] = table_margin_default,
    obstacle_updater_interval: Annotated[
        float,
        typer.Option(
            ge=obstacle_updater_interval_minimum,
            le=obstacle_updater_interval_maximum,
            help=obstacle_updater_interval_description,
            envvar="PLANNER_OBSTACLE_UPDATER_INTERVAL",
        ),
    ] = obstacle_updater_interval_default,
    path_refresh_interval: Annotated[
        float,
        typer.Option(
            ge=path_refresh_interval_minimum,
            le=path_refresh_interval_maximum,
            help=path_refresh_interval_description,
            envvar="PLANNER_PATH_REFRESH_INTERVAL",
        ),
    ] = path_refresh_interval_default,
    starter_pin: Annotated[
        Optional[int],  # noqa
        typer.Option(
            help="GPIO pin connected to the starter",
            envvar="PLANNER_STARTER_PIN",
        ),
    ] = None,
    led_red_pin: Annotated[
        Optional[int],  # noqa
        typer.Option(
            "-lr",
            "--led-red-pin",
            help="GPIO pin connected to the red LED",
            envvar="PLANNER_LED_RED_PIN",
        ),
    ] = None,
    led_green_pin: Annotated[
        Optional[int],  # noqa
        typer.Option(
            "-lg",
            "--led-green-pin",
            help="GPIO pin connected to the green LED",
            envvar="PLANNER_LED_GREEN_PIN",
        ),
    ] = None,
    led_blue_pin: Annotated[
        Optional[int],  # noqa
        typer.Option(
            "-lb",
            "--led-blue-pin",
            help="GPIO pin connected to the blue LED",
            envvar="PLANNER_LED_BLUE_PIN",
        ),
    ] = None,
    flag_motor_pin: Annotated[
        Optional[int],  # noqa
        typer.Option(
            "-fm",
            "--flag-motor-pin",
            help="GPIO pin connected to flag motor",
            envvar="PLANNER_FLAG_MOTOR_PIN",
        ),
    ] = None,
    oled_bus: Annotated[
        Optional[int],  # noqa
        typer.Option(
            "-op",
            "--oled-bus",
            help="PAMI OLED display i2c bus (integer, ex: 3)",
            envvar="PLANNER_OLED_BUS",
        ),
    ] = None,
    oled_address: Annotated[
        Optional[int],  # noqa
        typer.Option(
            "-oa",
            "--oled-address",
            parser=lambda value: int(value, 16),
            help="PAMI OLED display i2c address (hex, ex: 0x3C)",
            envvar="PLANNER_OLED_ADDRESS",
        ),
    ] = None,
    bypass_detector: Annotated[
        bool,
        typer.Option(
            "-bd",
            "--bypass-detector",
            help=bypass_detector_description,
            envvar=["PLANNER_BYPASS_DETECTOR"],
        ),
    ] = bypass_detector_default,
    scservos_port: Annotated[
        Path | None,
        typer.Option(
            "-sp",
            "--scservos-port",
            help="SC Servos serial port.",
            envvar="PLANNER_SCSERVOS_PORT",
        ),
    ] = None,
    scservos_baud_rate: Annotated[
        int,
        typer.Option(
            "-sb",
            "--scservos-baud-rate",
            help="SC Servos baud rate (usually 921600 or 1000000).",
            envvar="PLANNER_SCSERVOS_BAUD_RATE",
        ),
    ] = 921600,
    disable_fixed_obstacles: Annotated[
        bool,
        typer.Option(
            "-df",
            "--disable-fixed-obstacles",
            help=disable_fixed_obstacles_description,
            envvar=["PLANNER_DISABLE_FIXED_OBSTACLES"],
        ),
    ] = disable_fixed_obstacles_default,
    table: Annotated[
        TableEnum,
        typer.Option(
            "-t",
            "--table",
            help="Default table on startup",
            envvar="PLANNER_TABLE",
        ),
    ] = TableEnum.Game,
    strategy: Annotated[
        StrategyEnum,  # ty: ignore[invalid-type-form]
        typer.Option(
            "-s",
            "--strategy",
            help="Default strategy on startup",
            envvar="PLANNER_STRATEGY",
        ),
    ] = StrategyEnum.TestBackAndForth,  # ty: ignore[missing-attribute]
    start_position: Annotated[
        StartPositionEnum,
        typer.Option(
            "-p",
            "--start-position",
            help="Default start position on startup",
            envvar="PLANNER_START_POSITION",
        ),
    ] = StartPositionEnum.Top,
    avoidance_strategy: Annotated[
        AvoidanceStrategy,
        typer.Option(
            "-a",
            "--avoidance-strategy",
            help="Default avoidance strategy on startup",
            envvar="PLANNER_AVOIDANCE_STRATEGY",
        ),
    ] = AvoidanceStrategy.AvoidanceCpp,
    goap_depth: Annotated[
        int,
        typer.Option(
            "-gd",
            "--goap-depth",
            ge=goap_depth_minimum,
            le=goap_depth_maximum,
            help=goap_depth_description,
            envvar="PLANNER_GOAP_DEPTH",
        ),
    ] = goap_depth_default,
    reload: Annotated[
        bool,
        typer.Option(
            "-r",
            "--reload",
            help="Reload app on source file changes",
            envvar=["COGIP_RELOAD", "PLANNER_RELOAD"],
        ),
    ] = False,
    debug: Annotated[
        bool,
        typer.Option(
            "-d",
            "--debug",
            help="Turn on debug messages",
            envvar=["COGIP_DEBUG", "PLANNER_DEBUG"],
        ),
    ] = False,
):
    if debug:
        logger.setLevel(logging.DEBUG)

    if not server_url:
        server_url = f"http://localhost:809{id}"

    args = (
        id,
        server_url,
        robot_width,
        robot_length,
        obstacle_radius,
        obstacle_bb_margin,
        obstacle_bb_vertices,
        table_margin,
        obstacle_updater_interval,
        path_refresh_interval,
        starter_pin,
        led_red_pin,
        led_green_pin,
        led_blue_pin,
        flag_motor_pin,
        oled_bus,
        oled_address,
        bypass_detector,
        scservos_port,
        scservos_baud_rate,
        disable_fixed_obstacles,
        table,
        strategy,
        start_position,
        avoidance_strategy,
        goap_depth,
        debug,
    )

    if reload:
        watch_dir = Path(__file__).parent.parent.parent
        run_process(
            watch_dir,
            target=run,
            args=args,
            callback=changes_callback,
            watch_filter=PythonFilter(),
            debug=False,
        )
    else:
        run(*args)


def main():
    """
    Launch COGIP Game Planner.

    During installation of cogip-tools, `setuptools` is configured
    to create the `cogip-planner` script using this function as entrypoint.
    """
    typer.run(main_opt)


if __name__ == "__main__":
    main()
