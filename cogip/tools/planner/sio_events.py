import asyncio
from typing import TYPE_CHECKING, Any

import polling2
import socketio
from pydantic import TypeAdapter, ValidationError

from cogip.models.actuators import ActuatorState
from cogip.models.artifacts import FixedObstacleID
from . import logger
from .gpio import MockInputLine
from .menu import (
    cameras_menu,
    menu,
    ninja_actuators_menu,
    pami_actuators_menu,
    robot_actuators_multi_menu,
    robot_back_actuators_menu,
    robot_front_actuators_menu,
    wizard_test_menu,
)

if TYPE_CHECKING:
    from .planner import Planner


class SioEvents(socketio.AsyncClientNamespace):
    """
    Handle all SocketIO events received by Planner.
    """

    def __init__(self, planner: "Planner"):
        super().__init__("/planner")
        self.planner = planner

    async def on_connect(self):
        """
        On connection to cogip-server.
        """
        await asyncio.to_thread(
            polling2.poll,
            lambda: self.client.connected is True,
            step=0.2,
            poll_forever=True,
        )
        logger.info("Connected to cogip-server")
        await self.emit("connected", self.planner.virtual)
        await self.emit("register_menu", {"name": "planner", "menu": menu.model_dump()})
        await self.emit("register_menu", {"name": "wizard", "menu": wizard_test_menu.model_dump()})
        if self.planner.robot_id == 1:
            await self.emit(
                "register_menu",
                {"name": "front_actuators", "menu": robot_front_actuators_menu.model_dump()},
            )
            await self.emit(
                "register_menu",
                {"name": "back_actuators", "menu": robot_back_actuators_menu.model_dump()},
            )
            await self.emit(
                "register_menu", {"name": "actuators_multi", "menu": robot_actuators_multi_menu.model_dump()}
            )
        elif self.planner.robot_id == 2:
            await self.emit("register_menu", {"name": "actuators", "menu": ninja_actuators_menu.model_dump()})

        else:
            await self.emit("register_menu", {"name": "actuators", "menu": pami_actuators_menu.model_dump()})
        await self.emit("register_menu", {"name": "cameras", "menu": cameras_menu.model_dump()})

    async def on_disconnect(self):
        """
        On disconnection from cogip-server.
        """
        await self.planner.stop()
        logger.info("Disconnected from cogip-server")

    async def on_connect_error(self, data: dict[str, Any]):
        """
        On connection error, check if a Planner is already connected and exit,
        or retry connection.
        """
        if (
            data
            and isinstance(data, dict)
            and (message := data.get("message"))
            and message == "A planner is already connected"
        ):
            logger.error(f"Connection to cogip-server failed: {message}")
            self.planner.retry_connection = False
            return
        else:
            logger.error(f"Connection to cogip-server failed: {data = }")

    async def on_copilot_connected(self):
        """
        Copilot connected, start planner.
        """
        logger.info("[SIO] Copilot connected.")
        await self.planner.start()

    async def on_copilot_disconnected(self):
        """
        Copilot disconnected, stop planner.
        """
        logger.info("[SIO] Copilot disconnected.")
        await self.planner.stop()

    def on_starter_changed(self, pushed: bool):
        """
        Signal received from the Monitor when the starter state changes in emulation mode.
        """
        logger.info(f"[SIO] Starter changed: {pushed}")
        if not self.planner.virtual or not isinstance(self.planner.starter, MockInputLine):
            return
        self.planner.starter.set_pressed(pushed)

    async def on_reset(self):
        """
        Callback on reset message from copilot.
        """
        logger.info("[SIO] Reset.")
        await self.planner.reset()

    async def on_soft_reset(self):
        """
        Callback on reset message from copilot.
        """
        logger.info("[SIO] Soft reset.")
        await self.planner.soft_reset()

    async def on_pose_reached(self):
        """
        Callback on pose reached message.
        """
        logger.info("[SIO] Pose reached.")
        asyncio.create_task(self.planner.set_pose_reached())

    async def on_intermediate_pose_reached(self):
        """
        Callback on intermediate pose reached message.
        """
        logger.info("[SIO] Intermediate pose reached.")
        asyncio.create_task(self.planner.set_intermediate_pose_reached())

    async def on_blocked(self):
        """
        Callback on blocked message.
        """
        logger.info("[SIO] Blocked.")
        asyncio.create_task(self.planner.blocked())

    async def on_command(self, cmd: str, *args):
        """
        Callback on command message from dashboard.
        """
        logger.info(f"[SIO] Command: {cmd}")
        await self.planner.command(cmd, *args)

    async def on_config_updated(self, config: dict[str, Any]):
        """
        Callback on config update from dashboard.
        """
        self.planner.update_config(config)

    async def on_scservo_updated(self, scservo: dict[str, Any]):
        """
        Callback on scservo update from dashboard.
        """
        await self.planner.update_scservo(scservo)

    async def on_wizard(self, message: dict[str, Any]):
        """
        Callback on wizard message.
        """
        await self.planner.wizard_response(message)

    async def on_game_end(self):
        """
        Callback on game end message.
        """
        logger.info("[SIO] Game ended.")
        await self.planner.game_end()

    async def on_actuator_state(self, actuator_state: dict[str, Any]):
        """
        Callback on actuator_state message.
        """
        try:
            state = TypeAdapter(ActuatorState).validate_python(actuator_state)
        except ValidationError as exc:
            logger.warning(f"Failed to decode ActuatorState: {exc}")
            return

        await self.planner.update_actuator_state(state)

    async def on_crates_from_granary_available(self, value: bool):
        """
        Callback on crates_from_granary_available message.
        """
        logger.info(f"[SIO] Crates from granary available: {value}")
        self.planner.context.crates_from_granary_available = value
        if not value:
            self.planner.context.fixed_obstacles[FixedObstacleID.CratesFromGranary].enabled = False
