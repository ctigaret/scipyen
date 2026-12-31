# SPDX-FileCopyrightText: 2024 Cezar M. Tigaret <cezar.tigaret@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-License-Identifier: LGPL-2.1-or-later

import os, sys  # noqa: I001,F401
import numpy as np
import typing
# import qtpy
from qtpy import (QtCore, QtGui, QtWidgets) #, QtSvg, QtXml, QtNetwork, )
from qtpy.QtCore import (Signal, Slot, Property,)  # noqa: F401
__has_PySide6__ = False
__has_PyQt6__ = False
__has_sip__ = False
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
    __has_sip__ = True


# NOTE: 2023-07-14 16:32:06
# necessary to adapt to the situation where Scipyen is bundled
# from core.sysutils import adapt_ui_path
from gui import guiutils  # noqa: F401,I001
from core.prog import scipywarn

__module_path__ = os.path.abspath(os.path.dirname(__file__))


# print(f"__ui_path__ {__ui_path__}")
from gui.itemslistdialog_ui import Ui_ItemsListDialog


class ItemsListDialog(QtWidgets.QDialog, Ui_ItemsListDialog):
    itemSelected = QtCore.Signal(str)

    def __init__(self, parent = None, itemsList = None, title = None,
                 preSelected = None,
                 modal = False,
                 selectmode = QtWidgets.QAbstractItemView.SingleSelection):
        super().__init__(parent)
        super(Ui_ItemsListDialog, self).__init__()
        self.setupUi(self)
        self.setModal(modal)
        self.preSelected = []
        self._currentlySelected_ = []

        self.searchLineEdit.undoAvailable=True
        self.searchLineEdit.redoAvailable=True
        self.searchLineEdit.setClearButtonEnabled(True)

        self.searchLineEdit.textEdited.connect(self.slot_locateSelectName)

        if isinstance(selectmode, str):
            if selectmode.lower == "single":
                selectmode = QtWidgets.QAbstractItemView.SingleSelection

            elif selectmode.lower == "contiguous":
                selectmode = QtWidgets.QAbstractItemView.ContiguousSelection

            elif selectmode.lower == "extended":
                selectmode = QtWidgets.QAbstractItemView.ExtendedSelection

            elif selectmode.lower == "multi":
                selectmode = QtWidgets.QAbstractItemView.MultiSelection

            else:
                scipywarn(f"I don't know what '{selectmode}' selection means...")
                selectmode = QtWidgets.QAbstractItemView.SingleSelection


        if not isinstance(selectmode, QtWidgets.QAbstractItemView.SelectionMode):
            selectmode = QtWidgets.QAbstractItemView.SingleSelection

        self.listWidget.setSelectionMode(selectmode)
        self.listWidget.selectionModel().selectionChanged.connect(self._slot_selectionChanged)

        if title is not None:
            self.setWindowTitle(title)

        self.listWidget.itemClicked.connect(self.selectItem)
        self.listWidget.itemDoubleClicked.connect(self.selectAndGo)

        self.selectionMode = selectmode

        if isinstance(itemsList, (tuple, list)) and \
            all(isinstance(i, str) for i in itemsList):

            if isinstance(preSelected, str) and preSelected in itemsList:
                self.preSelected = [preSelected]

            elif isinstance(preSelected, (tuple, list)) and all((isinstance(s, str) and len(s.strip()) and s in itemsList) for s in preSelected):
                self.preSelected = preSelected

            # print(f"{self.__class__.__name__}.__init__ -> self.preSelected = {self.preSelected}")
            self.setItems(itemsList)


    @Slot(QtCore.QItemSelection, QtCore.QItemSelection)
    def _slot_selectionChanged(self, selected: QtCore.QItemSelection,
                               deselected: QtCore.QItemSelection):
        # print(f"{self.__class__.__name__}._slot_selectionChanged: {selected.indexes()}")
        for index in deselected.indexes():
            if index in self._currentlySelected_:
                ndx = self._currentlySelected_.index(index)
                del self._currentlySelected_[ndx]
        for index in selected.indexes():
            self._currentlySelected_.append(index)
        self.infoLabel.setText(f"{len(self._currentlySelected_)} selected out of {self.listWidget.count()} items")

    @Slot(str)
    def slot_locateSelectName(self, txt):
        found_items = self.listWidget.findItems(txt, QtCore.Qt.MatchContains | QtCore.Qt.MatchCaseSensitive)
        if len(found_items):
            for row in range(self.listWidget.count()):
                self.listWidget.item(row).setSelected(False)

            for k, item in enumerate(found_items):
                item.setSelected(True)
                self.itemSelected.emit(str(item.text()))

            sel_indexes = self.listWidget.selectedIndexes()

            if len(sel_indexes):
                self.listWidget.scrollTo(sel_indexes[0])
                self.infoLabel.setText(f"{len(sel_indexes)} selected out of {self.listWidget.count()} items")
                if len(sel_indexes) == 1:
                    self.itemSelected.emit(str(found_items[0].text()))
                #self.itemSelected.emit()

    def validateItems(self, itemsList):
        # 2016-08-10 11:51:07
        # NOTE: in python3 all str are unicode
        return not (itemsList is None or isinstance(itemsList, list) and (len(itemsList) == 0 or not all(isinstance(x,(str)) for x in itemsList)))
        # if itemsList is None or isinstance(itemsList, list) and (len(itemsList) == 0 or not all([isinstance(x,(str)) for x in itemsList])):
        #     # QtWidgets.QMessageBox.critical(None, "Error", "Argument must be a list of string or unicode items.")
        #     return False
        # return True

    @property
    def selectedItemsText(self):
        r"""A a list of str - text of selected items, which may be empty
        """
        return [str(i.text()) for i in self.listWidget.selectedItems()]

    @property
    def selectionMode(self):
        return self.listWidget.selectionMode()

    @selectionMode.setter
    def selectionMode(self, selectmode):
        if not isinstance(selectmode, (int, QtWidgets.QAbstractItemView.SelectionMode, str)):
            raise TypeError(f"Expecting an int or a QtWidgets.QAbstractItemView.SelectionMode; got {type(selectmode).__name__} instead")

        if isinstance(selectmode, int):
            if selectmode not in range(5):
                raise ValueError(f"Invalid selection mode: {selectmode}")

        elif isinstance(selectmode, str):
            if selectmode.strip().lower() not in ("single", "multi"):
                raise ValueError(f"Invalid selection mode {selectmode}")

            if selectmode == "single":
                selectmode = QtWidgets.QAbstractItemView.SingleSelection

            else:
                selectmode = QtWidgets.QAbstractItemView.MultiSelection

        self.listWidget.setSelectionMode(selectmode)

    def setItems(self, itemsList, preSelected=None):
        r"""Populates the list dialog with a list of strings :-)

        itemsList: a python list of python strings :-)
        """
        if self.validateItems(itemsList):
            self.listWidget.clear()
            self.listWidget.addItems(itemsList)

            if isinstance(preSelected, (tuple, list)) and len(preSelected) and all((isinstance(s, str) and len(s.strip()) and s in itemsList) for s in preSelected):
                self.preSelected=preSelected

            elif isinstance(preSelected, str) and len(preSelected.strip()) and preSelected in itemsList:
                self.preSelected = [preSelected]

            else:
                self.preSelected = []

            longestItemNdx = np.argmax([len(i) for i in itemsList])
            longestItem = itemsList[longestItemNdx]

            if self.listWidget.selectionMode == QtWidgets.QAbstractItemView.SingleSelection:
                ndx = itemsList.index(self.preSelected[0])
                item = self.listWidget.item(ndx)
                self.listWidget.setCurrentItem(item)
                self.listWidget.scrollToItem(item)

            else:
                if isinstance(self.preSelected, typing.Sequence) and len(self.preSelected):
                    for k, s in enumerate(self.preSelected):
                        ndx = itemsList.index(s)
                        item = self.listWidget.item(ndx)
                        self.listWidget.setCurrentItem(item, QtCore.QItemSelectionModel.Select)

                    lastSelectedItemNdx = itemsList.index(self.preSelected[-1])
                    lastSelectedItem = self.listWidget.item(lastSelectedItemNdx)
                    self.listWidget.scrollToItem(lastSelectedItem)

            fm = QtGui.QFontMetrics(self.listWidget.font())
            w = fm.width(longestItem) * 1.1

            if self.listWidget.verticalScrollBar():
                w += self.listWidget.verticalScrollBar().sizeHint().width()

            self.listWidget.setMinimumWidth(int(w))

            if self.listWidget.count() == 0:
                self.infoLabel.setText("No items")
            else:
                if len(self.preSelected):
                    self.infoLabel.setText(f"{len(self.preSelected)} selected out of {self.listWidget.count()} items")
                else:
                    self.infoLabel.setText(f"{self.listWidget.count()} items")

    @Slot(QtWidgets.QListWidgetItem)
    def selectItem(self, item):
        self.itemSelected.emit(str(item.text())) # this is a QString !!!

    @Slot(QtWidgets.QListWidgetItem)
    def selectAndGo(self, item):
        self.itemSelected.emit(item.text())
        self.accept()

    @property
    def selectedItems(self) -> list[QtWidgets.QListWidgetItem]:
        return self.listWidget.selectedItems()

    @property
    def selection(self) -> list[str]:
        items = self.selectedItems
        if len(items):
            ret = [i.text() for i in items]

            if len(ret) == 1:
                return ret[0]

            else:
                return ret

        else:
            return []

