import asyncio
import re
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING, Any

from cogip.models import Camp
from cogip.tools.planner.avoidance.avoidance import AvoidanceStrategy
from cogip.tools.planner.start_positions import StartPositionEnum
from cogip.tools.planner.table import TableEnum
from cogip.utils.asyncloop import AsyncLoop
from . import logger
from .actions import StrategyEnum, get_strategy_class, get_strategy_name

if TYPE_CHECKING:
    from cogip.tools.planner.planner import Planner


class GameWizard:
    def __init__(self, planner: "Planner"):
        self.planner = planner
        self.step = 0
        self.game_strategy = self.planner.shared_properties.strategy
        self.waiting_start_since: datetime | None = None
        self.waiting_starter_pressed_loop = AsyncLoop(
            "Waiting starter pressed thread",
            0.1,
            self.check_starter_pressed,
            logger=True,
        )
        self.waiting_calibration_loop = AsyncLoop(
            "Waiting calibration thread",
            0.1,
            self.check_calibration,
            logger=True,
        )
        self.waiting_start_loop = AsyncLoop(
            "Waiting start thread",
            0.1,
            self.check_start,
            logger=True,
        )

        self.steps = [
            (self.request_table, self.response_table),
            (self.request_camp, self.response_camp),
            (self.request_start_pose, self.response_start_pose),
            (self.request_avoidance, self.response_avoidance),
            (self.request_strategy, self.response_strategy),
            (self.request_starter_for_calibration, self.response_starter_for_calibration),
            (self.request_wait_for_calibration, self.response_wait_for_calibration),
            (self.request_starter_for_game, self.response_starter_for_game),
            (self.request_wait_for_game, self.response_wait_for_game),
        ]

    async def start(self):
        self.step = 0
        self.game_strategy = self.planner.shared_properties.strategy
        await self.waiting_starter_pressed_loop.stop()
        await self.waiting_calibration_loop.stop()
        await self.waiting_start_loop.stop()
        await self.planner.sio_ns.emit("game_reset")
        await self.next()

    async def next(self):
        self.step += 1
        if self.step <= len(self.steps):
            step_request, _ = self.steps[self.step - 1]
            await step_request()

    async def response(self, message: dict[str, Any]):
        _, step_response = self.steps[self.step - 1]
        await step_response(message)
        await self.next()

    async def request_table(self):
        message = {
            "name": "Game Wizard: Choose Table",
            "type": "choice_str",
            "choices": [e.name for e in TableEnum],
            "value": TableEnum(self.planner.shared_properties.table).name,
        }
        await self.planner.sio_ns.emit("wizard", message)

    async def response_table(self, message: dict[str, Any]):
        value = message["value"]
        new_table = TableEnum[value]
        self.planner.shared_properties.table = new_table.val
        await self.planner.soft_reset()
        await self.planner.sio_ns.emit("pami_table", value)

    async def request_camp(self):
        message = {
            "name": "Game Wizard: Choose Camp",
            "type": "camp",
            "value": self.planner.camp.color.name,
        }
        await self.planner.sio_ns.emit("wizard", message)

    async def response_camp(self, message: dict[str, Any]):
        value = message["value"]
        self.planner.camp.color = Camp.Colors[value]
        await self.planner.soft_reset()
        await self.planner.sio_ns.emit("pami_camp", value)

    async def request_start_pose(self):
        message = {
            "name": "Game Wizard: Choose Start Position",
            "type": "choice_str",
            "choices": [p.name for p in StartPositionEnum if self.planner.start_positions.is_valid(p)],
            "value": StartPositionEnum(self.planner.shared_properties.start_position).name,
        }
        await self.planner.sio_ns.emit("wizard", message)

    async def response_start_pose(self, message: dict[str, Any]):
        value = message["value"]
        start_position = StartPositionEnum[value]
        self.planner.shared_properties.start_position = start_position.val
        await self.planner.set_pose_start(self.planner.start_positions.get())
        await self.planner.sio_ns.emit("pami_start_pose")

    async def request_avoidance(self):
        message = {
            "name": "Game Wizard: Choose Avoidance",
            "type": "choice_str",
            "choices": [e.name for e in AvoidanceStrategy],
            "value": AvoidanceStrategy.AvoidanceCpp.name,
        }
        await self.planner.sio_ns.emit("wizard", message)

    async def response_avoidance(self, message: dict[str, Any]):
        value = message["value"]
        new_avoidance_strategy = AvoidanceStrategy[value]
        self.planner.shared_properties.avoidance_strategy = new_avoidance_strategy.val

    async def request_strategy(self):
        choices: list[tuple[str, str, str]] = []  # list of (value, category, name). Name can be used for display.
        for strategy in StrategyEnum:  # ty: ignore[not-iterable]
            split = re.findall(r"[A-Z][a-z]*|[a-z]+|[0-9]+", strategy.name)
            choices.append((strategy.name, split[0], " ".join(split)))
        message = {
            "name": "Game Wizard: Choose Strategy",
            "type": "choice_str",
            "choices": choices,
            "value": get_strategy_name(self.planner.shared_properties.strategy),
        }
        await self.planner.sio_ns.emit("wizard", message)

    async def response_strategy(self, message: dict[str, Any]):
        self.game_strategy = StrategyEnum[message["value"]].val  # ty: ignore[not-subscriptable]
        self.planner.shared_properties.strategy = StrategyEnum.TestAlignTopCorner.val  # ty: ignore[missing-attribute]
        await self.planner.soft_reset()
        await self.planner.sio_ns.emit("pami_strategy")

    async def request_starter_for_calibration(self):
        logger.info("Wizard: Requesting starter for calibration.")
        if getattr(self.planner.starter, "is_pressed"):
            self.waiting_calibration_loop.start()
            await self.next()
            return

        message = {
            "name": "Game Wizard: Calibration - Starter Check",
            "type": "message",
            "value": "Please insert starter in Robot",
        }
        await self.planner.sio_ns.emit("wizard", message)

        self.waiting_starter_pressed_loop.exit = False
        self.waiting_starter_pressed_loop.start()

    async def response_starter_for_calibration(self, message: dict[str, Any]):
        logger.info("Wizard: Response starter for calibration.")
        if not getattr(self.planner.starter, "is_pressed"):
            self.step -= 1

    async def request_wait_for_calibration(self):
        logger.info("Wizard: Requesting wait for calibration.")

        self.waiting_calibration_loop.start()

        await self.planner.sio_ns.emit("close_wizard")
        message = {
            "name": "Game Wizard: Calibration - Waiting Start",
            "type": "message",
            "value": "Remove starter to start calibration",
        }
        await self.planner.sio_ns.emit("wizard", message)

    async def response_wait_for_calibration(self, message: dict[str, Any]):
        logger.info("Wizard: Response wait for calibration.")
        self.step -= 1

    async def request_starter_for_game(self):
        logger.info("Wizard: Requesting starter for game start.")
        await self.planner.sio_ns.emit("close_wizard")

        if getattr(self.planner.starter, "is_pressed"):
            self.waiting_start_loop.start()
            await self.next()
            return

        message = {
            "name": "Game Wizard: Game - Starter Check",
            "type": "message",
            "value": "Install PAMIs, then insert starter in Robot",
        }
        await self.planner.sio_ns.emit("wizard", message)

        self.waiting_starter_pressed_loop.exit = False
        self.waiting_starter_pressed_loop.start()

    async def response_starter_for_game(self, message: dict[str, Any]):
        logger.info("Wizard: Response starter for game.")
        if not getattr(self.planner.starter, "is_pressed"):
            self.step -= 1

    async def request_wait_for_game(self):
        logger.info("Wizard: Requesting wait for game.")
        await self.planner.sio_ns.emit("close_wizard")
        await self.planner.sio_ns.emit("pami_reset")
        self.waiting_start_since = datetime.now(UTC)

        message = {
            "name": "Game Wizard: Waiting Start",
            "type": "message",
            "value": "Remove starter to start the game",
        }
        await self.planner.sio_ns.emit("wizard", message)
        self.waiting_start_loop.start()

    async def response_wait_for_game(self, message: dict[str, Any]):
        logger.info("Wizard: Response wait for game.")
        self.step -= 1

    async def check_starter_pressed(self):
        if not getattr(self.planner.starter, "is_pressed"):
            return

        self.waiting_starter_pressed_loop.exit = True
        await self.waiting_starter_pressed_loop.stop()
        await self.next()

    async def check_calibration(self):
        if getattr(self.planner.starter, "is_pressed"):
            # Loop if start is not pressed
            return

        # if starter is pressed:
        #   - exit current loop
        #   - start the alignment strategy
        #   - go to next step
        self.waiting_calibration_loop.exit = True
        await self.waiting_calibration_loop.stop()
        await self.planner.sio_ns.emit("close_wizard")
        # Make sure no actions are executed during/after calibration by setting the countdown start timestamp
        # far enough in the past (now - game_duration - a margin 100 seconds), so the countdown will always be negative.
        self.planner.countdown_start_timestamp = datetime.now(UTC) - timedelta(
            seconds=self.planner.game_context.game_duration + 100
        )
        self.planner.game_context.last_countdown = self.planner.game_context.countdown = -100
        self.planner.playing = True
        asyncio.create_task(self.planner.set_pose_reached())
        await self.next()

    async def check_start(self):
        if getattr(self.planner.starter, "is_pressed"):
            return

        polling_timestamp = datetime.now(UTC)
        callback_timestamp = self.planner.get_starter_release_timestamp_since(self.waiting_start_since)
        start_timestamp = callback_timestamp or polling_timestamp
        timestamp_source = "callback" if callback_timestamp else "polling"
        logger.info(
            f"Wizard: game start timestamp source={timestamp_source} value={start_timestamp.isoformat()}"
            f" waiting_since={self.waiting_start_since.isoformat() if self.waiting_start_since else None}"
        )
        self.waiting_start_since = None

        self.waiting_start_loop.exit = True
        await self.waiting_start_loop.stop()
        await self.planner.sio_ns.emit("close_wizard")
        self.planner.game_context.reset()
        self.planner.playing = False
        self.planner.shared_properties.strategy = self.game_strategy
        self.planner.strategy = get_strategy_class(self.game_strategy)(self.planner)
        await self.planner.sio_ns.emit("game_start")
        await self.planner.sio_ns.emit("pami_play", start_timestamp.isoformat())
        await self.planner.cmd_play(start_timestamp.isoformat())
