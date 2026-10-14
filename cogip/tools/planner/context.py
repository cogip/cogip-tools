from cogip.cpp.libraries.shared_memory import SharedProperties
from cogip.models.actuators import (
    BoolSensor,
    BoolSensorEnum,
    PositionalActuator,
    PositionalActuatorEnum,
)
from cogip.models.artifacts import (
    CollectionArea,
    CollectionAreaID,
    FixedObstacle,
    FixedObstacleID,
    Pantry,
    PantryID,
    collection_areas,
    pantries,
)
from cogip.tools.planner.table import TableEnum


class GameContext:
    """
    A class recording the current game context.
    """

    def __init__(self, shared_properties: SharedProperties, initialize: bool = True):
        self.shared_properties = shared_properties
        if initialize:
            self.minimum_score: int = 0
            self.game_duration: int = 100
            self.score = self.minimum_score
            self.front_free = True
            self.back_free = True
            self.cursor_moved = False
            self.crates_from_granary_available = False
            self.front_crates: list[int | None] = [None, None, None, None]
            self.back_crates: list[int | None] = [None, None, None, None]
            self.collection_areas: dict[CollectionAreaID, CollectionArea] = {}
            self.pantries: dict[PantryID, Pantry] = {}
            self.fixed_obstacles: dict[FixedObstacleID, FixedObstacle] = {}
            self.positional_actuator_states: dict[PositionalActuatorEnum, PositionalActuator] = {}
            self.bool_sensor_states: dict[BoolSensorEnum, BoolSensor] = {}
            self.emulated_actuator_states: set[PositionalActuatorEnum] = {}
            self.reset()

    def reset(self):
        """
        Reset the context.
        """
        self.score = self.minimum_score
        self.countdown = self.game_duration
        self.last_countdown = self.game_duration
        self.front_free = True
        self.back_free = True
        self.cursor_moved = False
        self.crates_from_granary_available = False
        self.front_crates = [None, None, None, None]
        self.back_crates = [None, None, None, None]
        self.create_artifacts()
        self.create_ninja_areas()
        self.create_fixed_obstacles()
        self.create_actuators_states()

    def deepcopy(self):
        """
        Return a deep copy of the GameContext instance.
        """
        new_ctx = GameContext(self.shared_properties, initialize=False)
        new_ctx.game_duration = self.game_duration
        new_ctx.minimum_score = self.minimum_score
        new_ctx.score = self.score
        new_ctx.front_free = self.front_free
        new_ctx.back_free = self.back_free
        new_ctx.cursor_moved = self.cursor_moved
        new_ctx.crates_from_granary_available = self.crates_from_granary_available
        new_ctx.front_crates = self.front_crates.copy()
        new_ctx.back_crates = self.back_crates.copy()
        new_ctx.countdown = self.countdown
        new_ctx.last_countdown = self.last_countdown
        new_ctx.fixed_obstacles = {k: v.model_copy() for k, v in self.fixed_obstacles.items()}
        new_ctx.collection_areas = {k: v.model_copy() for k, v in self.collection_areas.items()}
        new_ctx.pantries = {k: v.model_copy() for k, v in self.pantries.items()}
        return new_ctx

    def create_pantry(self, pantry_id: PantryID):
        x, y, angle, training = pantries[pantry_id]
        enabled = (
            self.shared_properties.table == TableEnum.Game
            or (self.shared_properties.table == TableEnum.Training and training)
            or self.shared_properties.robot_id >= 2
        )
        self.pantries[pantry_id] = Pantry(
            x=x,
            y=y,
            O=angle,
            id=pantry_id,
            enabled=enabled,
        )

    def create_artifacts(self):
        self.collection_areas = {}
        for collection_area_id, values in collection_areas.items():
            x, y, angle, training = values
            enabled = self.shared_properties.table == TableEnum.Game or (
                self.shared_properties.table == TableEnum.Training and training
            )
            self.collection_areas[collection_area_id] = CollectionArea(
                x=x,
                y=y,
                O=angle,
                id=collection_area_id,
                enabled=enabled and self.shared_properties.robot_id == 1,
            )

        self.pantries = {}
        for pantry_id in pantries.keys():
            self.create_pantry(pantry_id)

        # We can consider that these pantries won't be used by the opponent robot
        if self.shared_properties.robot_id == 1:
            self.pantries[PantryID.LocalTop].enabled = False
            self.pantries[PantryID.LocalSide].enabled = False
            self.pantries[PantryID.LocalCenter].enabled = False
            self.pantries[PantryID.LocalBottom].enabled = False

        # Special case for nest, disabled on startup, special position on training table
        self.pantries[PantryID.Nest].enabled = False
        self.pantries[PantryID.Nest].x -= 1000
        self.pantries[PantryID.Nest].y -= 1050

    def create_fixed_obstacles(self):
        # Positions are related to the default camp blue.
        self.fixed_obstacles: dict[FixedObstacleID, FixedObstacle] = {}

        # Granary
        self.fixed_obstacles[FixedObstacleID.Granary] = FixedObstacle(
            x=775,
            y=0,
            O=0,
            length=1800,
            width=450,
            id=FixedObstacleID.Granary,
            enabled=self.shared_properties.robot_id != 2,
        )

        # Nest
        self.fixed_obstacles[FixedObstacleID.Nest] = FixedObstacle(
            x=775 if self.shared_properties.table == TableEnum.Game else -225,
            y=-1200,
            O=0,
            length=600,
            width=450,
            id=FixedObstacleID.Nest,
            enabled=self.shared_properties.robot_id == 2,
        )

        # Opposite Nest
        self.fixed_obstacles[FixedObstacleID.OppositeNest] = FixedObstacle(
            x=775,
            y=1200,
            O=0,
            length=600,
            width=450,
            id=FixedObstacleID.OppositeNest,
            enabled=self.shared_properties.robot_id == 2,
        )

        # Table
        self.fixed_obstacles[FixedObstacleID.Table] = FixedObstacle(
            x=-225 if self.shared_properties.table == TableEnum.Game else -725,
            y=0 if self.shared_properties.table == TableEnum.Game else -750,
            O=0,
            length=3000 if self.shared_properties.table == TableEnum.Game else 1500,
            width=1510 if self.shared_properties.table == TableEnum.Game else 510,
            id=FixedObstacleID.Table,
            enabled=self.shared_properties.robot_id == 2,
        )

        # Crates from granary
        self.fixed_obstacles[FixedObstacleID.CratesFromGranary] = FixedObstacle(
            x=475,
            y=-700,
            O=0,
            length=150,
            width=200,
            id=FixedObstacleID.CratesFromGranary,
            enabled=self.shared_properties.robot_id == 1 and self.shared_properties.table == TableEnum.Game,
        )

    def create_ninja_areas(self):
        # Area 1
        self.collection_areas[CollectionAreaID.NinjaArea1] = CollectionArea(
            x=725,
            y=-400,
            O=0,
            id=CollectionAreaID.NinjaArea1,
            length=150,
            width=100,
            enabled=self.shared_properties.robot_id == 2,
        )

        # Area 2
        self.collection_areas[CollectionAreaID.NinjaArea2] = CollectionArea(
            x=820,
            y=-200,
            O=0,
            id=CollectionAreaID.NinjaArea2,
            length=140,
            width=100,
            enabled=self.shared_properties.robot_id == 2,
        )

        # Deposit
        self.collection_areas[CollectionAreaID.NinjaDeposit] = CollectionArea(
            x=675,
            y=-250,
            O=0,
            id=CollectionAreaID.NinjaDeposit,
            length=160,
            width=200,
            enabled=False,
        )

        # Drop zone
        self.collection_areas[CollectionAreaID.NinjaDropZone] = CollectionArea(
            x=675,
            y=-700,
            O=0,
            id=CollectionAreaID.NinjaDropZone,
            length=150,
            width=100,
            enabled=False,
        )

        # Crates zone
        self.collection_areas[CollectionAreaID.NinjaCratesZone] = CollectionArea(
            x=675,
            y=-790,
            O=0,
            id=CollectionAreaID.NinjaCratesZone,
            length=150,
            width=150,
            enabled=False,
        )

    def create_actuators_states(self):
        self.positional_actuator_states: dict[PositionalActuatorEnum, PositionalActuator] = {}
        self.bool_sensor_states: dict[BoolSensorEnum, BoolSensor] = {id: BoolSensor(id=id) for id in BoolSensorEnum}
        self.emulated_actuator_states: set[PositionalActuatorEnum] = set()
