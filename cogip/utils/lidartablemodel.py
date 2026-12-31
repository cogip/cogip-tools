from PySide6 import QtCore, QtGui, QtWidgets


class LidarTableModel(QtCore.QAbstractTableModel):
    """
    Model class providing access to data to update the table view.
    """

    headers = ["Angle", "Distance", "Intensity"]

    def __init__(
        self,
        angle_values: list[float],
        distance_values: list[int],
        intensity_values: list[int],
        distance_color: QtGui.QColor,
        intensity_color: QtGui.QColor,
        nb_angles: int = 360,
    ):
        """Class constructor

        Arguments:
            angle_values: angle values list
            distance_values: distance values list
            intensity_values: intensity values list
            distance_color: distance color
            intensity_color: intensity color
            nb_angles: number of angles
        """
        super().__init__()
        self.angle_values = angle_values
        self.distance_values = distance_values
        self.intensity_values = intensity_values
        self.distance_color = distance_color
        self.intensity_color = intensity_color
        self.nb_angles = nb_angles

    def rowCount(
        self,
        parent: QtCore.QModelIndex | QtCore.QPersistentModelIndex = QtCore.QModelIndex(),
    ) -> int:
        return self.nb_angles

    def columnCount(
        self,
        parent: QtCore.QModelIndex | QtCore.QPersistentModelIndex = QtCore.QModelIndex(),
    ) -> int:
        return 3

    def data(
        self,
        index: QtCore.QModelIndex | QtCore.QPersistentModelIndex,
        role: int = QtCore.Qt.ItemDataRole.DisplayRole,
    ) -> object:
        row, column = index.row(), index.column()

        if role == QtCore.Qt.ItemDataRole.BackgroundRole:
            if column == 0:
                return QtGui.QColor("lightgray")
            if column == 1:
                return self.distance_color
            if column == 2:
                return self.intensity_color
            return None

        if role == QtCore.Qt.ItemDataRole.TextAlignmentRole:
            return QtCore.Qt.AlignmentFlag.AlignRight

        if role == QtCore.Qt.ItemDataRole.DisplayRole:
            if column == 0:
                return self.angle_values[row]
            if column == 1:
                return self.distance_values[row]
            if column == 2:
                return self.intensity_values[row]
            return None

        return None

    def headerData(
        self,
        section: int,
        orientation: QtCore.Qt.Orientation,
        role: int = QtCore.Qt.ItemDataRole.DisplayRole,
    ) -> object:
        if role == QtCore.Qt.ItemDataRole.BackgroundRole:
            return QtGui.QColor("lightgray")

        if role == QtCore.Qt.ItemDataRole.FontRole:
            font = QtWidgets.QApplication.font()
            font.setPointSize(font.pointSize() - 2)
            return font

        if role != QtCore.Qt.ItemDataRole.DisplayRole or orientation != QtCore.Qt.Orientation.Horizontal:
            return None
        return self.headers[section]
