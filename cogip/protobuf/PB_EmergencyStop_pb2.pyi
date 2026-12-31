from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Optional as _Optional

DESCRIPTOR: _descriptor.FileDescriptor

class PB_EmergencyStopStatus(_message.Message):
    __slots__ = ("emergency_stop_engaged",)
    EMERGENCY_STOP_ENGAGED_FIELD_NUMBER: _ClassVar[int]
    emergency_stop_engaged: bool
    def __init__(self, emergency_stop_engaged: _Optional[bool] = ...) -> None: ...
