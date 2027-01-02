# $Id: tableeditorwidget.py $
# SPDX-FileCopyrightText: 2023 Cezar M. Tigaret <cezar.tigaret@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-License-Identifier: LGPL-2.1-or-later

r"""Table Editor widget and custom table model, for tabular-like data
"""


#### BEGIN core python modules

# import datetime
# import inspect
import os

# import traceback
import typing

from copy import deepcopy
from collections import deque

# import warnings
# from collections import deque
#### END core python modules
#### BEGIN 3rd party modules
# import qtpy
from qtpy import (
    QtCore,
    QtGui,
    QtWidgets,
)
from qtpy.QtCore import (
    Signal,
    Slot,
)

__has_PySide6__ = False
__has_PyQt6__ = False
__has_sip__ = False
if os.environ["QT_API"] == "pyside6":
    __has_PySide6__ = True
    # from PySide6 import Shiboken
    # from PySide6.QtCore import (Signal, Slot, Property,)
    # from PySide6.QtUiTools import loadUiType  # -- A-HA!
    QAction = QtGui.QAction
    QActionGroup = QtGui.QActionGroup
    QShortcut = QtGui.QShortcut
else:
    if os.environ["QT_API"] == "pyqt6":
        __has_PyQt6__ = True

    from qtpy import sip # noqa
    # from qtpy.uic import loadUiType
    QAction = QtWidgets.QAction
    QActionGroup = QtWidgets.QActionGroup
    QShortcut = QtWidgets.QShortcut
    __has_sip__ = True


import pandas as pd  # noqa: I001
import quantities as pq # noqa
#import xarray as xa
import numpy as np
import neo
from neo.core.objectlist import ObjectList as NeoObjectList
from core.vigra_patches import vigra

import matplotlib as mpl # noqa
import matplotlib.pyplot as plt # noqa
import matplotlib.pylab as plb # noqa
import matplotlib.mlab as mlb # noqa
#### END 3rd party modules

#### BEGIN pict.core modules
#from core.patchneo import *
import core.datatypes

from core import utilities
from core import strutils  # noqa: F401
from core.strutils import str2float # noqa

from core.prog import (safewrapper, scipywarn) # noqa

from core.triggerevent import (DataMark, MarkType, TriggerEvent, TriggerEventType) # noqa
from core.triggerprotocols import TriggerProtocolList
from core.datazone import DataZone # noqa

import core.datasignal # noqa
from core.datasignal import (DataSignal, IrregularlySampledDataSignal,)
from core.datatypes import array_slice
# from core.sysutils import adapt_ui_path
from core import scipyen_quantities as scq # noqa
from ephys import ephys_pathways # noqa
from core import qtutils


#### END pict.core modules

#### BEGIN pict.gui modules
# from gui.scipyenviewer import ScipyenViewer #, ScipyenFrameViewer
from gui import (quickdialog, guiutils)
from gui.delegates import PythonItemDelegate
# from gui.widgets.tabledataview import TableDataView
from gui.itemmodels.tabulardatamodel import TabularDataModel, TABULAR_TYPE
from gui.itemmodels.roles import *
from gui.widgets.tableeditorwidget_ui import Ui_TableEditorWidget
#### END pict.gui modules

#### BEGIN pict.iolib modules
import iolib.pictio as pio # noqa
#### END pict.iolib modules

__module_path__ = os.path.abspath(os.path.dirname(__file__))
# __ui_path__ = adapt_ui_path(__module_path__, "tableeditorwidget.ui")

__module_name__ = os.path.splitext(os.path.basename(__file__))[0]

# try:
#
# except:
#     Ui_TableEditorWidget, _ = loadUiType(__ui_path__)

class TableEditorWidget(QtWidgets.QWidget, Ui_TableEditorWidget):
    r"""Uses TableDataView as the UI"""
    viewer_for_types = (pd.DataFrame, pd.Series, neo.core.baseneo.BaseNeo,
                       neo.AnalogSignal, neo.IrregularlySampledSignal,
                       neo.Epoch, neo.Event, neo.SpikeTrain,
                       DataSignal, IrregularlySampledDataSignal,
                       TriggerEvent, TriggerProtocolList,
                       np.ndarray, vigra.VigraArray, vigra.filters.Kernel1D,
                       vigra.filters.Kernel2D)

    view_action_name = "Table"

    sig_selectionChanged = Signal(name="sig_selectionChanged")
    sig_dataChanged = Signal(name="sig_dataChanged")
    sig_valueChanged = sig_dataChanged
    sig_indexRowColChanged = Signal(int, int, name="sig_indexRowColChanged")
    sig_indexChanged = Signal(QtCore.QModelIndex, name="sig_indexChanged")
    sig_indexesChanged = Signal(QtCore.QModelIndex, QtCore.QModelIndex, list, name="sig_indexesChanged")
    sig_requestDataRow = Signal(name="sig_requestDataRow")
    sig_indexPressed = Signal(QtCore.QModelIndex, name="sig_indexPressed")
    sig_rowActivated = Signal(int, name="sig_rowActivated")
    sig_columActivated = Signal(int, name="sig_columnActivated")

    def __init__(self, parent: QtWidgets.QMainWindow | None = None,
                 readOnly:bool = True, enforceFloat: bool = False,
                 enforceReadOnly: bool = False,
                 **kwargs) -> None:
        super().__init__(parent=parent)
        super(Ui_TableEditorWidget, self).__init__()
        # FIXME: 2025-11-23 09:58:38 next line is DEPRECATED ?!?
        self._is_vigra_filter_kernel_:bool = False # needed in future implementations of editing functionality
        self._selectedIndexes_ = []
        self._readOnly_:bool = readOnly is True
        self._enforceFloat_:bool = enforceFloat is True
        self._enforceReadOnly_:bool = False
        self._autoResizeColumns_: bool = False
        self._autoResizeRows_: bool = False
        self._decimals_ = kwargs.pop("decimals", None)

        if not isinstance(self._decimals_, int) or self._decimals_ < 0:
            self._decimals_ = None

        self._useInlineArrayEditor_ = kwargs.pop("useInlineArrayEditor", False)

        if not isinstance(self._useInlineArrayEditor_, bool):
            self._useInlineArrayEditor_ = False

        # NOTE: 2021-10-18 09:32:45
        # ### BEGIN keep this  - you may re-enable the possibility to use other custom tabular
        # data models

        #if model is None:
            #self._dataModel_ = TabularDataModel(parent=self)

        #else:
            #self._dataModel_ = model
        # ### END keep this ...

        self._dataModel_ = TabularDataModel(parent=self)

        self._configureUI_()

        self._dataModel_.sig_modelPopulated.connect(self._slot_modelPopulated)

        self._defaultItemDelegate_ = self.tableView.itemDelegate()

        self._editItemDelegate_ = PythonItemDelegate(
            parent=self,
            enforceFloat = self._enforceFloat_,
            decimals = self._decimals_,
            useInlineArrayEditor = self._useInlineArrayEditor_)

        self._editItemDelegate_.sig_indexRowColChanged.connect(self.sig_indexRowColChanged)

        self._editItemDelegate_.sig_indexChanged.connect(self.sig_indexChanged)
        # NOTE: 2021-08-16 17:22:20
        # By default, this is defined in the .ui file as:
        # QtWidgets.QAbstractItemView.DoubleClicked |
        # QtWidgets.QAbstractItemView.EditKeyPressed |
        # QtWidgets.QAbstractItemView.AnyKeyPressed
        self._defaultEditTriggers_ = self.tableView.editTriggers()

        if self._readOnly_:
            self.tableView.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)

        else:
            self.tableView.setItemDelegate(self._editItemDelegate_)

        self._data_ = None

        self._categoricalColumnIndexes_ = []
        self._nonCategoricalColumnIndexes_ = []

        self._slicingAxis_ = None

        self._currentSlice_ = 0

        self._selectedRowIndex_ = None
        self._selectedColumnIndex_ = None

        if hasattr(self._dataModel_, "sig_modelDataChanged") and isinstance(type(self._dataModel_).sig_modelDataChanged, Signal):
            self._dataModel_.sig_modelDataChanged.connect(self.sig_dataChanged) # connect signal to signal directly

        if hasattr(self._dataModel_, "sig_indexChanged") and isinstance(type(self._dataModel_).sig_indexChanged, Signal):
            self._dataModel_.sig_indexChanged.connect(self.sig_indexChanged) # connect signal to signal directly
        if hasattr(self._dataModel_, "sig_indexRowColChanged") and isinstance(type(self._dataModel_).sig_indexRowColChanged, Signal):
            self._dataModel_.sig_indexRowColChanged.connect(self.sig_indexRowColChanged) # connect signal to signal directly

        self._dataModel_.dataChanged.connect(self._slot_modelDataChanged_)

    def setValue(self: typing.Self, value: TABULAR_TYPE, *args, **kwargs):
        self.setData(value, *args, **kwargs)

    def value(self):
        return self._data_

    @Slot(QtCore.QModelIndex, QtCore.QModelIndex, "QList<int>")
    def _slot_modelDataChanged_(self, topLeft: QtCore.QModelIndex,
                                bottomRight: QtCore.QModelIndex,
                                roles: list):
        if topLeft == bottomRight:
            self.sig_indexChanged.emit(topLeft)
            # self.sig_indexRowColChanged.emit(topLeft.row(), topLeft.column())

        else:
            self.sig_indexesChanged.emit(topLeft, bottomRight, roles)

    @Slot()
    def _slot_modelPopulated(self):
        # print(f"{self.__class__.__name__}._slot_modelPopulated")
        if (isinstance(self._dataModel_, TabularDataModel)
            and isinstance(self._dataModel_._modelDataRowIndexName_, str)
            and len(self._dataModel_._modelDataRowIndexName_.strip())
            ):
            self.tableView.setCornerButtonEnabled(True)
            # print(f"{self.__class__.__name__}.setData: corner label -> {self._dataModel_._modelDataRowIndexName_}")
            self.tableView.setCornerLabel(self._dataModel_._modelDataRowIndexName_)


    def setData(self, data: TABULAR_TYPE, *args, **kwargs):
        r"""Called when this widget is part of TableEditor
    """
        from imaging import vigrautils
        # timer = QtCore.QElapsedTimer()
        # timer.start()
        if isinstance(data, (vigra.filters.Kernel1D, vigra.filters.Kernel2D)):
            data = vigrautils.kernel2array(data)
            self._is_vigra_filter_kernel_ = True
        else:
            self._is_vigra_filter_kernel_ = False


        if (getattr(data, "shape", (0,0))[0] > 10
            or (isinstance(data, (typing.Sequence, NeoObjectList)) and len(data) > 10)
            ):
            # avoid auto-resizing rows for data with more than 10 rows — it is
            # resource consuming
            self.resizeRowsToolButton.setEnabled(False)

        if isinstance(data, np.ndarray):
            self._currentSlice_ = 0
            if data.ndim > 2:
                self._slicingAxis_ = kwargs.get("sliceaxis", None)
                if not isinstance(self._slicingAxis_, int) or self._slicingAxis_ < 0 or self._slicingAxis_ >= data.ndim:
                    self._slicingAxis_ = 2

                if data.ndim > 3:
                    new_shape = list(data.shape[0:self._slicingAxis_]) + [np.prod(data.shape[self._slicingAxis_:])]
                    self._data_ = np.squeeze(data).reshape(tuple(new_shape))

                else:
                    self._data_ = data

                self.prevSliceToolbutton.setEnabled(True)
                self.nextSliceToolButton.setEnabled(True)

                self._dataModel_.populateModel(self._data_[array_slice(self._data_, {self._slicingAxis_:self._currentSlice_})])

            else:
                self._data_ = data
                self._dataModel_.populateModel(self._data_)

        else:
            self._data_ = data
            self.prevSliceToolbutton.setEnabled(False)
            self.nextSliceToolButton.setEnabled(False)
            self._dataModel_.populateModel(self._data_)

        # NOTE: 2025-11-23 19:53:14 FIXME 2026-06-10 07:38:59
        # to show bool cell data as checkboxes
        for row in range(self._dataModel_.rowCount()):
            for col in range(self._dataModel_.columnCount()):
                index = self._dataModel_.index(row, col)
                indexData = index.data(ObjectDataRole)

                if indexData is None:
                    indexData = index.data(QtCore.Qt.EditRole)

                if isinstance(indexData, bool):
                    self.tableView.openPersistentEditor(index)

                if (hasattr(self._dataModel_, "_modelDataColumnHeaders_")
                    and self._dataModel_._modelDataColumnHeaders_[col].lower() == "edit"):
                    self.tableView.openPersistentEditor(index)


        with qtutils.SignalBlocker((self.tableView.horizontalHeader(), self.tableView.verticalHeader())):
            if self.isAutoResizeColumns:
                self.tableView.horizontalHeader().resizeSections(QtWidgets.QHeaderView.ResizeToContents)

            if self.isAutoResizeRows:
                self.tableView.verticalHeader().resizeSections(QtWidgets.QHeaderView.ResizeToContents)

    @Slot()
    def _slot_prevSlice(self):
        if (isinstance(self._data_, np.ndarray)
            and self._data_.ndim > 2
            and self.currentSlice > 0):
            self.currentSlice = self.currentSlice - 1

    @Slot()
    def _slot_nextSlice(self):
        if (isinstance(self._data_, np.ndarray)
            and self._data_.ndim > 2
            and self.currentSlice <= self._data_.shape[self._slicingAxis_] -1 ):
            self.currentSlice = self.currentSlice + 1

    def _proposeNewRowObject_(self, row:int):
        # from gui import quickdialog as qd
        if isinstance(self._data_, (list, deque)):
            if (len(self._data_)
                and (all(
                    isinstance(d,
                                   (int, float, str, bool, complex,
                                    np.integer, np.floating, np.complexfloating,
                                    np.character, np.bool,
                                    pq.Quantity)
                                )
                    for d in self._data_
                    ))):
                obj = self._data_[row]
                if isinstance(obj, (int, float, str, bool, complex)):
                    return type(obj())

                elif isinstance(obj, (np.integer, np.floating, np.complexfloating,
                                        np.character, np.bool)):
                    if isinstance(obj, np.integer):
                        return np.array([0])[0]

                    if isinstance(obj, np.floating):
                        return np.array([0.])[0]

                    if isinstance(obj, np.complexfloating):
                        return np.array([0j])[0]

                    if isinstance(obj, np.bool):
                        return np.array([False])[0]

                    if isinstance(obj, np.character):
                        return np.array([''])[0]

                elif isinstance(obj, pq.Quantity):
                    if isinstance(obj, pq.UnitQuantity):
                        return deepcopy(obj)

                    return 0*obj.units

            else:
                # ask user for literal specification of new data type
                dlg = quickdialog.Quickdialog(self, "New row")
                inputField = quickdialog.StringInput(dlg, "Object type:")
                inputField.variable.undoAvailable = True
                inputField.variable.redoAvailable = True
                inputField.variable.setClearButtonEnabled(True)
                inputField.variable.setToolTip("Enter the type of the object to be appended or inserted in the the data")
                dlg.addwidget(inputField)
                dlg.adjustSize()
                if dlg.exec() == 0:
                    return
                typeName = inputField.text()
                if len(typeName.strip()) == 0:
                    return

    def _getCategoricalDataColumnIndexes_(self):
        if isinstance(self._dataModel_._modelData_, pd.DataFrame):
            colNames = self._dataModel_._modelData_.columns
            yield from (k for k in range(len(colNames)) if isinstance(self._dataModel_._modelData_[colNames[k]].dtype, pd.CategoricalDtype))
        elif (
            isinstance(self._dataModel_._modelData_, pd.Series)
            and isinstance(self._dataModel_._modelData_.dtype, pd.CategoricalDtype)
            ):
            yield from (0, )

    def _getNonCategoricalDataColumnIndexes_(self):
        if isinstance(self._dataModel_._modelData_, pd.DataFrame):
            colNames = self._dataModel_._modelData_.columns
            yield from (k for k in range(len(colNames)) if not isinstance(self._dataModel_._modelData_[colNames[k]].dtype, pd.CategoricalDtype))

        elif (
            isinstance(self._dataModel_._modelData_, pd.Series)
            and not isinstance(self._dataModel_._modelData_.dtype, pd.CategoricalDtype)
            ):
            yield from (0, )

    def _isCategoricalDataColumn_(self, ndx):
        if not isinstance(self._dataModel_._modelData_, (pd.DataFrame, pd.Series)):
            return False

        if (
            isinstance(self._dataModel_._modelData_, pd.Series)
            ):
            return isinstance(self._dataModel_._modelData_.dtype, pd.CategoricalDtype)

        else:
            if ndx not in range(self._dataModel_._modelData_.shape[1]):
                return False # invalid index here

            column = self._dataModel_._modelData_[self._dataModel_._modelData_.columns[ndx]]
            return isinstance(column.dtype, pd.CategoricalDtype)

        return False

    @property
    def selectedColumnIndex(self) -> int | None:
        return self._selectedColumnIndex_

    @selectedColumnIndex.setter
    def selectedColumnIndex(self, val:int):
        self._selectedColumnIndex_ = val

    @property
    def selectedColumnIndexes(self) -> list:
        return utilities.unique([ndx.column() for ndx in self.tableView.selectedIndexes()])

    @property
    def selectedRowIndexes(self) -> list:
        return utilities.unique([ndx.row() for ndx in self.tableView.selectedIndexes()])

    @property
    def selectedRowIndex(self) -> int | None:
        return self._selectedRowIndex_

    @selectedRowIndex.setter
    def selectedRowIndex(self, val:int):
        self._selectedRowIndex_ = val

    @property
    def selectedIndexes(self):
        return self.tableView.selectedIndexes()

    @property
    def isAutoResizeRows(self) -> bool:
        return self._autoResizeRows_

    @isAutoResizeRows.setter
    def isAutoResizeRows(self, val : bool):
        self._autoResizeRows_ = val is True
        if self._autoResizeRows_:
            self.autoResizeRows()

    def autoResizeRows(self):
        with qtutils.SignalBlocker(self.tableView.verticalHeader()):
            self.tableView.verticalHeader().resizeSections(QtWidgets.QHeaderView.ResizeToContents)

    @property
    def isAutoResizeColumns(self) -> bool:
        return self._autoResizeColumns_

    @isAutoResizeColumns.setter
    def isAutoResizeColumns(self, val: bool):
        self._autoResizeColumns_ = val is True
        if self._autoResizeColumns_:
            self.autoResizeColumns()

    def autoResizeColumns(self):
        with qtutils.SignalBlocker(self.tableView.horizontalHeader()):
            self.tableView.horizontalHeader().resizeSections(QtWidgets.QHeaderView.ResizeToContents)

    @property
    def currentSlice(self):
        return self._currentSlice_

    @currentSlice.setter
    def currentSlice(self, val):
        if (isinstance(self._data_, np.ndarray)
            and self._data_.ndim > 2
            and isinstance(val, int)
            and val >=0
            and val < self._data_.ndim):
            self._currentSlice_ = val
            if self._currentSlice_ == 0:
                self.prevSliceToolbutton.setEnabled(False)
                self.nextSliceToolButton.setEnabled(True)

            elif self._currentSlice_ >= self._data_.shape[self._slicingAxis_] - 1:
                self.prevSliceToolbutton.setEnabled(True)
                self.nextSliceToolButton.setEnabled(False)

            else:
                self.prevSliceToolbutton.setEnabled(True)
                self.nextSliceToolButton.setEnabled(True)

            self._dataModel_.populateModel(self._data_[array_slice(self._data_, {self._slicingAxis_:self._currentSlice_})])

    def clear(self):
        self._dataModel_ = TabularDataModel(parent=self)
        self.tableView.setModel(self._dataModel_)

    @property
    def model(self) -> TabularDataModel:
        return self.tableView.model()

    @property
    def enforceFloat(self) -> bool:
        return self._enforceFloat_

    @enforceFloat.setter
    def enforceFloat(self, val:bool):
        self._enforceFloat_ = val == True
        if not self.readOnly and isinstance(self.tableView.itemDelegate(), PythonItemDelegate):
            self.tableView.itemDelegate().enforceFloat = self._enforceFloat_

    @property
    def enforceReadOnly(self) -> bool:
        return self._enforceReadOnly_

    @enforceReadOnly.setter
    def enforceReadOnly(self, val:bool):
        self._enforceReadOnly_ = val == True

        with qtutils.SignalBlocker(self.setEditableToolButton):
            if self._enforceReadOnly_:
                self.readOnly = True
                self.setEditableToolButton.setChecked(False)
                self.setEditableToolButton.setEnabled(False)
                self.setEditableToolButton.setIcon(QtGui.QIcon.fromTheme("object-locked"))
                self.setEditableToolButton.setToolTip("Editing disabled; set enforceReadOnly to True to enable this switch then then toggle to enable")


    @property
    def readOnly(self):
        return self._readOnly_

    @readOnly.setter
    def readOnly(self, val:bool):
        self._readOnly_ = val is True
        with qtutils.SignalBlocker(self.setEditableToolButton):
            if self._readOnly_:
                self.tableView.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
                self.tableView.setItemDelegate(self._defaultItemDelegate_)
                # NOTE:2026-03-08 09:38:02
                # don't change these: these depend on the type of the data represented
                # in the model
                # self.tableView.model.canAlterRows = False
                # self.tableVire.model.canAlterColumns = False
                self.setEditableToolButton.setIcon(QtGui.QIcon.fromTheme("object-locked"))
                self.setEditableToolButton.setToolTip("Editing disabled; toggle to enable")
            else:
                # NOTE:2026-03-08 09:38:02
                # don't change these: these depend on the type of the data represented
                # in the model
                # self.tableView.model.canAlterRows = True
                # self.tableVire.model.canAlterColumns = True
                self.tableView.setEditTriggers(self._defaultEditTriggers_)
                self.tableView.setItemDelegate(self._editItemDelegate_)

                self.setEditableToolButton.setIcon(QtGui.QIcon.fromTheme("object-unlocked"))
                self.setEditableToolButton.setToolTip("Editing enabled; toggle to disable")

    def setEditTriggers(self, val):
        r"""See documentation for QtWidgets.QAbstractItemView.setEditTriggers()
        """
        self.tableView.setEditTriggers(val)

    def _configureUI_(self):
        self.setupUi(self)
        self.tableView.setSortingEnabled(False)
        self.tableView.setModel(self._dataModel_)

        self.tableView.horizontalHeader().setSectionsMovable(False)
        # NOTE: 2018-11-28 21:46:18
        # WARNING HUGE speed penalty when using ResizeToContents policy, for large
        # data sets (~1k rows and tens of columns)
        #self.tableView.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.ResizeToContents)
        #self.tableView.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.Stretch)
        # NOTE: 2018-11-29 23:15:13
        # you may play with this by also setting the precision to be based only
        # on what is actually visible:
        self.tableView.horizontalHeader().setResizeContentsPrecision(0)

        self.tableView.horizontalHeader().setContextMenuPolicy(QtCore.Qt.CustomContextMenu)
        self.tableView.horizontalHeader().customContextMenuRequested[QtCore.QPoint].connect(self.slot_horizontalHeaderContextMenuRequested)

        self.tableView.verticalHeader().setSectionsMovable(False)

        # see NOTE: 2018-11-28 21:46:18 and NOTE: 2018-11-29 23:15:13
        self.tableView.verticalHeader().setResizeContentsPrecision(0)

        self.tableView.verticalHeader().setContextMenuPolicy(QtCore.Qt.CustomContextMenu)
        self.tableView.verticalHeader().customContextMenuRequested[QtCore.QPoint].connect(self.slot_verticalHeaderContextMenuRequested)


        self.tableView.setAlternatingRowColors(True)
        self.tableView.setContextMenuPolicy(QtCore.Qt.CustomContextMenu)
        self.tableView.customContextMenuRequested[QtCore.QPoint].connect(self.slot_tableContextMenuRequested)
        self.tableView.clicked[QtCore.QModelIndex].connect(self.slot_tableItemClicked)
        self.tableView.pressed[QtCore.QModelIndex].connect(self.slot_tableItemPressed)
        self.tableView.verticalHeader().sectionClicked[int].connect(self.slot_tableRowActivated)
        self.tableView.horizontalHeader().sectionClicked[int].connect(self.slot_tableColumnActivated)


        self.resizeColumnsToolButton.clicked.connect(self.slot_resizeAllColumnsToContents)
        self.resizeRowsToolButton.clicked.connect(self.slot_resizeAllRowsToContents)

        self.prevSliceToolbutton.setEnabled(False)
        self.prevSliceToolbutton.clicked.connect(self._slot_prevSlice)
        self.nextSliceToolButton.setEnabled(False)
        self.nextSliceToolButton.clicked.connect(self._slot_nextSlice)

        if self._readOnly_:
            self.setEditableToolButton.setChecked(False)
            self.setEditableToolButton.setIcon(QtGui.QIcon.fromTheme("object-locked"))
            self.setEditableToolButton.setToolTip("Editing disabled; toggle to enable")

        else:
            self.setEditableToolButton.setChecked(True)
            self.setEditableToolButton.setIcon(QtGui.QIcon.fromTheme("object-unlocked"))
            self.setEditableToolButton.setToolTip("Editing enabled; toggle to disable")

        self.useInlineArrayEditorToolButton.setChecked(self._useInlineArrayEditor_)
        self.useInlineArrayEditorToolButton.toggled.connect(self._slot_useInlineArrayEditor)

        self.setEditableToolButton.toggled.connect(self._slot_setEditable)

    @Slot(bool)
    def _slot_useInlineArrayEditor(self, value: bool):
        self.useInlineArrayEditor = value is True

    @Slot(bool)
    def _slot_setEditable(self, value: bool):
        self.readOnly = not value

    @Slot(QtCore.QModelIndex)
    def slot_tableItemClicked(self, index: QtCore.QModelIndex):
        self.sig_selectionChanged.emit()

    @Slot(QtCore.QModelIndex)
    def slot_tableItemPressed(self, index: QtCore.QModelIndex):
        self.sig_indexPressed.emit(index)

    @Slot(int)
    def slot_tableRowActivated(self, section: int):
        self.sig_rowActivated.emit(section)

    @Slot(int)
    def slot_tableColumnActivated(self, section: int):
        self.sig_columnActivated.emit(section)

    @Slot()
    def slot_resizeAllColumnsToContents(self):
        with qtutils.SignalBlocker((self.tableView.horizontalHeader(), self.tableView.verticalHeader())):
            self.tableView.horizontalHeader().resizeSections(QtWidgets.QHeaderView.ResizeToContents)

    @Slot()
    def slot_resizeAllRowsToContents(self):
        with qtutils.SignalBlocker((self.tableView.horizontalHeader(), self.tableView.verticalHeader())):
            self.tableView.verticalHeader().resizeSections(QtWidgets.QHeaderView.ResizeToContents)

    @Slot(QtCore.QPoint)
    @safewrapper
    def slot_horizontalHeaderContextMenuRequested(self, pos):
        if len(self.selectedColumnIndexes) == 0:
            self.selectedColumnIndex = self.tableView.columnAt(pos.x())
        else:
            self.selectedColumnIndex = None

        cm = QtWidgets.QMenu("Column Menu", self.tableView)
        copyColumnTitleAction = cm.addAction("Copy column name")
        copyColumnTitleAction.setIcon(guiutils.getIcon("edit-copy"))
        copyColumnTitleAction.triggered.connect(self.slot_copyColumnName)

        resizeColumnToContentsAction = cm.addAction("Resize to contents")
        resizeColumnToContentsAction.setIcon(guiutils.getIcon("resizecol"))
        resizeColumnToContentsAction.triggered.connect(self.slot_resizeSelectedColumnsToContents)

        resizeAllColumsToContextAction = cm.addAction("Resize All Columns To Contents")
        resizeAllColumsToContextAction.setIcon(guiutils.getIcon("resizecol"))

        resizeAllColumsToContextAction.triggered.connect(self.slot_resizeAllColumnsToContents)

        if (isinstance(self.model, TabularDataModel)
            and isinstance(self.model._modelData_, (pd.DataFrame, pd.Series))
            and (
                len(self.selectedColumnIndexes) > 0
                or isinstance(self.selectedColumnIndex, int)
                )
            ):

            cm.addSeparator()

            if isinstance(self.model._modelData_, pd.DataFrame):
                if len(self.selectedColumnIndexes) == 1 or isinstance(self.selectedColumnIndex, int):
                    colNdx = self.selectedColumnIndexes[0] if len(self.selectedColumnIndexes) else self.selectedColumnIndex

                    if not self._isCategoricalDataColumn_(colNdx):
                        self._nonCategoricalColumnIndexes_ = [colNdx]
                        self._categoricalColumnIndexes_.clear()
                        setCategoricalAction = cm.addAction("Set as Categorical Data")
                        setCategoricalAction.setIcon(guiutils.getIcon("category"))
                        setCategoricalAction.triggered.connect(self._slot_setCategorical)

                    else:
                        self._categoricalColumnIndexes_ = [colNdx]
                        self._nonCategoricalColumnIndexes_.clear()
                        unsetCategoricalAction = cm.addAction("Remove Categories")
                        unsetCategoricalAction.setIcon(guiutils.getIcon("category"))
                        unsetCategoricalAction.triggered.connect(self._slot_unsetCategorical)

                else:
                    # several columns selected
                    self._categoricalColumnIndexes_ = [k for k in self.selectedColumnIndexes if self._isCategoricalDataColumn_(k)]
                    self._nonCategoricalColumnIndexes_ = [k for k in self.selectedColumnIndexes if not self._isCategoricalDataColumn_(k)]

                    if len(self._categoricalColumnIndexes_) == 0 and len(self._nonCategoricalColumnIndexes_)> 0:
                        setCategoricalAction = cm.addAction("Set as Categorical Data")
                        setCategoricalAction.setIcon(guiutils.getIcon("category"))
                        setCategoricalAction.triggered.connect(self._slot_setCategorical)

                    elif len(self._categoricalColumnIndexes_)> 0 and len(self._nonCategoricalColumnIndexes_) == 0:
                        unsetCategoricalAction = cm.addAction("Remove Categories")
                        unsetCategoricalAction.setIcon(guiutils.getIcon("category"))
                        unsetCategoricalAction.triggered.connect(self._slot_unsetCategorical)

                    elif len(self._categoricalColumnIndexes_) > 0 and len(self._nonCategoricalColumnIndexes_) > 0:
                        toggleCategoricalAction = cm.addAction("Toggle Categorical")
                        toggleCategoricalAction.setIcon(guiutils.getIcon("category"))
                        toggleCategoricalAction.triggered.connect(self._slot_toggleCategories)

            else:
                column = self.model._modelData_ # a pd.Series itself
                if not isinstance(column.dtype, pd.CategoricalDtype):
                    setCategoricalAction = cm.addAction("Set as Categorical Data")
                    setCategoricalAction.setIcon(guiutils.getIcon("category"))
                    setCategoricalAction.triggered.connect(self._slot_setCategorical)

                else:
                    unsetCategoricalAction = cm.addAction("Remove Categories")
                    unsetCategoricalAction.setIcon(guiutils.getIcon("category"))
                    unsetCategoricalAction.triggered.connect(self._slot_unsetCategorical)

            if (
                len(self.selectedColumnIndexes) > 0
                or isinstance(self.selectedColumnIndex, int)
                ):
                renameColumnAction = cm.addAction("Rename Column")
                renameColumnAction.setIcon(guiutils.getIcon("edit-rename"))
                renameColumnAction.triggered.connect(self._slot_renameDataColumn)

        cm.exec(self.tableView.mapToGlobal(pos))

    @Slot()
    def _slot_renameDataColumn(self):
        if (
            not isinstance(self._dataModel_, TabularDataModel)
            or not isinstance(self._dataModel_._modelData_, (pd.DataFrame, pd.Series))
            or (
                len(self.selectedColumnIndexes) == 0
                and not isinstance(self.selectedColumnIndex, int)
                )
            ):
            return

        if (
            len(self.selectedColumnIndexes) == 1
            or isinstance(self.selectedColumnIndex, int)
            ):

            if isinstance(self._dataModel_._modelData_, pd.Series):
                name = self._dataModel_._modelData_.name
                dlg = quickdialog.QuickDialog(self, "Rename Columns")
                dlg.addLabel(f"Rename {name}")
                pw = quickdialog.StringInput(dlg, "To :")
                pw.variable.undoAvailable = True
                pw.variable.redoAvailable = True
                pw.variable.setClearButtonEnabled(True)
                pw.setText(name)
                dlg.addWidget(pw)
                dlg.adjustSize()

                if dlg.exec() == 0:
                    return

                newName = pw.text()

                if len(newName.strip()) == 0 or newName == name:
                    return

                self._dataModel_._modelData_.name = newName
                self._dataModel_._updateColumnHeaders_()

                self.sig_valueChanged.emit()

            else:
                if len(self.selectedColumnIndexes) == 1:
                    ndx = self.selectedColumnIndexes[0]
                else:
                    ndx = self.selectedColumnIndex

                columns = list(self._dataModel_._modelData_.columns)

                name = columns[ndx]
                dlg = quickdialog.QuickDialog(self, "Rename Columns")
                dlg.addLabel(f"Rename {name}")
                pw = quickdialog.StringInput(dlg, "To :")
                pw.variable.undoAvailable = True
                pw.variable.redoAvailable = True
                pw.variable.setClearButtonEnabled(True)
                pw.setText(name)
                dlg.addWidget(pw)
                dlg.adjustSize()

                if dlg.exec() == 0:
                    return

                newName = pw.text()

                if len(newName.strip()) == 0 or newName == name:
                    return

                columns[ndx] = newName
                self._dataModel_._modelData_.columns = columns
                self._dataModel_._updateColumnHeaders_()

                self.sig_valueChanged.emit()

    @Slot()
    def _slot_setCategorical(self):
        if (
            not isinstance(self._dataModel_, TabularDataModel)
            or not isinstance(self._dataModel_._modelData_, (pd.DataFrame, pd.Series))
            ):
            return

        if (
            isinstance(self._dataModel_._modelData_, pd.Series)
            and not isinstance(self._dataModel_._modelData_.dtype, pd.CategoricalDtype)
            ):
            self._dataModel_._.modelData_ = self._dataModel_._.modelData_.astype("category")

        else:
            if len(self._nonCategoricalColumnIndexes_):
                colNames = [self._dataModel_._modelData_.columns[x] for x in self._nonCategoricalColumnIndexes_]
                for colName in colNames:
                    self._dataModel_._modelData_[colName] = self._dataModel_._modelData_[colName].astype("category")

        self._nonCategoricalColumnIndexes_.clear()

        self.selectedColumnIndex = None
        self.sig_valueChanged.emit()


    @Slot()
    def _slot_unsetCategorical(self):
        if (
            not isinstance(self._dataModel_, TabularDataModel)
            or not isinstance(self._dataModel_._modelData_, (pd.DataFrame, pd.Series))
            ):
            return

        if (
            isinstance(self._dataModel_._modelData_, pd.Series)
            and isinstance(self._dataModel_._modelData_.dtype, pd.CategoricalDtype)
            ):
            dataDtype = self._dataModel_._.modelData_.cat.categories.dtype
            self._dataModel_._.modelData_ = self._dataModel_._.modelData_.astype(dataDtype)

        elif len(self._categoricalColumnIndexes_):
            colNames = [self._dataModel_._modelData_.columns[x] for x in self._categoricalColumnIndexes_]
            for colName in colNames:
                dataDtype = self._dataModel_._modelData_[colName].cat.categories.dtype
                self._dataModel_._modelData_[colName] = self._dataModel_._modelData_[colName].astype(dataDtype)

        self._categoricalColumnIndexes_.clear()
        self.selectedColumnIndex = None
        self.sig_valueChanged.emit()

    @Slot()
    def _slot_toggleCategories(self):
        if len(self._categoricalColumnIndexes_):
            self._slot_unsetCategorical()

        if len(self._nonCategoricalColumnIndexes_):
            self._slot_setCategorical()

    @Slot(QtCore.QPoint)
    @safewrapper
    def slot_verticalHeaderContextMenuRequested(self, pos):
        if len(self.selectedRowIndexes) == 0:
            self.selectedRowIndex = self.tableView.rowAt(pos.x())
        else:
            self.selectedRowIndex = None

        cm = QtWidgets.QMenu("Row Menu", self.tableView)
        copyColumnTitleAction = cm.addAction("Copy row name")
        copyColumnTitleAction.setIcon(guiutils.getIcon("edit-copy"))
        copyColumnTitleAction.triggered.connect(self.slot_copyRowName)

        resizeRowToContentsAction = cm.addAction("Resize to contents")
        resizeRowToContentsAction.setIcon(guiutils.getIcon("resizerow"))
        resizeRowToContentsAction.triggered.connect(self.slot_resizeSelectedRowsToContents)

        resizeAllRowsToContextAction = cm.addAction("Resize All Rows To Contents")
        resizeAllRowsToContextAction.setIcon(guiutils.getIcon("resizerow"))

        resizeAllRowsToContextAction.triggered.connect(self.slot_resizeAllRowsToContents)

        cm.exec(self.tableView.mapToGlobal(pos))

    @Slot()
    @safewrapper
    def slot_copyColumnName(self):
        quote = bool(QtWidgets.QApplication.keyboardModifiers() & QtCore.Qt.ShiftModifier)
        ret = ""
        if len(self.selectedColumnIndexes):
            ret = self.getColumnNames(self.selectedColumnIndexes, quoted=quote)

        elif isinstance(self.selectedColumnIndex, int):
            ret = self.getColumnNames(self.selectedColumnIndex, quoted=quote)

        else:
            self.selectedColumnIndex = None
            return

        self.selectedColumnIndex = None
        QtWidgets.QApplication.instance().clipboard().setText(ret)

    @Slot()
    @safewrapper
    def slot_copyRowName(self):
        quote = bool(QtWidgets.QApplication.keyboardModifiers() & QtCore.Qt.ShiftModifier)
        ret = ""
        if len(self.selectedRowIndexes):
            ret = self.getRowNames(self.selectedRowIndexes, quoted = quote)

        elif isinstance(self.selectedRowIndex, int):
            ret = self.getRowNames(self.selectedRowIndex, quoted = quote)

        else:
            self.selectedRowIndex = None
            return

        self.selectedRowIndex = None
        QtWidgets.QApplication.instance().clipboard().setText(ret)

    def getRowNames(self, ndx: int | typing.Sequence[int] | None = None,
                    quoted: bool=False, sep: str = "\t", asList: bool=False):
        if ndx is None:
            ndx = range(self.tableView.model().rowCount())

        elif isinstance(ndx, int):
            ndx = [ndx]

        elif isinstance(ndx, (list, tuple)):
            if len(ndx) == 0:
                ndx = range(self.tableView.model().rowCount())
            elif not all(isinstance(v, int) for v in ndx):
                raise TypeError(f"Invalid row indices specified. Expecting int, sequence of int or None; instead, got {ndx}")
        else:
            raise TypeError(f"Invalid row indices specified. Expecting int, sequence of int or None; instead, got {ndx}")

        if __has_PySide6__:
            values = [self.tableView.model().headerData(k, QtCore.Qt.Vertical) for k in ndx]
        else:
            values = [self.tableView.model().headerData(k, QtCore.Qt.Vertical).value() for k in ndx]

        # link = ", "
        if len(values) == 1:
            ret = f"'{values[0]}'" if quoted else values[0]

            if asList:
                ret = [ret]

        else:
            ret = [f"'{v}'" for v in values] if quoted else values
            if not asList:
                ret = sep.join(ret)

        return ret

    def getColumnNames(self, ndx: int | typing.Sequence[int] | None = None,
                    quoted: bool = False, sep: str = ", ", asList: bool = False):
        if ndx is None:
            ndx = range(self.tableView.model().columnCount())

        elif isinstance(ndx, int):
            ndx = [ndx]

        elif isinstance(ndx, (list, tuple)):
            if len(ndx) == 0:
                ndx = range(self.tableView.model().columnCount())

            elif not all(isinstance(v, int) for v in ndx):
                raise TypeError(f"Invalid row indices specified. Expecting int, sequence of int or None; instead, got {ndx}")
        else:
            raise TypeError(f"Invalid row indices specified. Expecting int, sequence of int or None; instead, got {ndx}")

        if __has_PySide6__:
            values = [self.tableView.model().headerData(k, QtCore.Qt.Horizontal) for k in ndx]
        else:
            values = [self.tableView.model().headerData(k, QtCore.Qt.Horizontal).value() for k in ndx]
        # link = ", "
        if len(values) == 1:
            ret = f"'{values[0]}'" if quoted else values[0]
            if asList:
                ret = [ret]
        else:
            ret = [f"'{v}'" for v in values] if quoted else values
            if not asList:
                ret = sep.join(ret)

        return ret

    # @Slot()
    # def _slot_sendToExternalEditor(self):
    #     # NOTE: 2026-06-11 09:51:56
    #     # this is to update the external editor when parts of the row have changed
    #     # BUG 2026-06-11 10:39:20 FIXME
    #     from core import datatypes
    #     if self._readOnly_:
    #         return
    #
    #     model = self.tableView.model()
    #
    #     if (
    #         # hasattr(model, "_modelData_") and datatypes.is_iterable(model._modelData_)
    #         hasattr(self._editItemDelegate_, "_currentModelIndex_")
    #         and isinstance(self._editItemDelegate_._currentModelIndex_, QtCore.QModelIndex)
    #         and hasattr(self._editItemDelegate_, "_externalDataEditor_")
    #         and isinstance(self._editItemDelegate_._externalDataEditor_, QtWidgets.QWidget)
    #         and hasattr(self._editItemDelegate_._externalDataEditor_, "setValue")
    #         ):
    #
    #         # print(f"{self.__class__.__name__}._slot_sendToExternalEditor: self._currentModelIndex_ = {self._currentModelIndex_}, self._externalDataEditor_: {self._externalDataEditor_}")
    #         model = self._editItemDelegate_._currentModelIndex_.model()
    #         # print(f"\t-> had _modelData_: {hasattr(model, '_modelData_')}, is iterable({datatypes.is_iterable(model._modelData_)})")
    #         if (
    #             hasattr(model, "_modelData_")
    #             and datatypes.is_iterable(model._modelData_)
    #             ):
    #             row = self._editItemDelegate_._currentModelIndex_.row()
    #             # print(model._modelData_[row])
    #             self._editItemDelegate_._externalDataEditor_.setValue(model._modelData_[row])


    # @Slot(int,int,int)
    # def _slot_rowsPopulated(self, start:int, fetched:int, total:int):
    #     print(f"{self.__class__.__name__} fetched rows: {start}...{fetched}/{total}")
    #
    # @Slot(int,int,int)
    # def _slot_columnsPopulated(self, start:int, fetched:int, total:int):
    #     print(f"{self.__class__.__name__} fetched columns: {start}...{fetched}/{total}")

    @Slot()
    @safewrapper
    def slot_resizeSelectedRowsToContents(self):
        if not isinstance(self.selectedRowIndex, int):
            return

        with qtutils.SignalBlocker(self.tableView.verticalHeader()):
            if len(self.tableView.selectionModel().selectedRows()) > 1:
                row_indices = [ndx.row() for ndx in self.tableView.selectionModel().selectedColumns()]

                for ndx in row_indices:
                    sizeHint = max([self.tableView.sizeHintForRow(ndx), self.tableView.verticalHeader().sectionSizeHint(ndx)])
                    #sizeHint = self.tableView.horizontalHeader().sectionSizeHint(ndx)
                    self.tableView.verticalHeader().resizeSection(ndx, sizeHint)

            else:
                sizeHint = max([self.tableView.sizeHintForRow(self.selectedRowIndex), self.tableView.verticalHeader().sectionSizeHint(self.selectedRowIndex)])
                #sizeHint = self.tableView.horizontalHeader().sectionSizeHint(self.selectedColumnIndex)
                self.tableView.verticalHeader().resizeSection(self.selectedRowIndex, sizeHint)

    @Slot()
    @safewrapper
    def slot_resizeSelectedColumnsToContents(self):
        if not isinstance(self.selectedColumnIndex, int):
            return

        with qtutils.SignalBlocker(self.tableView.horizontalHeader()):
            if len(self.tableView.selectionModel().selectedColumns()) > 1:
                col_indices = [ndx.column() for ndx in self.tableView.selectionModel().selectedColumns()]

                for ndx in col_indices:
                    sizeHint = max([self.tableView.sizeHintForColumn(ndx), self.tableView.horizontalHeader().sectionSizeHint(ndx)])
                    #sizeHint = self.tableView.horizontalHeader().sectionSizeHint(ndx)
                    self.tableView.horizontalHeader().resizeSection(ndx, sizeHint)

            else:
                sizeHint = max([self.tableView.sizeHintForColumn(self.selectedColumnIndex), self.tableView.horizontalHeader().sectionSizeHint(self.selectedColumnIndex)])
                #sizeHint = self.tableView.horizontalHeader().sectionSizeHint(self.selectedColumnIndex)
                self.tableView.horizontalHeader().resizeSection(self.selectedColumnIndex, sizeHint)

    @Slot()
    def slot_insertRowAbove(self):
        model = self.tableView.model()
        if not isinstance(model, TabularDataModel) or not model.canAlterRows:
            return

        modelIndexes = self.tableView.selectedIndexes()
        index = modelIndexes[0]
        row = index.row()
        newObj = self._proposeNewRowObject_(row)
        if model.insertModelRow(row, newObj, QtCore.QModelIndex()):
            self._data_ = model._modelData_
            self.sig_dataChanged.emit()

    @Slot()
    def slot_insertRowBelow(self):
        model = self.tableView.model()
        if not isinstance(model, TabularDataModel) or not model.canAlterRows:
            return

        modelIndexes = self.tableView.selectedIndexes()
        index = modelIndexes[-1]
        row = index.row()+1
        newObj = self._proposeNewRowObject_(index.row())
        if model.insertModelRow(row, newObj, QtCore.QModelIndex()):
            self._data_ = model._modelData_
            self.sig_dataChanged.emit()

    @Slot()
    def slot_insertRow(self):
        model = self.tableView.model()
        if not isinstance(model, TabularDataModel) or not model.canAlterRows:
            return

        row = model.rowCount()

        # if row < model.rowCount():
        #     row = row+1

        # NOTE: 2026-12-30 23:59:43 FIXME
        # below, row_value (2nd parameter) is passed as None
        # but the tabular data model will create an instance of
        # the appropriate type given the model data
        #
        # The problem is that when model data is a standard list, the type
        # homogeneity of its elements is not guaranteed.
        #
        # This is where self._proposeNewRowObject_ comes in play, covering
        # the almost general case of POD scalar values and Quantity objects
        #
        # Special cases are handled by the tabular data model via its
        # _insertDataRow_ method
        #
        newObj = self._proposeNewRowObject_(row-1)
        if model.insertModelRow(row, newObj, QtCore.QModelIndex()):
            self._data_ = model._modelData_
            self.sig_dataChanged.emit()

    @Slot(object, int, bool)
    def slot_dataRowReceived(self, obj:object, index: int, insert: bool):
        model = self.tableView.model()
        if not isinstance(model, TabularDataModel):
            return

        if index >= len(model.rowCount()):
            index = model.rowCount()
            insert = True

        if obj is None:
            if index == model.rowCount():
                obj = self._proposeNewRowObject_(index-1)
            else:
                obj = self._proposeNewRowObject_(index)


        if (
            insert
            and model.insertModelRow(index, obj, QtCore.QModelIndex())
            ):
            self._data_ = model._modelData_
            self.sig_dataChanged.emit()

    @Slot()
    def slot_removeRow(self):
        # BUG 2026-06-12 23:33:37 FIXME
        # when removing intermediate rows the vertical header does NOT update its sections
        # to reflect the reduced number of rows
        # see BUG 2026-06-12 23:32:29 in gui.itemmodels.tabulardatamodel.TabularDataModel
        #
        model = self.tableView.model()
        if not isinstance(model, TabularDataModel) or not model.canAlterRows:
            return

        modelIndexes = self.tableView.selectedIndexes()
        if len(modelIndexes) == 0:
            row = model._modelDataRows_ - 1
        else:
            row = modelIndexes[-1].row()

        # print(f"{self.__class__.__name__}.slot_removeRow -> row = {row}")
        if model.removeRow(row, QtCore.QModelIndex()):
            self._data_ = model._modelData_
            self.sig_dataChanged.emit()

    @Slot()
    @safewrapper
    def slot_copySelection(self):
        # TODO: 2025-05-24 22:56:56
        # copy data from the actual data, not the model's representation!
        # i.e. if it's a Quantity, then return a Quantity, etc

        quote = bool(QtWidgets.QApplication.keyboardModifiers() & QtCore.Qt.ShiftModifier)
        withHeaders = bool(QtWidgets.QApplication.keyboardModifiers() & QtCore.Qt.AltModifier)
        commasep = bool(QtWidgets.QApplication.keyboardModifiers() & QtCore.Qt.ControlModifier)

        colsep = ", " if commasep else "\t"

        modelIndexes = self.tableView.selectedIndexes()

        if len(modelIndexes) == 0:
            return

        # TODO: 2025-05-24 22:53:10
        # 1) group modelIndexes by row
        # 2) in each row group, sort model indexes by column
        # 3) if smallest column is > 0, fill in with "\t" or ","
        # OR:
        # use the logic in withHeaders branch, below

        minRow = minCol = 0
        # don't delete - may be useful later?
        # minCol = min([m.column() for m in modelIndexes])
        # maxCol = max([m.column() for m in modelIndexes])
        # minRow = min([m.row() for m in modelIndexes])
        # maxRow = max([m.row() for m in modelIndexes])

        selected_text = []
        previous = modelIndexes[0]
        #selected_text.append(self._dataModel_.data(previous).toString())

        if __has_PySide6__:
            data = str(self._dataModel_.data(previous, QtCore.Qt.EditRole))
        else:
            data = str(self._dataModel_.data(previous, QtCore.Qt.EditRole).value())

        if quote:
            data = f"'{data}'"

        if withHeaders:
            # preallocate column & row names

            minCol = min([m.column() for m in modelIndexes])
            maxCol = max([m.column() for m in modelIndexes])
            minRow = min([m.row() for m in modelIndexes])
            maxRow = max([m.row() for m in modelIndexes])

            rowTexts = np.full((maxRow-minRow+2, maxCol-minCol+2), " ", dtype=object)

            column = previous.column()
            row = previous.row()

            colNdx = column-minCol+1
            rowNdx = row-minRow+1

            rowTexts[0,colNdx] = self.getColumnNames(column)

            rowTexts[rowNdx,0] = self.getRowNames(row)

            rowTexts[rowNdx,colNdx] = data

            for modelIndex in modelIndexes[1:]:
                if __has_PySide6__:
                    data = str(self._dataModel_.data(modelIndex, QtCore.Qt.EditRole))
                else:
                    data = str(self._dataModel_.data(modelIndex, QtCore.Qt.EditRole).value())

                if quote:
                    data = f"'{data}'"

                row = modelIndex.row()
                rowNdx = row-minRow+1
                col = modelIndex.column()
                colNdx = col-minCol+1

                if col != previous.column():
                    rowTexts[0,colNdx] = self.getColumnNames(col)

                if row != previous.row():
                    rowTexts[rowNdx,0] = self.getRowNames(row)

                rowTexts[rowNdx,colNdx] = data

                previous = modelIndex

            for r_ in range(rowTexts.shape[0]):
                selected_text.append(colsep.join(rowTexts[r_,:]))
                selected_text.append("\n")

        else:
            selected_text.append(data)

            for modelIndex in modelIndexes[1:]:
                if __has_PySide6__:
                    data = str(self._dataModel_.data(modelIndex, QtCore.Qt.EditRole))
                else:
                    data = str(self._dataModel_.data(modelIndex, QtCore.Qt.EditRole).value())

                if quote:
                    data = f"'{data}'"

                row = modelIndex.row()
                col = modelIndex.column()

                if row != previous.row():
                    selected_text.append("\n")

                elif col != previous.column():
                    selected_text.append(colsep)

                selected_text.append(data)

                previous = modelIndex

        QtGui.QGuiApplication.clipboard().setText("".join(selected_text))

    @Slot(QtCore.QPoint)
    @safewrapper
    def slot_tableContextMenuRequested(self, pos):
        #print("table_context_menu at pos %s" % pos)

        cm = QtWidgets.QMenu("Cell menu", self.tableView)
        copySelectedAction = cm.addAction("Copy")
        copySelectedAction.setIcon(guiutils.getIcon("edit-copy"))
        copySelectedAction.triggered.connect(self.slot_copySelection)

        if not self.readOnly:
            model = self.tableView.model()
            rowEntity = "row"
            if isinstance(model, TabularDataModel) and model.canAlterRows:
                if (hasattr(model._modelData_, "allowed_contents")
                    and isinstance(model._modelData_.allowed_contents, typing.Sequence)):
                    if len(model._modelData_.allowed_contents) == 1:
                        rowEntity = f"{model._modelData_.allowed_contents[0].__name__ if isinstance (model._modelData_.allowed_contents[0], type) else type(model._modelData_.allowed_contents[0]).__name__} object"

                    elif len(model._modelData_.allowed_contents) > 1:
                        rowEntity = f"object ({', '.join([c.__name__ if isinstance(c, type) else type(c).__name__ for c in model._modelData_.allowed_contents])})"
                        # rowEntity = f"object ({', '.join(list(map(lambda c: c.__name__ if isinstance(c, type) else type(c).__name__)))})"

                selectedIndexes = self.tableView.selectedIndexes()

                if len(model._modelData_) == 0:
                    insertActionName = "Add"
                else:
                    insertActionName = "Append"

                insertRowAction = cm.addAction(f"{insertActionName} {rowEntity}")
                insertRowAction.setIcon(guiutils.getIcon("insert-table-row"))
                insertRowAction.triggered.connect(self.slot_insertRow)

                if len(selectedIndexes) >0: # implies len(modelData) == 0
                    insertActionName = "Insert"
                    insertRowAboveSelectedAction = cm.addAction(f"{insertActionName} {rowEntity} Above")
                    insertRowAboveSelectedAction.setIcon(guiutils.getIcon("insert-table-row"))
                    insertRowAboveSelectedAction.triggered.connect(self.slot_insertRowAbove)
                    insertRowBelowSelectedAction = cm.addAction(f"{insertActionName} {rowEntity} Below")
                    insertRowBelowSelectedAction.setIcon(guiutils.getIcon("insert-table-row"))
                    insertRowBelowSelectedAction.triggered.connect(self.slot_insertRowBelow)

                if len(selectedIndexes):
                    removeRowAction = cm.addAction(f"Remove {rowEntity}")
                    removeRowAction.setIcon(guiutils.getIcon("delete-table-row"))
                    removeRowAction.triggered.connect(self.slot_removeRow)

        cm.popup(self.tableView.mapToGlobal(pos), copySelectedAction)

    @property
    def decimals(self) -> int | None:
        r"""Number of decimals used for displaying/editing floating point data.

    This value includes the decimals separator, and is used only when using a
    PythonItemDelegate object as item delegate.

    A value of None indicates that the Qt default is being used (3).

    """
        return self._decimals_

    @decimals.setter
    def decimals(self, val: int | None = None):
        if isinstance(val, int) and val >= 0:
            self._decimals_ = val
        else:
            self._decimals_ = None

        self.tableView.decimals = self._decimals_

        if isinstance(self._dataModel_, TabularDataModel):
            self._dataModel_.decimals = self._decimals_

        if isinstance(self._editItemDelegate_, PythonItemDelegate):
            self._editItemDelegate_.decimals = self._decimals_

    @property
    def useInlineArrayEditor(self) -> bool:
        return self._useInlineArrayEditor_

    @useInlineArrayEditor.setter
    def useInlineArrayEditor(self, val: bool):
        self._useInlineArrayEditor_ = val is True
        self._editItemDelegate_.useInlineArrayEditor = self._useInlineArrayEditor_

    @property
    def dataModel(self) -> QtCore.QAbstractTableModel:
        r"""Access the underlying data model used by self.tableView; alias to self.model"""
        return self._dataModel_

    @property
    def itemDelegate(self) -> QtWidgets.QStyledItemDelegate:
        r"""The styled item delegate used to edit the table cells"""
        return self._editItemDelegate_
