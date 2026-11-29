# $Id: objectviewwidget.py $
# SPDX-FileCopyrightText: 2023 Cezar M. Tigaret <cezar.tigaret@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-License-Identifier: LGPL-2.1-or-later

r"""ObjectView widget to wrap ObjectView in Ui delegates
"""

#### BEGIN core python modules
from __future__ import print_function  # noqa

import os, sys, warnings, types, traceback, itertools, inspect # noqa
import typing, dataclasses #, numbers
#### END core python modules

#### BEGIN 3rd party modules
# import qtpy
from qtpy import (QtCore, QtGui, QtWidgets) #, QtXml, QtSvg, QtNetwork, )
from qtpy.QtCore import (Signal, Slot) # , Property,)
__has_PySide6__ = False
__has_PyQt6__ = False
__has_sip__ = False
if os.environ["QT_API"] == "pyside6":
    __has_PySide6__ = True
    import PySide6  # noqa: F401
    # from PySide6 import Shiboken
    # from PySide6.QtCore import (Signal, Slot, Property,)
    # from PySide6.QtUiTools import loadUiType # -- A-HA!
    QAction = QtGui.QAction
    QActionGroup = QtGui.QActionGroup
    QShortcut = QtGui.QShortcut
else:
    if os.environ["QT_API"] == "pyqt6":
        __has_PyQt6__ = True

    # from qtpy import sip
    # from qtpy.uic import loadUiType
    QAction = QtWidgets.QAction
    QActionGroup = QtWidgets.QActionGroup
    QShortcut = QtWidgets.QShortcut
    __has_sip__ = True

# from pyqtgraph import (DataTreeWidget, TableWidget, )

import neo

if neo.__version__ >= '0.13.0':
    from neo.core.objectlist import ObjectList as NeoObjectList  # noqa: F401
import quantities as pq  # noqa: I001
import numpy as np
import pandas as pd
import vigra  # noqa: F401
#### END 3rd party modules

#### BEGIN pict.core modules
# import core.datatypes
from core.triggerprotocols import TriggerProtocol
from core.triggerevent import (TriggerEvent, TriggerEventType)  # noqa: F401

from core.datasignal import (DataSignal, IrregularlySampledDataSignal)  # noqa: F401
from core import qtutils
from core.prog import (safewrapper, scipywarn)  # noqa: F401
from core.sysutils import adapt_ui_path

from core.traitcontainers import (DataBag, DataBagTraitsObserver,)  # noqa: F401
from core.scipyendataclasses import ScipyenDataclass
from core.scipyen_config import markConfigurable
from core import bgbridge
from core import taxonbridge

#### END pict.core modules

# ### BEGIN imaging
from imaging.axiscalibration import AxesCalibration
from imaging.scandata import (ScanData, AnalysisUnit)
# ### END   imaging


from ephys import ephys_protocol

#### BEGIN pict.gui modules
# from gui.scipyenviewer import ScipyenViewer #, ScipyenFrameViewer
from gui import quickdialog
from gui.pictgui import WorkerThread
# from gui.widgets.objectview import ObjectView
from gui.itemmodels.roles import *
from gui.itemmodels.datatree import objectnode as onode
#### END pict.gui modules

if "darwin" in sys.platform:
    altKeyDescr = "<Option>"
    ctrlKeyDescr = "<Command>"
else:
    altKeyDescr = "<ALT>"
    ctrlKeyDescr = "<CTRL>"

__module_path__ = os.path.abspath(os.path.dirname(__file__))
__ui_path__ = adapt_ui_path(__module_path__, "objectviewwidget.ui")

__module_name__ = os.path.splitext(os.path.basename(__file__))[0]

try:
    from gui.widgets.objectviewwidget_ui import Ui_ObjectViewWidget
except:  # noqa: E722
    Ui_ObjectViewWidget, _ = loadUiType(__ui_path__)

class ObjectViewWidget(QtWidgets.QWidget, Ui_ObjectViewWidget):
    r"""Wraps ObjectView in na widget suitable for delegates in other Scipyen's
    item views

    This avoids using ObjectInspector.

    For standalone object inspection use ObjectInspector.

    WARNING: Cooked-up class, replicating most code from ObjectInspector
        (without QMainWindow-related stuff) ; expect bugs!

"""
    sig_itemDoubleClicked = Signal(QtGui.QStandardItem, name="sig_itemDoubleClicked")
    sig_dataChanged = Signal(QtCore.QModelIndex, QtCore.QModelIndex, name="sig_dataChanged")
    sig_modelDataChanged = Signal(name = "sig_modelDataChanged")
    sig_introspectionToggled = Signal(bool, name = "sig_introspectionToggled")
    sig_showValuesOnlyToggled = Signal(bool, name="sig_showValuesOnlyToggled")
    sig_showCallablesToggled = Signal(bool, name="sig_showCallablesToggled")
    sig_showPrivateMembersToggled = Signal(bool, name="sig_showPrivateMembersToggled")
    sig_inlineTablesToggled = Signal(bool, name="sig_inlineTablesToggled")
    sig_setReadOnly = Signal(bool, name="sig_setReadOnly")
    _sig_setTreeViewData_ = Signal(dict, name="_sig_setTreeViewData_")

    viewer_for_types = { # noqa
        dict:99,
        list:99,
        tuple:99,
        types.TracebackType:99,
        pd.DataFrame:0,
        pd.Series:0,
        pd.Index:0,
        neo.core.dataobject.DataObject:0,
        pq.Quantity:0,
        np.ndarray:0,
        AnalysisUnit:0,
        AxesCalibration:0,
        ScanData:0,
        TriggerProtocol:0,
        types.SimpleNamespace:0,
        ScipyenDataclass:0,
        object: 0
        }

    read_only_types = (
        bgbridge.BrainGlobeAtlas,
        bgbridge.Structure,
        taxonbridge.Taxon,
        ephys_protocol.ElectrophysiologyProtocol,
        bytes,
        bytearray
        )

    view_action_name="Tree"

    def __init__(self, parent: QtWidgets.QMainWindow | None = None, **kwargs) -> None:
        super().__init__(parent=parent)
        super(Ui_ObjectViewWidget, self).__init__()
        self._readOnly_: bool = kwargs.get("readOnly", True)
        self._showPrivateMembers_: bool = kwargs.get("showPrivate", False)
        self._showIntrospection_: bool = kwargs.get("introspect", False)
        self._showCallables_: bool = kwargs.get("showCallables", False)
        self._showValuesOnly_: bool = kwargs.get("showValuesOnly", True)
        self._showInlineTables_ = kwargs.get("showInlineTables", False)
        # self._useTableEditor_ = kwargs.get("useTableEditor", False)

        predicate = kwargs.get("predicate", None)
        if inspect.isfunction(predicate):
            if not self._showCallables_:
                self.predicate = lambda x: predicate(x) and not inspect.ismethod(x)
            else:
                self.predicate = predicate
        else:
            if not self._showCallables_:
                self.predicate = lambda x: not inspect.ismethod(x)
            else:
                self.predicate = None

        autoResizeColumns = kwargs.pop("autoResizeColumns", {0,1})
        assert (isinstance(autoResizeColumns, set) and all((isinstance(v, int) and v in range(3)) for v in autoResizeColumns)), f"Invalid value for 'autoResizeColumns'; expecting a set of ints, each in range(3); instead, got {autoResizeColumns}"
        self.autoResizeColumns: set[int] = kwargs.pop("autoResizeColumns", set())

        # NOTE: 2026-09-25 14:35:25
        # consider dropping this
        self._useProxyModel_ = kwargs.pop("useSortingProxy", False)

        self._supportedTypes_ = tuple(self.viewer_for_types.keys()) + self.read_only_types

        self._data_ = None
        self._obj_cache_ = []
        self._cache_index_ = 0

        self._top_title_ = ""
        self._winTitle_ = "ObjectView"
        self._docTitle_ = ""

        self._dataTypeStr_ = None

        self._subselections_ = []

        self._obj_to_view_ = (dataclasses.MISSING, "")

        predicate = kwargs.get("predicate", None)

        if inspect.isfunction(predicate):
            if not self._showCallables_:
                self.predicate = lambda x: predicate(x) and not inspect.ismethod(x)
            else:
                self.predicate = predicate
        else:
            if not self._showCallables_:
                self.predicate = lambda x: not inspect.ismethod(x)
            else:
                self.predicate = None

        self._configureUI_()

    def _configureUI_(self):
        self.setupUi(self)
        self.objectView.readOnly = self._readOnly_
        self.objectView.sig_showValuesOnlyToggled.connect(self.sig_showValuesOnlyToggled)
        self.objectView.sig_showCallablesToggled.connect(self.sig_showCallablesToggled)
        self.objectView.sig_showPrivateMembersToggled.connect(self.sig_showPrivateMembersToggled)
        self.objectView.sig_introspectionToggled.connect(self.sig_introspectionToggled)
        self.objectView.sig_inlineTablesToggled.connect(self.sig_inlineTablesToggled)
        self.objectView.sig_setReadOnly.connect(self.sig_setReadOnly)
        self.objectView.sig_modelDataChanged.connect(self.sig_modelDataChanged)

        self.refreshToolButton.clicked.connect(self.slot_refreshDataDisplay)
        self.collapseAllToolButton.clicked.connect(self.objectView.slot_collapseAll)
        self.expandAllToolButton.clicked.connect(self.objectView.slot_expandAll)
        self.resizeColumnsToolButton.clicked.connect(self.objectView.slot_resizeFitColumns)

        self.inlineTablesToolButton.setChecked(self._showInlineTables_ is True)
        self.inlineTablesToolButton.toggled.connect(self.slot_setInlineTables)
        self.introspectToolButton.setChecked(self._showIntrospection_ is True)
        self.introspectToolButton.toggled.connect(self.slot_showIntrospect)

        self.valuesOnlyToolButton.setChecked(self._showValuesOnly_ is True)
        self.valuesOnlyToolButton.toggled.connect(self.slot_showValuesOnly)
        self.showCallablesToolButton.setChecked(self._showValuesOnly_ is True)
        self.showCallablesToolButton.toggled.connect(self.slot_showCallables)
        self.showPrivateToolButton.setChecked(self._showPrivateMembers_ is True)
        self.showPrivateToolButton.toggled.connect(self.slot_showPrivateMembers)

        for w in (self.valuesOnlyToolButton, self.showCallablesToolButton,
                  self.showPrivateToolButton):
            w.setEnabled(self.introspectToolButton.isChecked())

        self.goFirstToolButton.clicked.connect(self.slot_goFirst)
        self.goFirstToolButton.setEnabled(False)

        self.goBackToolButton.clicked.connect(self.slot_goBack)
        self.goBackToolButton.setEnabled(False)

        self.goNextToolButton.clicked.connect(self.slot_goNext)
        self.goNextToolButton.setEnabled(False)

        self.setEditableToolButton.setChecked(not self._readOnly_)

        if self._readOnly_:
            self.setEditableToolButton.setIcon(QtGui.QIcon.fromTheme("object-locked"))
            self.setEditableToolButton.setToolTip("Editing disabled; toggle to enable")

        else:
            self.setEditableToolButton.setIcon(QtGui.QIcon.fromTheme("object-unlocked"))
            self.setEditableToolButton.setToolTip("Editing enabled; toggle to disable")

        self.setEditableToolButton.toggled.connect(self.slot_setEditable)

        self.model = self.objectView.sourceModel
        self.model.sig_modelDataChanged.connect(self.sig_modelDataChanged)
        self._sig_setTreeViewData_.connect(self.objectView.slot_setData)

    @Slot(bool)
    def slot_setReadOnly(self, value: bool):
        self.readOnly = value is True

    @Slot(bool)
    def slot_setEditable(self, value: bool):
        self.readOnly = value is False

    @Slot(bool)
    @safewrapper
    def slot_showCallables(self, value: bool):
        # print(f"{self.__class__.__name__}.slot_showCallables({value})")
        self.showCallables = value is True

    @Slot(bool)
    @safewrapper
    def slot_showValuesOnly(self, value: bool):
        self.showValuesOnly = value is True

    @Slot(bool)
    def slot_showPrivateMembers(self, value: bool):
        self.showPrivateMembers = value is True

    @Slot(bool)
    def slot_showIntrospect(self, value: bool):
        self.showIntrospection = value is True

        if type(self._data_) not in self._supportedTypes_:
            enable = (
                self.showIntrospection
                and onode.introspectable(self._data_)
                )

        else:
            enable = True

        actions = (self.valuesOnlyToolButton,self.showCallablesToolButton,self.showPrivateToolButton)
        with qtutils.SignalBlocker(actions):
            for action in actions:
                action.setEnabled(enable)


    @Slot(bool)
    @safewrapper
    def slot_setInlineTables(self, value: bool):
        self.showInlineTables = value is True

    @Slot()
    def slot_goBack(self):
        self._cache_index_ = self._cache_index_ - 1

        if self._cache_index_ < 0:
            self._cache_index_ = 0

        elif self._cache_index_ >= len(self._obj_cache_):
            self._cache_index_ = len(self._obj_cache_) - 1

        self.goNextToolButton.setEnabled(self._cache_index_ < len(self._obj_cache_)-1)
        self.goBackToolButton.setEnabled(self._cache_index_ > 0)

        worker = WorkerThread(self, self._populateTreeView_)
        worker.signals.signal_Finished.connect(self._slot_treeViewPopulated)
        worker.run()

    @Slot()
    def slot_goFirst(self):
        self._cache_index_ = 0
        self.goNextToolButton.setEnabled(self._cache_index_ < len(self._obj_cache_)-1)
        self.goBackToolButton.setEnabled(self._cache_index_ > 0)
        worker = WorkerThread(self, self._populateTreeView_)
        worker.signals.signal_Finished.connect(self._slot_treeViewPopulated)
        worker.run()

    @Slot()
    def slot_goNext(self):
        self._cache_index_ = self._cache_index_ + 1
        if self._cache_index_ >= len(self._obj_cache_):
            self._cache_index_ = len(self._obj_cache_) - 1

        self.goNextToolButton.setEnabled(self._cache_index_ < len(self._obj_cache_)-1)
        self.goBackToolButton.setEnabled(self._cache_index_ >0)
        worker = WorkerThread(self, self._populateTreeView_)
        worker.signals.signal_Finished.connect(self._slot_treeViewPopulated)
        worker.run()

    def _check_cache_(self, obj:typing.Any, name:str) -> bool:
        if isinstance(obj, np.ndarray):
            for (o,n) in self._obj_cache_:
                if isinstance(o, np.ndarray) and np.all(obj.flatten() == o.flatten()) and name == n:
                    return True
            return False

        elif isinstance(obj, (pd.Index, pd.DataFrame, pd.Series)):
            for (o,n) in self._obj_cache_:
                if isinstance(o, type(obj)) and np.all(obj == o) and name == n:
                    return True
            return False
        else:
            # print(f"{self.__class__.__name__}._check_cache_: obj is a {type(obj).__name__}, name: {name} ({type(name).__name__}))")
            for (o,n) in self._obj_cache_:
                return all(isinstance(o_, np.ndarray) for o_ in (o, obj)) and np.all(obj == o) and name == n

    def _get_cache_index_(self, obj:typing.Any, name:str) -> int | None:
        if isinstance(obj, np.ndarray):
            for k, (o,n) in enumerate(self._obj_cache_):
                if isinstance(o, np.ndarray) and np.all(obj.flatten() == o.flatten()) and name == n:
                    return k
            return
        elif isinstance(obj, (pd.DataFrame, pd.Index, pd.Series)):
            for k, (o,n) in enumerate(self._obj_cache_):
                if isinstance(o, type(obj)) and np.all(obj == o) and name == n:
                    return k
            return
        else:
            if (obj, name) in self._obj_cache_:
                return self._obj_cache_.index((obj, name))

    def setRootName(self, value: str):
        self._top_title_ = value
        if self._cache_index_ >= len(self._obj_cache_):
            self._cache_index_ = len(self._obj_cache_) - 1
        obj, name = self._obj_cache_[self._cache_index_]
        if name != self._top_title_:
            name = self._top_title_
            self._obj_cache_[self._cache_index_] = (obj, name)
        self.objectView.setRootName(value)

    # def _set_data_(self, data:object, predicate=None, *args, **kwargs):
    #     r"""
    #     Displays new data
    #     """
    #     # print(f"{self.__class__.__name__}._set_data_({type(data)},\n\tkwargs = {kwargs})")
    #     self._readOnly_ = kwargs.get("readOnly", False) or isinstance(data, self.read_only_types)
    #
    #     objName = kwargs.pop("name", None)
    #
    #     if inspect.isfunction(predicate):
    #         self.predicate=predicate
    #
    #     if data is not self._data_:
    #         # print("\n\tnew data")
    #         self._data_ = data
    #         self._dataTypeStr_ = type(self._data_).__name__
    #         if isinstance(objName, str) and len(objName.strip()):
    #             self._top_title_ = objName
    #
    #         elif isinstance(self._docTitle_, str) and len(self._docTitle_.strip()):
    #             self._top_title_ = self._docTitle_
    #
    #         else:
    #             self._top_title_ = "/"
    #
    #         if self._check_cache_(self._data_, self._top_title_):
    #             # print(f"\n\tcache: {self._obj_cache_}")
    #             self._cache_index_ = self._get_cache_index_(self._data_, self._top_title_)
    #
    #             if self._cache_index_ is None:
    #                 self._cache_index_ = 0
    #         else:
    #             self._obj_cache_.append((self._data_, self._top_title_))
    #             self._cache_index_ = len(self._obj_cache_)-1 if len(self._obj_cache_) > 0 else 0
    #
    #         for w in (self.goFirstToolButton, self.goBackToolButton):
    #             w.setEnabled(len(self._obj_cache_) > 1)
    #
    #         self.goNextToolButton.setEnabled(len(self._obj_cache_) > 1 and self._cache_index_ < len(self._obj_cache_)-1)
    #
    #         worker = WorkerThread(self, self._populateTreeView_)
    #         worker.signals.signal_Finished.connect(self._slot_treeViewPopulated)
    #         worker.run()
    #
    #     else:
    #         # print(f"\n\nsame data -> objName = {objName}; top title = {self._top_title_}")
    #         if (
    #             isinstance(objName, str)
    #             and len(objName.strip())
    #             and self._top_title_ != objName
    #             ):
    #             self._top_title_ = objName
    #             self.objectView.setRootName(self._top_title_)

    def _populateTreeView_(self):
        if len(self._obj_cache_):
            if self._cache_index_ >= len(self._obj_cache_):
                self._cache_index_ = len(self._obj_cache_) - 1
            obj, name = self._obj_cache_[self._cache_index_]
            if name != self._top_title_:
                name = self._top_title_
                self._obj_cache_[self._cache_index_] = (obj, name)
            # print(f"{self.__class__.__name__}._populateTreeView_: name = {name}")
            self.update_title(doc_title = name, win_title=self._winTitle_)
            what = {"data": obj,
                    "root_title": name,
                    "predicate": self.predicate,
                    "introspect": self.showIntrospection,
                    "showPrivate": self.showPrivateMembers,
                    "valuesOnly": self.showValuesOnly,
                    "callables":self.showCallables,
                    "inlineTables": self.showInlineTables,
                    "readOnly": self.readOnly,
                    }
            # print(f"\n\temit self._sig_setTreeViewData_")
            # NOTE: 2026-09-26 22:22:20
            # connected to objectView.slot_setData
            self._sig_setTreeViewData_.emit(what)

    @Slot()
    def _slot_setInitialAutoExpandNodesLevel(self):
        d = quickdialog.QuickDialog(
            self, "Automatically expand nodes")
        w = quickdialog.SpinBox(d, "Expand to level:")
        w.setMinimum(0)
        w.setMaximum(2)
        w.setValue(self._initialExpandDepth_)
        d.addWidget(w)
        # d.resize(-1,-1)
        d.adjustSize()

        if d.exec():
            val = w.value()
            self.initialExpandDepth = val

    @Slot()
    def _slot_setAutoResizeColumns(self):
        d = quickdialog.QuickDialog(
            self, "Automatically resize columns")
        w = quickdialog.StringInput(d, "Comma-separated column indices:",
                                    allowEmptyString = True)
        # w.setValue(", ".join(list(map(lambda v: f"{v}", self._autoResizeColumns_))))
        w.setValue(", ".join([f"{v}" for v in self._autoResizeColumns_]))

        # d.resize(-1,-1)
        d.adjustSize()

        if d.exec():
            val = w.value()
            if len(val.strip()):
                indices = set(list(map(lambda s: eval(s), val.split(",")))) # noqa
                self.autoResizeColumns = indices

            else:
                self.autoResizeColumns = set()

    @Slot()
    def _slot_treeViewPopulated(self):
        self._slot_update_title() # inherited from ScipyenViewer

    @Slot()
    @safewrapper
    def slot_refreshDataDisplay(self):
        worker = WorkerThread(self, self._populateTreeView_)
        worker.signals.signal_Finished.connect(self._slot_treeViewPopulated)
        worker.run()

    @property
    def readOnly(self: typing.Self) -> bool:
        return self._readOnly_

    @readOnly.setter
    def readOnly(self: typing.Self, val: bool):
        self._readOnly_ = val is True
        with qtutils.SignalBlocker((self.setEditableToolButton, self.objectView)):
            if self._readOnly_:
                self.setEditableToolButton.setIcon(QtGui.QIcon.fromTheme("object-locked"))
                self.setEditableToolButton.setToolTip("Editing disabled; toggle to enable")

            else:
                self.setEditableToolButton.setIcon(QtGui.QIcon.fromTheme("object-unlocked"))
                self.setEditableToolButton.setToolTip("Editing enabled; toggle to disable")

        self.objectView.readOnly = self._readOnly_

    @property
    def showPrivateMembers(self) -> bool:
        return self._showPrivateMembers_

    @markConfigurable("ShowPrivateMembers", trait_notifier = True)
    @showPrivateMembers.setter
    def showPrivateMembers(self, value: bool):
        self._showPrivateMembers_ = value is True
        if self.model.showPrivateMembers != self._showPrivateMembers_:
            self.model.showPrivateMembers = self._showPrivateMembers_
            if self.model.modelData is not None:
                self.slot_refreshDataDisplay()
        with qtutils.SignalBlocker((self.showPrivateToolButton, self.objectView)):
            self.showPrivateToolButton.setChecked(self._showPrivateMembers_)

    @property
    def showIntrospection(self) -> bool:
        return self._showIntrospection_

    @markConfigurable("IntrospectObjects", trait_notifier = True)
    @showIntrospection.setter
    def showIntrospection(self, value: bool):
        self._showIntrospection_ = value is True
        if self.model.showIntrospection != self._showIntrospection_:
            self.model.showIntrospection = self._showIntrospection_
            if self.model.modelData is not None:
                self.slot_refreshDataDisplay()
        with qtutils.SignalBlocker(
            (
                self.introspectToolButton,
                self.showCallablesToolButton,
                self.valuesOnlyToolButton,
                self.showPrivateToolButton,
                self.objectView
                )
            ):
            self.introspectToolButton.setChecked(self._showIntrospection_)
            for w in (
                self.showCallablesToolButton,
                self.valuesOnlyToolButton,
                self.showPrivateToolButton,
                ):
                w.setEnabled(value is True)

    @property
    def showValuesOnly(self) -> bool:
        return self._showValuesOnly_

    @markConfigurable("ShowValuesOnly", trait_notifier = True)
    @showValuesOnly.setter
    def showValuesOnly(self, val: bool):
        self._showValuesOnly_ = val is True
        if self.model.showValuesOnly != self._showValuesOnly_:
            self.model.showValuesOnly = val is True
            if self.model.modelData is not None:
                self.slot_refreshDataDisplay()

        with qtutils.SignalBlocker((self.valuesOnlyToolButton, self.objectView)):
            self.valuesOnlyToolButton.setChecked(self._showValuesOnly_)

    @property
    def showCallables(self) -> bool:
        return self._showCallables_

    @markConfigurable("ShowCallables", trait_notifier = True)
    @showCallables.setter
    def showCallables(self, value: bool):
        self._showCallables_ = value is True
        with qtutils.SignalBlocker((self.showCallablesToolButton, self.objectView)):
            self.showCallablesToolButton.setChecked(self._showCallables_)

        if self.model.showCallables != self._showCallables_:
            self.model.showCallables = self._showCallables_ is True
            if self.model.modelData is not None:
                self.slot_refreshDataDisplay()

    @property
    def showInlineTables(self) -> bool:
        return self._showInlineTables_

    @markConfigurable("ShowInlineTables", trait_notifier = True)
    @showInlineTables.setter
    def showInlineTables(self, val: bool):
        self._showInlineTables_ = val is True
        with qtutils.SignalBlocker((self.inlineTablesToolButton, self.objectView)):
            self.inlineTablesToolButton.setChecked(self._showInlineTables_)

        if self._data_ is not None and val != self.model.inlineTables:
            self.model.inlineTables = self._showInlineTables_
            if self.model.modelData is not None:
                self.slot_refreshDataDisplay()

    def setValue(self: typing.Self, data:object, predicate=None, *args, **kwargs):
        self.setData(data, predicate, *args, **kwargs)

    def value(self):
        return self._data_

    def setData(self: typing.Self, data, *args, **kwargs):
        objName = kwargs.pop("name", None)
        predicate = kwargs.get("predicate", None)

        if data is not self._data_:
            if inspect.isfunction(predicate):
                if not self._showCallables_:
                    self.predicate = lambda x: predicate(x) and not inspect.ismethod(x)
                else:
                    self.predicate = predicate
            else:
                if not self._showCallables_:
                    self.predicate = lambda x: not inspect.ismethod(x)
                else:
                    self.predicate = None

            self._readOnly_: bool = kwargs.get("readOnly", self._readOnly_)
            self._showPrivateMembers_: bool = kwargs.get("showPrivate", self._showPrivateMembers_)
            self._showIntrospection_: bool = kwargs.get("introspect", self._showIntrospection_)
            self._showCallables_: bool = kwargs.get("showCallables", self._showCallables_)
            self._showValuesOnly_: bool = kwargs.get("showValuesOnly", self._showValuesOnly_)
            self._showInlineTables_ = kwargs.get("showInlineTables", self._showInlineTables_)

            self._data_ = data
            self._dataTypeStr_ = type(self._data_).__name__
            if isinstance(objName, str) and len(objName.strip()):
                self._top_title_ = objName

            elif isinstance(self._docTitle_, str) and len(self._docTitle_.strip()):
                self._top_title_ = self._docTitle_

            else:
                self._top_title_ = "/"

            if self._check_cache_(self._data_, self._top_title_):
                # print(f"\n\tcache: {self._obj_cache_}")
                self._cache_index_ = self._get_cache_index_(self._data_, self._top_title_)

                if self._cache_index_ is None:
                    self._cache_index_ = 0
            else:
                self._obj_cache_.append((self._data_, self._top_title_))
                self._cache_index_ = len(self._obj_cache_)-1 if len(self._obj_cache_) > 0 else 0

            worker = WorkerThread(self, self._populateTreeView_)
            worker.signals.signal_Finished.connect(self._slot_treeViewPopulated)
            worker.run()

        elif(
                isinstance(objName, str)
                and len(objName.strip())
                and self._top_title_ != objName
            ):
            self._top_title_ = objName
            self.objectView.setRootName(self._top_title_)


    @Slot()
    def _slot_treeViewPopulated(self):
        if self._data_ is not None:
            self._slot_update_title()
            blocked_widgets = (self.collapseAllToolButton, self.expandAllToolButton, self.resizeColumnsToolButton,
                            self.inlineTablesToolButton, self.introspectToolButton,
                            self.valuesOnlyToolButton, self.showCallablesToolButton,
                            self.showPrivateToolButton)
            with qtutils.SignalBlocker(blocked_widgets):
                for w in (self.collapseAllToolButton, self.expandAllToolButton, self.resizeColumnsToolButton):
                    w.setEnabled(True)

                self.inlineTablesToolButton.setChecked(self._showInlineTables_ is True)
                self.introspectToolButton.setChecked(self._showIntrospection_ is True)
                self.valuesOnlyToolButton.setChecked(self._showValuesOnly_ is True)
                self.showCallablesToolButton.setChecked(self._showValuesOnly_ is True)
                self.showPrivateToolButton.setChecked(self._showPrivateMembers_ is True)
                self.setEditableToolButton.setChecked(not self._readOnly_)

                for w in (self.valuesOnlyToolButton, self.showCallablesToolButton,
                        self.showPrivateToolButton):
                    w.setEnabled(self.introspectToolButton.isChecked())

                for w in (self.goFirstToolButton, self.goBackToolButton):
                    w.setEnabled(len(self._obj_cache_) > 1)

                self.goNextToolButton.setEnabled(len(self._obj_cache_) > 1 and self._cache_index_ < len(self._obj_cache_)-1)

    @Slot()
    def _slot_update_title(self):
        r"""This here only works when the widget is in its own QMainWindow"""
        if isinstance(self._docTitle_, str) and len(self._docTitle_.strip()):
            self.setWindowTitle(f"{self._docTitle_} - {self._winTitle_}")

        else:
            self.setWindowTitle(self._winTitle_)

    def update_title(self, doc_title: str | None = None,
                     win_title: str | None = None,
                     enforce: bool = False):
        if isinstance(doc_title, str) and len(doc_title.strip()):
            self._docTitle_ = doc_title

        if isinstance(win_title, str) and len(win_title.strip()):
            # user-imposed viewer title
            self._winTitle_ = win_title
            self._custom_viewer_name_ = win_title

        if not isinstance(self._winTitle_, str):
            self._winTitle_ = self.__class__.__name__

        elif len(self._winTitle_.strip()) == 0:
            self._winTitle_ = self.scipyenWindow.applicationName
