import PB_RailMeasure_pb2 as _PB_RailMeasure_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from collections.abc import Mapping as _Mapping
from typing import Any as _Any, ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class PB_PowerRailsStatus(_message.Message):
    __slots__ = ("p3V3_pgood", "p5V0_pgood", "p7V5_pgood", "pxVx_pgood")
    P3V3_PGOOD_FIELD_NUMBER: _ClassVar[int]
    P5V0_PGOOD_FIELD_NUMBER: _ClassVar[int]
    P7V5_PGOOD_FIELD_NUMBER: _ClassVar[int]
    PXVX_PGOOD_FIELD_NUMBER: _ClassVar[int]
    p3V3_pgood: bool
    p5V0_pgood: bool
    p7V5_pgood: bool
    pxVx_pgood: bool
    def __init__(self, p3V3_pgood: _Optional[bool] = ..., p5V0_pgood: _Optional[bool] = ..., p7V5_pgood: _Optional[bool] = ..., pxVx_pgood: _Optional[bool] = ...) -> None: ...

class PB_PowerSourceStatus(_message.Message):
    __slots__ = ("battery_valid", "dc_supply_valid")
    BATTERY_VALID_FIELD_NUMBER: _ClassVar[int]
    DC_SUPPLY_VALID_FIELD_NUMBER: _ClassVar[int]
    battery_valid: bool
    dc_supply_valid: bool
    def __init__(self, battery_valid: _Optional[bool] = ..., dc_supply_valid: _Optional[bool] = ...) -> None: ...

class PB_PowerRailsMeasures(_message.Message):
    __slots__ = ("p3V3", "p5V0", "p7V5", "pxVx", "p12V0")
    P3V3_FIELD_NUMBER: _ClassVar[int]
    P5V0_FIELD_NUMBER: _ClassVar[int]
    P7V5_FIELD_NUMBER: _ClassVar[int]
    PXVX_FIELD_NUMBER: _ClassVar[int]
    P12V0_FIELD_NUMBER: _ClassVar[int]
    p3V3: _PB_RailMeasure_pb2.PB_RailMeasure
    p5V0: _PB_RailMeasure_pb2.PB_RailMeasure
    p7V5: _PB_RailMeasure_pb2.PB_RailMeasure
    pxVx: _PB_RailMeasure_pb2.PB_RailMeasure
    p12V0: _PB_RailMeasure_pb2.PB_RailMeasure
    def __init__(self, p3V3: _Optional[_Union[_PB_RailMeasure_pb2.PB_RailMeasure, _Mapping[_Any, _Any]]] = ..., p5V0: _Optional[_Union[_PB_RailMeasure_pb2.PB_RailMeasure, _Mapping[_Any, _Any]]] = ..., p7V5: _Optional[_Union[_PB_RailMeasure_pb2.PB_RailMeasure, _Mapping[_Any, _Any]]] = ..., pxVx: _Optional[_Union[_PB_RailMeasure_pb2.PB_RailMeasure, _Mapping[_Any, _Any]]] = ..., p12V0: _Optional[_Union[_PB_RailMeasure_pb2.PB_RailMeasure, _Mapping[_Any, _Any]]] = ...) -> None: ...
