from PySide6.QtCore import Property, QObject, QSettings
from PySide6.QtGui import QColor


class PamiManual:
    def __init__(self, root: QObject):
        self.root = root

        principled_materials = [
            m for m in self.root.children() if m.metaObject().className() == "QQuick3DPrincipledMaterial"
        ]
        for mat in principled_materials:
            mat.setProperty("baseColor", QColor(102, 179, 255, 150))  # RGBA: light blue

        self.node = self.root.findChild(QObject, "Robot")
        if self.node is None:
            raise RuntimeError("PAMI manual Robot node is not initialized")
        self.models = [m for m in self.node.children() if m.metaObject().className() == "QQuick3DModel"]
        for model in self.models:
            model.setObjectName(f"{self.root.objectName()}_{model.objectName()}")
            model.setProperty("pickable", True)

        self.window_settings = PamiManualWindowSettings(self.root.objectName())
        self.root.setProperty("windowSettings", self.window_settings)


class PamiManualWindowSettings(QObject):
    def __init__(self, prefix: str = "PamiManual") -> None:
        super().__init__()
        self.settings = QSettings()
        self.prefix = prefix

    def _get_int(self, key: str) -> int:
        value = self.settings.value(f"{self.prefix}Window/{key}", -1)
        try:
            if isinstance(value, str | bytes | bytearray | int | float):
                return int(value)
            return -1
        except (TypeError, ValueError):
            return -1

    def _set_int(self, key: str, value: int) -> None:
        self.settings.setValue(f"{self.prefix}Window/{key}", int(value))
        self.settings.sync()

    @Property(int)
    def windowX(self) -> int:
        return self._get_int("windowX")

    @windowX.setter
    def windowX(self, value: int) -> None:
        self._set_int("windowX", value)

    @Property(int)
    def windowY(self) -> int:
        return self._get_int("windowY")

    @windowY.setter
    def windowY(self, value: int) -> None:
        self._set_int("windowY", value)
