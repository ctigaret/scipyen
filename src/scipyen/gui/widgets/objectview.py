# $Id: objectview.py $
# SPDX-FileCopyrightText: 2026 Cezar M. Tigaret <cezar.tigaret@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-License-Identifier: LGPL-2.1-or-later

r"""
New data viewer widget, based on objectmodel
"""
# from __future__ import print_function

import os, sys  # noqa: I001
# import warnings
import types
import traceback
# import itertools
# import inspect
import dataclasses
# import numbers
# import pathlib
# import datetime
# import fractions
# import decimal
# import pkgutil
import typing
# import enum
# import pickle
from functools import (singledispatch, singledispatchmethod, partial, partialmethod)
# from collections import deque
# from dataclasses import MISSING
# import math
# import qtpy
from qtpy import (QtCore, QtGui, QtWidgets) #, QtXml, QtSvg, QtNetwork, )
from qtpy.QtCore import (Signal, Slot) #, Property,)
__has_PySide6__ = False
__has_PyQt6__ = False
# __has_sip__ = False
if os.environ["QT_API"] == "pyside6":
    __has_PySide6__ = True
    # import PySide6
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
    # __has_sip__ = True

# import neo
# if neo.__version__ >= '0.13.0':
#     from neo.core.objectlist import ObjectList as NeoObjectList
# import quantities as pq
# import numpy as np
# import scipy
# import pandas as pd
# import vigra
# ### END 3rd party modules

# from core.workspacefunctions import (validate_varname, user_workspace)
# from core import prog
from core.prog import safewrapper  # noqa: I001
from core import strutils
from core import qtutils

from gui import guiutils
from gui.delegates import PythonItemDelegate
from gui.workspacegui import WorkspaceGuiMixin
from gui.itemmodels.roles import *
from gui.itemmodels.datatree.objectmodel import ObjectModel
from gui import quickdialog

if "darwin" in sys.platform:
    altKeyDescr = "<Option>"
    ctrlKeyDescr = "<Command>"
else:
    altKeyDescr = "<ALT>"
    ctrlKeyDescr = "<CTRL>"

class ObjectView(QtWidgets.QTreeView, WorkspaceGuiMixin):
    sig_itemDoubleClicked = Signal(QtGui.QStandardItem, name="sig_itemDoubleClicked")
    sig_dataChanged = Signal(QtCore.QModelIndex, QtCore.QModelIndex, name="sig_dataChanged")
    sig_modelDataChanged = Signal(name = "sig_modelDataChanged")
    sig_introspectionToggled = Signal(bool, name = "sig_introspectionToggled")
    sig_showValuesOnlyToggled = Signal(bool, name="sig_showValuesOnlyToggled")
    sig_showCallablesToggled = Signal(bool, name="sig_showCallablesToggled")
    sig_showPrivateMembersToggled = Signal(bool, name="sig_showPrivateMembersToggled")
    sig_inlineTablesToggled = Signal(bool, name="sig_inlineTablesToggled")
    sig_setReadOnly = Signal(bool, name="sig_setReadOnly")
    sig_fullPathAssignment = Signal(list, name="sig_fullPathAssignment")
    def __init__(self: typing.Self, *args, **kwargs):
        # print(f"{self.__class__.__name__}.__init__")
        parent = kwargs.pop("parent", None)
        super().__init__(parent=parent)
        WorkspaceGuiMixin.__init__(self, parent=parent)

        self._data_ = None

        self._readOnly_ = False
        self._defaultEditTriggers_ = self.editTriggers()

        # initialExpandDepth = kwargs.pop("initialExpandDepth", 1)
        self._showCallables_: bool = kwargs.get("showCallables", False)
        self._showValuesOnly_: bool = kwargs.get("showValuesOnly", True)

        # assert isinstance(initialExpandDepth, int) and initialExpandDepth >=0, f"Invalid value for 'initialExpandDepth': expecting an int >=0 ; got {initialExpandDepth} instead"
        # self._initialExpandDepth_: int = initialExpandDepth

        autoResizeColumns = kwargs.pop("autoResizeColumns", {0,1})
        assert (isinstance(autoResizeColumns, set) and all((isinstance(v, int) and v in range(3)) for v in autoResizeColumns)), f"Invalid value for 'autoResizeColumns'; expecting a set of ints, each in range(3); instead, got {autoResizeColumns}"
        self.autoResizeColumns: set[int] = kwargs.pop("autoResizeColumns", set())

        # NOTE: 2026-09-25 14:35:25
        # consider dropping this
        self._useProxyModel_ = kwargs.pop("useSortingProxy", False)


        # self._alwaysSortRows_: bool = False

        # NOTE: 2026-03-31 22:47:04
        self.setTextElideMode(QtCore.Qt.ElideMiddle)

        # NOTE: 2026-04-01 10:41:46
        self.setExpandsOnDoubleClick(False)
        # print(f"\n\t-> initialising sourceModel")
        self.sourceModel = ObjectModel(showMethods = self._showCallables_,
                                       valuesOnly = self._showValuesOnly_,
                                       parent=self)

        self.sourceModel.dataChanged.connect(self.sig_dataChanged)
        self.sourceModel.sig_modelDataChanged.connect(self.sig_modelDataChanged)
        self.sourceModel.sig_fullPathAssignment.connect(self._slot_fullPathAssignment)
        # if hasattr(self.sourceModel, "sig_modelDataChanged"):

        if self._useProxyModel_ is True:
            self.proxyModel = QtCore.QSortFilterProxyModel(self)
            self.proxyModel.setSourceModel(self.sourceModel)

            super().setModel(self.proxyModel)
            self.setSortingEnabled(True)
        else:
            self.proxyModel = None
            super().setModel(self.sourceModel)

        self._defaultDelegate_ = self.itemDelegate()
        self._delegate_ = PythonItemDelegate(parent = self)
        self._dragStartPosition_: QtCore.QPoint | None = None

        self._currentExpansionDepth_: int = 0

        self.setSelectionMode(QtWidgets.QAbstractItemView.ExtendedSelection)

        # TODO implement dragging from here to the workspace
        self.setDragDropMode(QtWidgets.QAbstractItemView.DragOnly)
        self.setDragEnabled(True)

        self.setContextMenuPolicy(QtCore.Qt.CustomContextMenu)
        self.customContextMenuRequested[QtCore.QPoint].connect(
            self.slot_customContextMenuRequested
            )

        self.sig_itemDoubleClicked[QtGui.QStandardItem].connect(self.slot_itemDoubleClicked)

        self.expanded.connect(self.sourceModel._slot_indexExpanded_)
        self.expanded.connect(self._slot_indexExpanded)
        self.collapsed.connect(self._slot_indexCollapsed)
        self.sourceModel.sig_standaloneEditorChildExpanded.connect(self._slot_standaloneEditorChildExpanded)

        self.setAlternatingRowColors(True)
        self.setItemDelegate(self._delegate_)

        self._scipyenMainWindow_ = self._scipyenWindow_

        if self._scipyenMainWindow_ is None:
            allWindows = list(
                            filter(
                                    lambda w: "ScipyenWindow" in type(w).__name__,
                                    QtWidgets.QApplication.topLevelWidgets()
                                    )
                            )
            if len(allWindows):
                self._scipyenMainWindow_ = allWindows[0]

    # @property
    # def initialExpandDepth(self) -> int:
    #     return self._initialExpandDepth_
    #
    # @initialExpandDepth.setter
    # def initialExpandDepth(self, val:int):
    #     assert isinstance(val, int) and val >= 0, f"Invalid value for 'initialExpandDepth': expecting an int >=0 ; got {val} instead"
    #     self._initialExpandDepth_ = val

    @property
    def currentExpansionDepth(self) -> int:
        return self._currentExpansionDepth_

    @safewrapper
    def _exportPathsToClipboard_(self, item_paths):
        if self._scipyenMainWindow_ is None:
            return

        if len(item_paths) > 1:
            if bool(QtWidgets.QApplication.keyboardModifiers() & QtCore.Qt.ControlModifier):
                QtWidgets.QApplication.clipboard().setText(",\n".join(["""%s""" % i for i in item_paths]))  # noqa: UP031
                # self._scipyenMainWindow_.app.clipboard().setText(",\n".join(["""%s""" % i for i in item_paths]))
            else:
                QtWidgets.QApplication.clipboard().setText(", ".join(["""%s""" % i for i in item_paths]))  # noqa: UP031
                # self._scipyenMainWindow_.app.clipboard().setText(", ".join(["""%s""" % i for i in item_paths]))

        elif len(item_paths) == 1:
            QtWidgets.QApplication.clipboard().setText(item_paths[0])
            # self._scipyenMainWindow_.app.clipboard().setText(item_paths[0])

    def _editExternally_(self, obj:object, name:str, askForParams:bool):
        from gui.mainwindow import VTH
        # print(f"{self.__class__.__name__}._editExternally_({type(obj).__name__}, {name}, {askForParams})")
        # if "ScipyenWindow" not in type(self.scipyenMainWindow).__name__:
        if self._scipyenMainWindow_ is None:
            return

        handler_specs = VTH.get_handler_spec(type(obj))

        tableEdit = list(filter(lambda x: "TableEditor" in x, handler_specs))
        dataTreeEdit = list(filter(lambda x: "ObjectInspector" in x, handler_specs))
        textEdit = list(filter(lambda x: "TextViewer" in x, handler_specs))

        winType = None

        if len(tableEdit) == 1:
            winType = tableEdit[0][0]

        elif len(dataTreeEdit) == 1:
            winType = dataTreeEdit[0][0]

        elif len(textEdit) == 1:
            winType = textEdit[0][0]

        # print(f"\twinType = {winType}")

        if winType:  # noqa: SIM102
            if not self._scipyenMainWindow_.viewObject(obj, name, winType=winType,
                                    newWindow=True,
                                    askForParams=askForParams):
                self._showInConsole_(obj)

    @Slot()
    @safewrapper
    def slot_expandAll(self):
        self.expandAll()
        self.resizeColumnToContents(0)

    @Slot(QtGui.QStandardItem)
    def slot_itemDoubleClicked(self: typing.Self, item:QtGui.QStandardItem):
        from gui.objectinspector import ObjectInspector
        askForParams = bool(
            QtWidgets.QApplication.keyboardModifiers() & QtCore.Qt.ControlModifier)

        if not self.model:
            return

        if item.column() == 0:
            readOnly = item.data(ReadOnlyRole) is True
            obj = self.sourceModel.getDataObjectForLeaf(item)
            if obj is None:
                return
            name = item.data(QtCore.Qt.DisplayRole)
            if item.data(ObjectDataEditExternallyRole) is True:
                self._editExternally_(obj, name, askForParams)

            else:
                self.readOnly = readOnly
                if isinstance(self.parent(), ObjectInspector):
                    self.parent().view(obj, doc_title = name)
                else:
                    self._showInConsole_(obj)

    @Slot()
    @safewrapper
    def slot_copyPaths(self: typing.Self):
        if self._scipyenMainWindow_ is None:
            return

        item_paths = self.getSelectedPaths()
        self._exportPathsToClipboard_(item_paths)

    @Slot()
    def slot_exportToConsole(self: typing.Self):
        if self._scipyenMainWindow_ is None:
            return

        item_paths = self.getSelectedPaths()
        self._exportPathsToClipboard_(item_paths)
        self._scipyenMainWindow_.console.paste()

    @Slot()
    @safewrapper
    def slot_resizeFitColumns(self):
        for col in range(self.model().columnCount()):
            self.resizeColumnToContents(col)

    @Slot(QtCore.QModelIndex)
    def _slot_indexExpanded(self, index: QtCore.QModelIndex):
        # print(f"{self.__class__.__name__}._slot_indexExpanded(index={index})")
        column = index.column()
        self.resizeColumnToContents(column)
        if column < (self.sourceModel.columnCount()-1):
            self.resizeColumnToContents(column+1)

        depth = 0
        parent = index
        while parent.isValid():
            depth += 1
            parent = parent.parent()

        self._currentExpansionDepth_ = max(depth, self._currentExpansionDepth_)

    @Slot(list)
    def _slot_fullPathAssignment(self, assignmentCommand):
        # print(f"{self.__class__.__name__}._slot_fullPathAssignment: {assignmentCommand}")
        self.sig_fullPathAssignment.emit(assignmentCommand)


    @Slot(QtCore.QModelIndex)
    def _slot_indexCollapsed(self, index: QtCore.QModelIndex):
        column = index.column()
        self.resizeColumnToContents(column)
        if column < (self.sourceModel.columnCount()-1):
            self.resizeColumnToContents(column+1)

        depth = 0
        parent = index
        while parent.isValid():
            depth += 1
            parent = parent.parent()

        # print(f"{self.__class__.__name__}._slot_indexCollapsed -> depth = {depth}")
        self._currentExpansionDepth_ = min(depth-1,  self._currentExpansionDepth_)


        # item = self.sourceModel.itemFromIndex(index)
    @Slot()
    @safewrapper
    def slot_collapseAll(self):
        with qtutils.SignalBlocker(self):
            self.collapseAll()

    @Slot(QtCore.QPoint)
    @safewrapper
    def slot_customContextMenuRequested(self, point):
        # print(f"{self.__class__.__name__}.slot_customContextMenuRequested")
        from gui.mainwindow import VTH

        # FIXME/TODO copy to system clipboard? - what mime type? JSON data?
        if self._scipyenMainWindow_ is None:
            return

        items = self.selectedItems()
        if len(items) == 0:
            return

        cm = QtWidgets.QMenu("Data operations", self)
        cm.setToolTipsVisible(True)

        copyItemData = cm.addAction("Send to workspace")
        _tip = "Create a reference in the workspace (press and hold SHIFT to assign full path as name)"
        copyItemData.setToolTip(_tip)
        copyItemData.setStatusTip(_tip)
        copyItemData.setWhatsThis("Binds the selected object to a new symbol in the workspace")
        copyItemData.triggered.connect(self.slot_exportToWorkspace)

        copyItemPath = cm.addAction("Copy path(s)")
        _tip = "Copy the access path to this object as a string, to system's clipboard."
        copyItemPath.triggered.connect(self.slot_copyPaths)
        copyItemPath.setToolTip(_tip)
        copyItemPath.setStatusTip(_tip)
        copyItemPath.setWhatsThis(_tip + " When more than one object is selected, the paths will be comma-separated. Press and hold CTRL to have each path on a separate line of text.")

        sendToConsole = cm.addAction("Send path(s) to console")
        _tip = "Write the access path to this object as a Python statement, ready to execute (press ENTER)."
        sendToConsole.triggered.connect(self.slot_exportToConsole)
        sendToConsole.setToolTip(_tip)
        sendToConsole.setStatusTip(_tip)
        sendToConsole.setWhatsThis(_tip + " When more than one object is selected, the paths will be comma-separated. Press and hold CTRL to have each path on a separate line of text.")

        # NOTE: 2025-05-28 13:28:36
        # to keep it simple, restrict the option viewing the selected item, to
        # the case where a single item is selected
        if len(items) == 1:
            names, objects =  self.exportDataForItems(items)
            if len(objects) == 0:
                return
            obj = objects[0]
            name = names[0]
            self._obj_to_view_ = (obj, name)

            viewItemData = cm.addAction("View/Edit")
            viewItemData.setToolTip(f"View using generic ObjectInspector; press {altKeyDescr} to use a new viewer window; press {ctrlKeyDescr} to prompt for configuration dialog ")
            viewItemData.setStatusTip(f"View using generic ObjectInspector; press {altKeyDescr} to use a new viewer window; press {ctrlKeyDescr} to prompt for configuration dialog ")
            viewItemData.setWhatsThis(f"View using generic ObjectInspector; press {altKeyDescr} to use a new viewer window; press {ctrlKeyDescr} to prompt for configuration dialog ")
            viewItemData.triggered.connect(self.slot_viewItem)

            if not issubclass(type(obj), QtWidgets.QWidget):
                handler_specs = VTH.get_handler_spec(type(obj))
                if len(handler_specs):
                    specialViewMenu = cm.addMenu("View with")
                    if isinstance(specialViewMenu, QtWidgets.QMenu):
                        for handler_spec in handler_specs:
                            action = specialViewMenu.addAction(handler_spec[1])
                            action.setToolTip(f"View using {handler_spec[1]}; press {altKeyDescr} to use a new viewer window; press {ctrlKeyDescr} to prompt for configuration dialog ")
                            action.setStatusTip(f"View using {handler_spec[1]}; press {altKeyDescr} to use a new viewer window; press {ctrlKeyDescr} to prompt for configuration dialog ")
                            action.setWhatsThis(f"View using {handler_spec[1]}; press {altKeyDescr} to use a new viewer window; press {ctrlKeyDescr} to prompt for configuration dialog ")
                            action.triggered.connect(self.slot_autoSelectViewer)

            cm.addSeparator()
            viewInConsoleAction = cm.addAction("Display in console")
            viewInConsoleAction.setToolTip("Display in console")
            viewInConsoleAction.setStatusTip("Display in console")
            viewInConsoleAction.setWhatsThis("Display in console")

            viewInConsoleAction.triggered.connect(
                self.slot_showInConsole)

        cm.addSeparator()

        isRO = self.sourceModel.readOnly
        roIcon = guiutils.getIcon("object-locked") if isRO else guiutils.getIcon("object-unlocked")
        roTip = "Editing disabled; toggle to enable" if isRO else "Editing enabled; toggle to disable"
        setReadOnlyAction = cm.addAction("Toggle Read-only")
        setReadOnlyAction.setToolTip(roTip)
        setReadOnlyAction.setStatusTip(roTip)
        setReadOnlyAction.setWhatsThis(roTip)
        setReadOnlyAction.setIcon(roIcon)
        setReadOnlyAction.setCheckable(True)
        setReadOnlyAction.setChecked(isRO)
        setReadOnlyAction.toggled.connect(self._slot_setReadOnly)

        setInlineTablesAction = cm.addAction("Inline Tables")
        setInlineTablesAction.setToolTip("Show Tables Inline")
        setInlineTablesAction.setStatusTip("Show Tables Inline")
        setInlineTablesAction.setWhatsThis("Show Tables Inline")
        setInlineTablesAction.setIcon(guiutils.getIcon("table"))
        setInlineTablesAction.setCheckable(True)
        setInlineTablesAction.setChecked(self.sourceModel.inlineTables)
        setInlineTablesAction.toggled.connect(self._slot_showInlineTables)

        setIntrospectAction = cm.addAction("Introspect")
        setIntrospectAction.setToolTip("Explore contents")
        setIntrospectAction.setStatusTip("Explore contents")
        setIntrospectAction.setWhatsThis("Explore contents")
        setIntrospectAction.setIcon(guiutils.getIcon("view-list-details"))
        setIntrospectAction.setCheckable(True)
        setIntrospectAction.setChecked(self.sourceModel.showIntrospection)
        setIntrospectAction.toggled.connect(self._slot_setIntrospectable)

        showValuesOnlyAction = cm.addAction("Show Value Objects Only")
        showValuesOnlyAction.setToolTip("Show Value Objects Only")
        showValuesOnlyAction.setStatusTip("Show Value Objects Only")
        showValuesOnlyAction.setWhatsThis("Show Value Objects Only")
        showValuesOnlyAction.setIcon(guiutils.getIcon("object"))
        showValuesOnlyAction.setCheckable(True)
        showValuesOnlyAction.setChecked(self.sourceModel.showValuesOnly)
        showValuesOnlyAction.toggled.connect(self._slot_showValuesOnly)

        showCallablesAction = cm.addAction("Show Function and Method Members")
        showCallablesAction.setToolTip("Show Function and Method Members")
        showCallablesAction.setStatusTip("Show Function and Method Members")
        showCallablesAction.setWhatsThis("Show Function and Method Members")
        showCallablesAction.setIcon(guiutils.getIcon("code-function"))
        showCallablesAction.setCheckable(True)
        showCallablesAction.setChecked(self.sourceModel.showCallables)
        showCallablesAction.toggled.connect(self._slot_showCallables)

        showPrivateMembersAction = cm.addAction("Show private members")
        showPrivateMembersAction.setToolTip("Show private members")
        showPrivateMembersAction.setStatusTip("Show private members")
        showPrivateMembersAction.setWhatsThis("Show private members")
        showPrivateMembersAction.setIcon(guiutils.getIcon("view-private"))
        showPrivateMembersAction.setCheckable(True)
        showPrivateMembersAction.setChecked(self.sourceModel.showPrivateMembers)
        showPrivateMembersAction.toggled.connect(self._slot_showPrivateMembers)


        # TODO: 2022-10-11 13:45:44
        # use itemAt (point) to get the index of the item, then if index is in
        # the leaf column, check if the value is editable (and constraints)
        # • editable values are, POD types (numeric scalars, strings, bool)
        # if editable then enable this menu action
        # • contemplate editing of other data (elements in expanded lists,
        # expanded dicts, elements of numpy arrays and their subclasses)
        # editItemData = cm.addAction("Edit")
        # editItemData.setToolTip("Edit value")
        # editItemData.setStatusTip("Edit value")
        # editItemData.setWhatsThis("Edit value")
        # editItemData.tiggered.connect(self.slot_editItemData)

        cm.popup(self.mapToGlobal(point), copyItemData)

    @Slot(bool)
    def _slot_setReadOnly(self, val: bool):
        if self.sourceModel.hasData:
            self.sourceModel.readOnly = val is True
            self.sig_setReadOnly.emit(val is True)


    @Slot(bool)
    def _slot_showInlineTables(self, val: bool):
        if self.sourceModel.hasData:
            self.sourceModel.inlineTables = val is True
            self.sig_inlineTablesToggled.emit(val is True)

    @Slot(bool)
    def _slot_setIntrospectable(self, val: bool):
        if self.sourceModel.hasData:
            self.sourceModel.showIntrospection = val is True
            self.sig_introspectionToggled.emit(val is True)

    @Slot(bool)
    def _slot_showValuesOnly(self, val: bool):
        if self.sourceModel.hasData:
            self.sourceModel.showValuesOnly = val is True
            self.sig_showValuesOnlyToggled.emit(val is True)

    @Slot(bool)
    def _slot_showCallables(self, val: bool):
        if self.sourceModel.hasData:
            self.sourceModel.showCallables = val is True
            self.sig_showCallablesToggled.emit(val is True)

    @Slot(bool)
    def _slot_showPrivateMembers(self, val: bool):
        if self.sourceModel.hasData:
            self.sourceModel.showPrivateMembers = val is True
            self.sig_showPrivateMembersToggled.emit(val is True)

    @Slot()
    @safewrapper
    def slot_autoSelectViewer(self):
        from gui.mainwindow import VTH

        if "ScipyenWindow" not in type(self.scipyenWindow).__name__:
            return

        if len(self._obj_to_view_) < 2:
            return

        if self._obj_to_view_[0] is dataclasses.MISSING or len(self._obj_to_view_[1].strip()) == 0:
            return

        if len(self._obj_to_view_) == 3:
            newWindow = self._obj_to_view_[2] is True

        else:
            newWindow = bool(
                QtWidgets.QApplication.keyboardModifiers() & QtCore.Qt.AltModifier)

        if len(self._obj_to_view_) == 4:
            askForParams = self._obj_to_view_[3] is True

        else:
            askForParams = bool(
                QtWidgets.QApplication.keyboardModifiers() & QtCore.Qt.ControlModifier)

        variable, varname = self._obj_to_view_[:2]
        # newWindow = bool(QtWidgets.QApplication.keyboardModifiers() & QtCore.Qt.AltModifier)
        # askForParams = bool(QtWidgets.QApplication.keyboardModifiers() & QtCore.Qt.ControlModifier)
        #
        # variable, varname = self._obj_to_view_

        action = self.sender()
        actionName = action.text().replace("&", "")
        handler_specs = VTH.get_handler_spec(type(variable))
        # print(f"{self.__class__.__name__}.slot_autoSelectViewer: hanler_specs -> {handler_specs}")
        if len(handler_specs):
            viewers = [spec[0] for spec in handler_specs if spec[1] == actionName]

            if len(viewers):
                viewer = viewers[0]

                if not self.scipyenWindow.viewObject(variable, varname, winType=viewer,
                                       newWindow=newWindow,
                                       askForParams=askForParams):
                    self._showInConsole_(variable)
        else:
            self._showInConsole_(variable)

        self._obj_to_view_ = (dataclasses.MISSING, "")

    @Slot()
    @safewrapper
    def slot_showInConsole(self):
        if self.scipyenWindow is None or "ScipyenWindow" not in type(self.scipyenWindow).__name__:
            return

        if self._obj_to_view_[0] is dataclasses.MISSING or len(self._obj_to_view_[1].strip()) == 0:
            return

        variable, _ = self._obj_to_view_[:2]
        self._showInConsole_(variable)
        self._obj_to_view_ = (dataclasses.MISSING, "")

    @Slot()
    @safewrapper
    def slot_exportToWorkspace(self: typing.Self):
        fullPathAsName = bool(QtWidgets.QApplication.keyboardModifiers() & QtCore.Qt.ShiftModifier)

        if self._scipyenMainWindow_ is None:
            return

        items = self.selectedItems()

        if len(items) == 0:
            return

        names, objects  = self.exportDataForItems(items, fullPathAsName=fullPathAsName)

        if len(objects) == 1:
            dlg = quickdialog.QuickDialog(self, "Copy to workspace")
            labelString = "Warning: The current variable name starts with an underscore ('_'), and therefore it will be hidden in the workspace viewer."
            namePrompt = quickdialog.StringInput(dlg, "Data name:")
            namePrompt.valueChanged[str].connect(dlg._slot_valueChanged)
            namePrompt.variable.setClearButtonEnabled(True)
            namePrompt.variable.redoAvailable=True
            namePrompt.variable.undoAvailable=True
            hiddenWarningLabel = QtWidgets.QLabel(labelString, self)
            hiddenWarningLabel.setVisible(False)
            dlg.addCallback(lambda s: hiddenWarningLabel.setVisible(s.startswith("_")))
            dlg.addWidget(hiddenWarningLabel, 0, QtCore.Qt.AlignLeft)

            if strutils.isnumber(names[0][0]):
                namePrompt.setText(f"data_{names[0]}")
            else:
                namePrompt.setText(names[0])
            dlg.adjustSize()

            if dlg.exec() == QtWidgets.QDialog.Accepted:
                newVarName = namePrompt.text()

                self._scipyenMainWindow_.assignToWorkspace(newVarName, objects[0], False)

        else:
            for name, obj in zip(names, objects):
                self._scipyenMainWindow_.assignToWorkspace(name, obj, False)

    @Slot()
    @safewrapper
    def slot_viewItem(self: typing.Self):
        from gui.objectinspector import ObjectInspector
        # from core.utilities import get_nested_value
        # print(f"{self.__class__.__name__}.slot_viewItem")
        # print(f"\t{self._obj_to_view_}")
        # if self.scipyenWindow is None or "ScipyenWindow" not in type(self.scipyenWindow).__name__:
        if self._scipyenMainWindow_ is None:
            return

        if len(self._obj_to_view_) < 2:
            return

        if self._obj_to_view_[0] is dataclasses.MISSING or len(self._obj_to_view_[1].strip()) == 0:
            return

        if len(self._obj_to_view_) == 3:
            newWindow = self._obj_to_view_[2] is True

        else:
            newWindow = bool(
                QtWidgets.QApplication.keyboardModifiers() & QtCore.Qt.AltModifier)

        if len(self._obj_to_view_) == 4:
            askForParams = self._obj_to_view_[3] is True

        else:
            askForParams = bool(
                QtWidgets.QApplication.keyboardModifiers() & QtCore.Qt.ControlModifier)

        variable, varname = self._obj_to_view_[:2]

        if newWindow:
            if not self._scipyenMainWindow_.viewObject(variable, varname, winType=self.__class__,
                                    newWindow=True,
                                    askForParams=askForParams):
                self._showInConsole_(variable)
        else:
            if isinstance(self.parent(), ObjectInspector):
                if isinstance(variable, tuple(self.parent().viewer_for_types.keys())):
                    self.parent().view(variable, doc_title = varname)
                else:
                    self._showInConsole_(variable)
            else:
                self._showInConsole_(variable)

        self._obj_to_view_ = (dataclasses.MISSING, "")

    def _showInConsole_(self, obj):
        # if "ScipyenWindow" not in type(self.scipyenWindow).__name__:
        if self._scipyenMainWindow_ is None:
            return

        try:
            # NOTE 2025-05-28 14:22:51
            # as the object may not exist in the workspace, it gets assigned
            # there first, under a special (hidden) name, executed, and finally
            # deleted (i.e. the special (hidden) symbol is removed from the
            # workspace)
            self._scipyenMainWindow_.assignToWorkspace("____", obj)
            self._scipyenMainWindow_.console.execute("____", hidden=False, interactive=False)#, store_history=False)
            self._scipyenMainWindow_.console.execute("del ____", hidden=True, interactive=False)#, store_history=False)
        except:  # noqa: E722
            traceback.print_exc()

    def setModel(self: typing.Self, model: QtCore.QAbstractItemModel):
        r"""Overrides QtCore.QAbstractItemModel.setModel() to disallow changing the model"""
        return

    def paintEvent(self, event):
        super().paintEvent(event)
        if not self.sourceModel.hasData:
            painter = QtGui.QPainter(self.viewport())
            painter.save()
            col = self.palette().placeholderText().color()
            painter.setPen(col)
            fm = self.fontMetrics()
            elided_text = fm.elidedText(
                "No data", QtCore.Qt.ElideRight, self.viewport().width()
            )
            painter.drawText(self.viewport().rect(), QtCore.Qt.AlignCenter, elided_text)
            painter.restore()

    @Slot(QtGui.QStandardItem)
    def _slot_standaloneEditorChildExpanded(self, item: QtGui.QStandardItem):
        self._setupStandAloneEditorForitem_(item)

    # @prog.timefunc
    def _setupStandAloneEditorForitem_(self: typing.Self, item: QtGui.QStandardItem):
        r"""Sets up the standalone editor widgets for the items in the tree model.
    """
        # NOTE: 2026-02-09 21:41:40
        # Python sequence, mappings, and set types are treated as hierarchical data
        # structures. Nevertheless, there is a case for accessing sequences via a
        # list data model/view couple - I should revisit this. For now, I use a
        # use hierarchical representation throughout, where sequences and sets are
        # first transformed to a mapping (index ↦ value)
        #
        if not self.model():
            return

        model = self.sourceModel
        if isinstance(item.parent(), QtGui.QStandardItem):
            objData = item.parent().data(ObjectDataRole) # NOTE: 2026-09-26 23:54:52 this is an ObjectNode
        else:
            objData = item.data(ObjectDataRole)

        hasEditorWidgetChild = item.data(StandaloneEditorWidgetRole)
        if hasEditorWidgetChild is True:
            # NOTE: 2026-04-01 11:03:24
            # set the item to span all columns
            if self._useProxyModel_:
                self.setFirstColumnSpanned(0, self.proxyModel.mapFromSource(item.index()).parent(), True)

            else:
                self.setFirstColumnSpanned(0, item.index().parent(), True)

            # self.setItemDelegateForColumn(childItem.column(), self._delegate_)
            # self.setItemDelegateForRow(childItem.row(), self._delegate_)


            if hasattr(model, "_inlineTables_") and model._inlineTables_:
                # print(f"{self.__class__.__name__}._setupStandAloneEditorForitem_ for _inlineTables_")
                editorWidget = self._delegate_.createWidget(objData.data,
                                                            choices = [],
                                                            inModel = False,
                                                            parent = self)
                if model.readOnly or item.data(ReadOnlyRole) is True:
                    if hasattr(editorWidget,  "readOnly") and type(editorWidget).readOnly.__name__ == "property":
                        editorWidget.readOnly = True

                    elif hasattr(editorWidget, "setReadOnly") and isinstance(type(editorWidget).setReadOnly, (types.FunctionType, types.MethodType)):
                        editorWidget.setReadOnly(True)

                if self._useProxyModel_ is True:
                    self.setIndexWidget(self.proxyModel.mapFromSource(item.index()), editorWidget)

                else:
                    self.setIndexWidget(item.index(), editorWidget)


    # @prog.timefunc
    def setData(self: typing.Self, obj: object,
                name: str | None = None,
                inlineTables: bool = False,
                introspect: bool = False,
                predicate: types.FunctionType | None = None,
                showPrivate: bool = False,
                valuesOnly: bool = True,
                callables: bool = False,
                readOnly: bool = True,
                ):

        # print(f"\n\tcall self.sourceModel.beginResetModel()")
        # NOTE: 2026-06-28 11:51:12
        # I think I need these here to notify the viewer.
        # self.sourceModel.beginResetModel()
        # print(f"\n\tcall self.sourceModel.endResetModel()")
        # self.sourceModel.endResetModel()
        self.sourceModel.populateModel(obj, rootTitle=name,
                                       inlineTables=inlineTables,
                                       introspect=introspect,
                                       predicate=predicate,
                                       showPrivate=showPrivate,
                                       valuesOnly=valuesOnly,
                                       callables=callables,
                                       readOnly=readOnly,
                                       )
        self.sourceModel.readOnly = self.readOnly

        if self.readOnly:
            self.setItemDelegate(self._defaultDelegate_)
            self.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        else:
            self.setItemDelegate(self._delegate_)
            self.setEditTriggers(self._defaultEditTriggers_)

        # WARNING: 2026-06-28 11:45:39
        # DO NOT call begin/endResetMdoel on the proxyModel here
        root = self.sourceModel.invisibleRootItem()

        if root.hasChildren():
            # NOTE: 2026-02-08 15:23:06
            # there is exactly one of these and it is the visible "root" of the
            # tree; all of objects "internals" are child rows of it.
            # objItem = root.child(0,0)

            # if self._initialExpandDepth_ == 0 and self._currentExpansionDepth_ == 0:
            if self._currentExpansionDepth_ == 0:
                self.collapseAll()

            else:
                self.expandToDepth(max(0, self._currentExpansionDepth_))

        if self._useProxyModel_ is True:
            self.proxyModel.setSourceModel(self.sourceModel)
            self.proxyModel.sort(-1)

        self._data_ = obj


    def setRootName(self, value: str):
        # print(f"{self.__class__.__name__}.setRootName({value})")
        if not isinstance(value, str) or len(value.strip()) == 0:
            return
        self.sourceModel.beginResetModel()
        self.sourceModel.topObjectItem.setData(value, QtCore.Qt.DisplayRole)
        self.sourceModel.endResetModel()
        # if self._initialExpandDepth_ == 0:
        #     self.collapseAll()
        # else:
        #     self.expandToDepth(self._initialExpandDepth_)

        for col in self.autoResizeColumns:
            if col >=0 and col < 3:
                self.resizeColumnToContents(col)

        if self._useProxyModel_ is True:
            self.proxyModel.sort(-1)

    @property
    def hasData(self) -> bool:
        return self.sourceModel.modelData is not None
        # return self.model()._modelData_ is not None

    @property
    def data(self) -> object:
        return self.sourceModel.modelData
        # return self.model()._modelData_

    @property
    def readOnly(self: typing.Self) -> bool:
        return self._readOnly_

    @readOnly.setter
    def readOnly(self: typing.Self, val: bool):
        self._readOnly_ = val is True
        # self.model().readonly = self._readOnly_
        if isinstance(self.sourceModel, ObjectModel):
            self.sourceModel.readOnly = self._readOnly_

        if self._readOnly_:
            self.setItemDelegate(self._defaultDelegate_)
            self.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)

        else:
            self.setItemDelegate(self._delegate_)
            self.setEditTriggers(self._defaultEditTriggers_)
        # TODO: 2026-02-09 12:50:43
        # set all editors in column 1 to readOnly
        # set all delegates in column 2 to readOnly
        # WARNING: delegates are handled by the viewer owner of this model!

    def selectedItems(self: typing.Self) -> typing.Sequence:
        if self._useProxyModel_ is True:
            return [self.sourceModel.itemFromIndex(self.proxyModel.mapToSource(i)) for i in self.selectedIndexes() if i.column() == 0]
        else:
            return [self.model().itemFromIndex(i) for i in self.selectedIndexes() if i.column() == 0]

    def getDataForItems(self: typing.Self,
                        items: typing.Sequence[QtGui.QStandardItem] = []
        ) -> tuple:

        names, objects = zip(
            *list( # noqa
                    map(
                        lambda i: (
                                    i.data(QtCore.Qt.DisplayRole),
                                    item.data(ObjectDataRole).data
                                    # self.sourceModel.getDataObjectForLeaf(i)
                                    ),
                        list(
                            filter(
                                (
                                    lambda i: i.column() == 0
                                    and not i.data(StandaloneEditorWidgetRole)
                                ),
                                items
                                )
                            )
                        )
                    )
            )

        return names, objects

    def exportDataForItems(self: typing.Self,
                           items: typing.Sequence[QtGui.QStandardItem] = [],
                           fullPathAsName: bool = False,
                           pathOnly: bool = False) -> tuple:

        if pathOnly:
            fullPathAsName = True


        if self._useProxyModel_ is True:
            l_getName = lambda i: self.sourceModel.getPathForLeaf(self.proxyModel.mapToSource(i)) if fullPathAsName else i.data(QtCore.Qt.DisplayRole)
        else:
            l_getName = lambda i: self.sourceModel.getPathForLeaf(i) if fullPathAsName else i.data(QtCore.Qt.DisplayRole)

        selection = list( # noqa
                        map(
                            lambda i: (
                                        l_getName(i),
                                        self.sourceModel.getDataObjectForLeaf(i)
                                        ),
                            list(
                                filter(
                                    (
                                        lambda i: i.column() == 0
                                        and not i.data(StandaloneEditorWidgetRole)
                                    ),
                                    items
                                    )
                                )
                            )
                        )

        if len(selection):
            names, objects = zip(*selection)
        else:
            names = []
            objects = []

        if pathOnly:
            return names

        return names, objects

    def getSelectedPaths(self: typing.Self) -> typing.Sequence:
        items = self.selectedItems()
        if len(items) == 0:
            return []

        return self.exportDataForItems(items, pathOnly = True)

    def update(self):
        super().update()
        # if self._initialExpandDepth_ == 0:
        #     self.collapseAll()
        # else:
        #     self.expandToDepth(self._initialExpandDepth_)
        for col in self.autoResizeColumns:
            if col >=0 and col < 3:
                self.resizeColumnToContents(col)


    @Slot(object)
    def slot_setData(self: typing.Self, what: dict):
        r"""Preferred way to set the data in this viewer, asynchronously.
    Parameters:
    ===========
    :what: a mapping
        "data"          ↦ the object to be represented in the hierarchical tree model
        "root-title"    ↦ the name (symbol) to appear as the "trunk" of the tree, to which the "data" is bound
                            When not a string, or when it is an empty string,
                            this symbol will be "/"
        "readOnly"      ↦ disable changing the values associated with the ``data``'s members

    """
        data = what.get("data", None)
        root_title = what.get("root_title", "")
        self.readOnly = what.get("readOnly", False)
        showPrivate = what.get("showPrivate", False)
        valuesOnly = what.get("valuesOnly", True)
        inlineTables = what.get("inlineTables", False)
        introspect = what.get("introspect", False)
        callables = what.get("callables", False)
        predicate = what.get("predicate", None)

        self.setData(data, name=root_title, inlineTables=inlineTables,
                     introspect=introspect, predicate=predicate,
                     showPrivate=showPrivate, valuesOnly=valuesOnly,
                     callables=callables,
                     readOnly=self.readOnly
                     )

    def clear(self: typing.Self):
        # self.sourceModel.beginResetModel()
        self.sourceModel.clear()
        # self.sourceModel.endResetModel()

    def mouseDoubleClickEvent(self: typing.Self, evt: QtGui.QMouseEvent):
        r"""Intercepts double click on items in col 0 for their visualization.
    NOTE that items in col 2 are passed on to the item delegate.
    """
        pos = evt.position().toPoint()
        if self._useProxyModel_ is True:
            index = self.proxyModel.mapToSource(self.indexAt(pos))
        else:
            index = self.indexAt(pos)

        if not index.isValid():
            return

        item = self.sourceModel.itemFromIndex(index)
        if item.column() == 0:
            self.sig_itemDoubleClicked.emit(item)

        super().mouseDoubleClickEvent(evt)
        evt.setAccepted(True)

    def mousePressEvent(self: typing.Self, evt: QtGui.QMouseEvent):
        if evt.button() == QtCore.Qt.LeftButton:
            self._dragStartPosition_ = evt.pos()

        super().mousePressEvent(evt)
        evt.setAccepted(True)

    # def mouseMoveEvent(self: typing.Self, evt: QtGui.QMouseEvent):
    #     # TODO: 2026-09-26 22:10:14 Finalize me !!!
    #     if (evt.buttons() & QtCore.Qt.LeftButton
    #         and isinstance(self._dragStartPosition_, QtCore.QPoint)
    #         ):
    #         items = self.selectedItems()
    #         if (
    #             len(items)
    #             and
    #             (evt.pos() - self._dragStartPosition_).manhattanLength() >=  QtWidgets.QApplication.startDragDistance()
    #             ):
    #             drag = QtGui.QDrag(self)
    #             mimeData = QtCore.QMimeData()

