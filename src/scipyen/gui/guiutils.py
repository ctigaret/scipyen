# SPDX-FileCopyrightText: 2024 Cezar M. Tigaret <cezar.tigaret@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-License-Identifier: LGPL-2.1-or-later

r"""Various helpers for GUI
"""
import sys, os, typing, warnings, math, io, pathlib, traceback, numbers # noqa
from enum import IntEnum
import numpy as np
from ipykernel.inprocess.ipkernel import InProcessInteractiveShell
from tribool import Tribool

import qtpy # noqa
from qtpy import (QtCore, QtGui, QtWidgets, QtXml, QtSvg, QtNetwork, ) # noqa
from qtpy.QtCore import (Signal, Slot, Property,) # noqa
__has_PySide6__ = False
__has_PyQt6__ = False
__has_sip__ = False
if os.environ["QT_API"] == "pyside6":
    __has_PySide6__ = True
    import PySide6
    from PySide6 import Shiboken # noqa
    # from PySide6.QtCore import (Signal, Slot, Property,)
    # from PySide6.QtUiTools import loadUiType # -- A-HA!
    QAction = QtGui.QAction
    QActionGroup = QtGui.QActionGroup
    QShortcut = QtGui.QShortcut
else:
    if os.environ["QT_API"] == "pyqt6":
        __has_PyQt6__ = True

    # from qtpy import sip
    # from qtpy.uic import loadUiType # noqa
    QAction = QtWidgets.QAction
    QActionGroup = QtWidgets.QActionGroup
    QShortcut = QtWidgets.QShortcut
    __has_sip__ = True

if __has_PySide6__:
    from gui.resources.pyside6 import breeze_icons_rc # noqa: I001
    from gui.resources.pyside6 import breeze_dark_icons_rc
    from gui.resources.pyside6 import extra_icons_rc
    from gui.resources.pyside6 import images_rc
else:
    from gui.resources.pyqt6 import breeze_icons_rc # noqa: I001
    from gui.resources.pyqt6 import breeze_dark_icons_rc
    from gui.resources.pyqt6 import extra_icons_rc
    from gui.resources.pyqt6 import images_rc


from gui.painting_shared import (FontStyleType, standardQtFontStyles,
                                 FontWeightType, standardQtFontWeights)

import quantities as pq
from core.utilities import get_least_pwr10
from core.pyqtgraph_patch import pyqtgraph as pg
from core.prog import timefunc
from core import strutils, xmlutils

class DisplayHint(IntEnum):
    EnteredHint = 1
    DraggedHint = 2
    PopupActiveHint = 4


class UnitsStringValidator(QtGui.QValidator):
    def __init__(self, parent=None):
        super().__init__(parent)
        # super(UnitsStringValidator, self).__init__(parent)

    def validate(self, s, pos):
        try:
            eval("1*%s" % (s[0:pos]), pq.__dict__)
            return QtGui.QValidator.Acceptable

        except: # noqa: E722
            return QtGui.QValidator.Invalid

class NumericStringValidator(QtGui.QValidator):
    r"""Validator for numeric string representations.

.. warning::

    Incomplete: needs handling of complex numbers and more flexibility wrt locale, decimal v hex etc
"""
    # TODO 2026-04-09 00:43:04
    # complex numbers, lists of complex numbers, other string representations
    # (Fraction (e.g. 1/2), Decimal with the latter possibily using a decimal.Context)
    def __init__(self, parent = None):
        super().__init__(parent)
        self._validation_substring_ = None

    # def validate(self, s:str, pos: int) -> QtGui.QValidator.State:
    def validate(self, s:str, pos: int) -> tuple:
        r"""Implements Validator.validate().
.. warning::

    Unlike the Qt6 class, which returns only QtGui.QValidator.State, in PyQt6
    this is supposed to return a 3-tuple: QtGui.QValidator.State, str, int

"""
        from core.strutils import isnumber, is_sequence, parse_sequence, detect_nested_sequences
        # import core.scipyen_quantities as scq
        # from core.datatypes import is_numeric_string

        if not isinstance(s, str):
            # print(f"{self.__class__.__name__}.validate: no string -> Invalid")
            self._validation_substring_ = None
            return QtGui.QValidator.Invalid, s, pos

        if s is None or isinstance(s, str) and len(s.strip()) == 0:
            # print(f"{self.__class__.__name__}: None or empty string -> Intermediate")
            self._validation_substring_ = None
            return QtGui.QValidator.Intermediate, s, pos

        ss = s[0:pos] if (pos >=-len(s) or pos < len(s)) else s

        if not isnumber(ss) and not is_sequence(ss):
            # print(f"{self.__class__.__name__}.validate: not a number or sequence -> Intermediate")
            self._validation_substring_ = ss
            return QtGui.QValidator.Intermediate, s, pos

        # BUG: 2026-03-20 16:26:39 FIXME/TODO:
        # allow naked sequence forms and naked quantity forms e.g.
        # 0.2 s, 0.3 s
        try:
            u = eval(ss) # quick check
            # print(f"{self.__class__.__name__}.validate: Acceptable")
            self._validation_substring_ = None
            return QtGui.QValidator.Acceptable, s, pos

        except SyntaxError:
            u = parse_sequence(ss)
            if isinstance(u, Tribool):
                # print(f"{self.__class__.__name__}.validate({ss}) -> {u}")
                if u.value is None:
                    self._validation_substring_ = ss
                    return QtGui.QValidator.Intermediate, s, pos
                elif u.value is False:
                    self._validation_substring_ = ss
                    return QtGui.QValidator.Invalid, s, pos
                else:
                    self._validation_substring_ = None
                    return QtGui.QValidator.Acceptable, s, pos

            else:
                # print(f"{self.__class__.__name__}.validate({ss}) => {type(u).__name__}: {u}")
                self._validation_substring_ = None
                return QtGui.QValidator.Acceptable, s, pos

        except Exception as e: # noqa
            # print(f"{self.__class__.__name__}.validate: -> {e} => Invalid")
            traceback.print_exc()
            self._validation_substring_ = None
            return QtGui.QValidator.Invalid, s, pos

    # def fixup(self, s: str) -> str:
    #     if not isinstance(self._validation_substring_, str) or len(self._validation_substring_.strip()) == 0:
    #         return s




class InftyDoubleValidator(QtGui.QDoubleValidator):
    def __init__(self, bottom:float=-math.inf, top:float=math.inf,
                 decimals:int=4, suffix:str="", prefix:str="",
                 parent=None):
        QtGui.QDoubleValidator.__init__(self,parent)
        self.setBottom(bottom)
        self.setTop(top)
        self.setDecimals(decimals)
        self.suffix = suffix if isinstance(suffix, str) and len(suffix.strip()) else ""
        self.prefix = prefix if isinstance(suffix, str) and len(prefix.strip()) else ""

    def validate(self, s:str, pos:int) -> tuple:
        sfxndx = s.find(self.suffix)
        ss = s
        if sfxndx > 0:
            ss = ss[:sfxndx]

        if len(self.prefix):
            ss = ss[len(self.prefix):]

        ss = ss.strip()

        # ss = s.strip(self.suffix)
        # ### BEGIN
        # pname = f"{self.parent.objectName()}: " if isinstance(self.parent, QtWidgets.QWidget) else ""
        # print(f"{pname}{self.__class__.__name__}.validate(s={s}, pos={pos}): ss -> {ss}")
        # ### END

        if ss.lower() in ("-", "-i", "i", "-in", "in"):
            # print('\tone of "-", "-i", "i", "-in", "in"')
            ret = (QtGui.QValidator.Intermediate, ss, pos)

        elif ss.lower() in ("-inf", "inf"):
            ret = (QtGui.QValidator.Acceptable, ss, pos)

        elif strutils.isnumber(ss):
            ret = (QtGui.QValidator.Acceptable, ss, pos)

        else:
            ret = super().validate(ss, pos)

        # state, substring, pos = (ret[0], ret[1], ret[2])
        state, substring, pos = (ret[0], ret[1] + self.suffix, ret[2])

        # oName = ""
        # objectName = ""
        # if self.parent():
        #     objectName = self.parent().objectName()
        #     if objectName:
        #         oName = objectName + ": "
        # if objectName.endswith("startSpinBox"):
        #     print(f"{oName}{self.__class__.__name__}.validate(s = '{s}', pos={pos}): suffix = '{self.suffix}', ss = '{ss}' -> {state}")

        return (state, substring, pos)

class ComplexValidator(InftyDoubleValidator):
    def __init__(self, bottom:float=-math.inf, top:float=math.inf, decimals:int=4, parent=None):
        InftyDoubleValidator.__init__(self, bottom, top, decimals, parent)
        self.setBottom(bottom)
        self.setTop(top)
        self.setDecimals(decimals)

    def validate(self, s:str, pos:int):
        valid = super().validate(s, pos)
        if valid[0] not in (QtGui.QValidator.Intermediate, QtGui.QValidator.Acceptable):
            s_ = s.strip("()") # strip away the parantheses & any space
            s_parts = s.split("+") # is it canonical form?
            if len(s_parts) == 2:
                real = s_parts[0]
                imag = s_parts[1]
            elif len(s_parts) == 1:
                real = s_parts[1]
                imag = None

            real_valid = super().validate(real, pos)

            if real_valid[0] in (QtGui.QValidator.Intermediate, QtGui.QValidator.Acceptable):
                if imag is None:
                    return (real_valid[0], s, pos)
                else:
                    if imag.lower().endswith("j"):
                        imag = imag.lower().strip("j")

                    imag_valid = super().validate(imag, pos)
                    return (imag_valid[0], s, pos)

            else:
                return (QtGui.QValidator.Invalid, s, pos)


def getDesktopScreen():
    if os.environ["QT_API"] == "pyside6":
        return QtWidgets.QApplication.primaryScreen()

    else:
        desktop = QtWidgets.QApplication.desktop()
        return  QtWidgets.QApplication.screens()[desktop.primaryScreen()]


def getDesktopHeight():
    return getDesktopGeometry().height()


def getDesktopGeometry():
    # if os.environ["QT_API"] == "pyside6":
    if __has_PyQt6__ or __has_PySide6__:
        pos = QtGui.QCursor.pos()
        screen = QtWidgets.QApplication.screenAt(pos)

        if(screen):
            return screen.geometry()

        else:
            raise RuntimeError("No screens found!")

    else:
        return QtWidgets.QApplication.desktop().geometry()


def getScipyenMainWindow() -> QtWidgets.QMainWindow | None:
    # NOTE: 2026-01-04 22:33:13
    # this is redundant: there's already core.workspacefunctions.getMainScipyenWindow()
    # but I'd rather use this one as it is more direct (the one in workspacefunctions
    # is a bit convoluted as it walks up the call stack — or frames — and may fail)
    windows = list(filter(lambda w: "ScipyenWindow" in type(w).__name__, QtWidgets.QApplication.topLevelWidgets()))
    assert len(windows)==1, "Not a Scipyen session"
    mainWindow = windows[0]
    return mainWindow


def getScipyenConsoleShell() -> InProcessInteractiveShell:
    # windows = list(filter(lambda w: "ScipyenWindow" in type(w).__name__, QtWidgets.QApplication.topLevelWidgets()))
    # assert len(windows)==1, "Not a Scipyen session"
    # mainWindow = windows[0]
    mainWindow = getScipyenMainWindow()
    shell = mainWindow.shell
    assert isinstance(shell, InProcessInteractiveShell), "Not using an in-process interactive shell"
    return shell


def validatorString(val: QtGui.QValidator.State | int):
    r"""String representation of a QValidator.State value
    """
    if not isinstance(val, (QtGui.QValidator.State, int)):
        return "Invalid"

    return "Acceptable" if val == QtGui.QValidator.Acceptable else "Intermediate" if val == QtGui.QValidator.Intermediate else "Invalid"

# @timefunc
def getPlotItemDataBoundaries(item:pg.PlotItem):
    r"""Calculates data bounds (data domain, `X`, and data range, `Y`)
    Falls back on item's ViewBox view range
    """
    plotDataItems = [i for i in item.listDataItems() if isinstance(i, pg.PlotDataItem) and all(v is not None for v in (i.xData, i.yData))]
    [[vxmin, vxmax], [vymin, vymax]] = item.viewRange()
    if len(plotDataItems):
        mxfun = lambda x: vxmin if (x is None or np.isnan(x)) else x
        pxfun = lambda x: vxmax if (x is None or np.isnan(x)) else x
        myfun = lambda x: vymin if (x is None or np.isnan(x)) else x
        pyfun = lambda x: vymax if (x is None or np.isnan(x)) else x
        # mfun = lambda x: -np.inf if (x is None or np.isnan(x)) else x
        # pfun = lambda x:  np.inf if (x is None or np.isnan(x)) else x

        xmin = min(map(mxfun, [min(p.xData) for p in plotDataItems]))
        xmax = max(map(pxfun, [max(p.xData) for p in plotDataItems]))
        ymin = min(map(myfun, [min(p.yData) for p in plotDataItems]))
        ymax = max(map(pyfun, [max(p.yData) for p in plotDataItems]))

        # if np.isinf(xmin) or np.isnan(xmin):
        #     xmin = vxmin
        #
        # if np.isinf(xmax) or np.isnan(xmax):
        #     xmax = vxmax
        #
        # if np.isinf(ymin) or np.isnan(ymin):
        #     ymin = vymin
        #
        # if np.isinf(ymax) or np.isnan(ymax):
        #     ymax = vymax

    else: # no data plotted
        xmin = vxmin
        xmax = vxmax
        ymin = vymin
        ymax = vymax

    return [[xmin, xmax], [ymin, ymax]]


def plotItemXDataBounds(axis: pg.PlotItem):
    # generator!
    x0 = np.array([pdi.xData[0] for pdi in axis.listDataItems() if (isinstance(pdi, pg.PlotDataItem) and isinstance(pdi.xData, np.ndarray) and pdi.xData.size > 0)])
    x1 = np.array([pdi.xData[-1] for pdi in axis.listDataItems() if (isinstance(pdi, pg.PlotDataItem) and isinstance(pdi.xData, np.ndarray) and pdi.xData.size > 0)])
    # x0 = np.array(list(map(lambda pdi: pdi.xData[0],
    #                         filter(lambda i: (isinstance(i, pg.PlotDataItem)
    #                                             and isinstance(i.xData, np.ndarray)
    #                                             and i.xData.size > 0),
    #                                 axis.listDataItems()))))
    # x1 = np.array(list(map(lambda pdi: pdi.xData[-1],
    #                         filter(lambda i: (isinstance(i, pg.PlotDataItem)
    #                                             and isinstance(i.xData, np.ndarray)
    #                                             and i.xData.size > 0),
    #                                 axis.listDataItems()))))
    if len(x0) and len(x1):
        yield np.nanmin(x0), np.nanmax(x1)


def getMenuActionsTree(w: QtWidgets.QWidget | None = None):
    return {a.text().replace("&", ""): (a, getMenuActionsTree(a.menu())) for a in w.actions()} if w else None
    # return dict(map(lambda a: (a.text().replace("&", ""), (a, getMenuActionsTree(a.menu()))), w.actions())) if w else None


def get_QDoubleSpinBox_params(x:typing.Sequence):
    r"""Return stepSize and decimals for a QDoubleSpinBox given x.

    x is a sequence of numbers
    """
    dd = get_least_pwr10(x)
    if dd < 0:
        return (abs(dd), 10**dd)
    return (0, 1)


def csqueeze(s:str, w:int):
    r"""Returns text elided to the right
    """
    if len(s) > w and w > 3:
        part = (w-3)//2
        return s[0:part] + "..."
    return s


def rsqueeze(s:str, w:int):
    r"""Returns text elided to the right
    """
    if len(s) > w:
        part = w - 3
        return s[0:part] + "..."
    return s


def lsqueeze(s:str, w:int):
    r"""Returns text elided to the left
    """
    if len(s) > w:
        part = w - 3
        return "..." + s[part:]
    return s


def get_current_font_metrics():
    if os.environ["QT_API"] in ("pyqt5", "pyside2"):
        fm = QtWidgets.QApplication.fontMetrics()
    else:
        fm = QtGui.QFontMetrics(QtWidgets.QApplication.instance().font())

    return fm


def get_elided_text(s:str, w:int, elideMode = QtCore.Qt.ElideRight,
                    fm: QtGui.QFontMetrics | None = None):
    if not isinstance(fm, QtGui.QFontMetrics):
        fm = get_current_font_metrics()
    # fm = get_current_font_metrics()
    # fm = QtWidgets.QApplication.fontMetrics()
    return fm.elidedText(s, elideMode, w)


def get_text_width(s: str, fm: QtGui.QFontMetrics | None = None,
                   flags=QtCore.Qt.TextSingleLine, tabStops = 0, tabArray: list[int] | None = None):
    if not isinstance(fm, QtGui.QFontMetrics):
        fm = get_current_font_metrics()
    if os.environ["QT_API"] == "pyside6":
        if isinstance(tabArray, list) and len(tabArray) and all(isinstance(t, int) for t in tabArray):
            sz = fm.size(flags, s, tabStops, tabArray)
        else:
            sz = fm.size(flags, s, tabStops)
    else:
        sz = fm.size(flags, s, tabStops=tabStops, tabArray=tabArray)
    return sz.width()


def get_text_height(s: str, fm: QtGui.QFontMetrics | None = None,
                    flags=QtCore.Qt.TextSingleLine, tabStops = 0, tabArray: list[int] | None = None):
    if not isinstance(fm, QtGui.QFontMetrics):
        fm = get_current_font_metrics()
    # fm = get_current_font_metrics()
    # fm = QtWidgets.QApplication.fontMetrics()
    if os.environ["QT_API"] == "pyside6":
        if isinstance(tabArray, list) and len(tabArray) and all(isinstance(t, int) for t in tabArray):
            sz = fm.size(flags, s, tabStops, tabArray)
        else:
            sz = fm.size(flags, s, tabStops)
    else:
        sz = fm.size(flags, s, tabStops=tabStops, tabArray=tabArray)
    # sz = fm.size(flags, s, tabStops=tabStops, tabArray=tabArray)
    return sz.height()


def get_text_width_and_height(s: str, fm: QtGui.QFontMetrics | None = None,
                              flags=QtCore.Qt.TextSingleLine, tabStops = 0, tabArray: list[int] | None = None):
    # fm = QtWidgets.QApplication.fontMetrics()
    if not isinstance(fm, QtGui.QFontMetrics):
        fm = get_current_font_metrics()
    # fm = get_current_font_metrics()
    if os.environ["QT_API"] == "pyside6":
        if isinstance(tabArray, list) and len(tabArray) and all(isinstance(t, int) for t in tabArray):
            sz = fm.size(flags, s, tabStops, tabArray)
        else:
            sz = fm.size(flags, s, tabStops)
    else:
        sz = fm.size(flags, s, tabStops=tabStops, tabArray=tabArray)
    # sz = fm.size(flags, s, tabStops=tabStops, tabArray=tabArray)
    return sz.width(), sz.height()


def get_font_style(val: str | FontStyleType) -> int | QtGui.QFont.Style:
    r"""Returns an int or a QtGui.QFont.Style enum value

    Always returns QtGui.QFont.StyleNormal if val has wrong type or value.

    Parameter:
    ==========

    val: int (0,1,2)

         str = a font style name (case-sensitive), one of :
            StyleNormal
            StyleItalic
            StyleOblique

        QtGui.QFont.Style enum value (see Qt documentation for details)

    """
    # print(f"guiutils.get_font_style(val: {val} [type {type(val).__name__}])")
    if isinstance(val, str) and len(val.strip()):
        ret = standardQtFontStyles.get(val, None) # --> int or None if not found
        if ret is None:
            return QtGui.QFont.StyleNormal

        return ret # --> int

    elif isinstance(val, int):
        if val not in standardQtFontStyles.values():
            # NOTE: 2021-08-29 10:25:46
            # this os different from Qt behavioru where if font.setTyle() is
            # passed an int val < 0 or > 2 it assigns the largest Style value
            # (oblique)
            return QtGui.QFont.StyleNormal

        return val # OK to feed an int to font.setStyle()

    elif isinstance(val, QtGui.QFont.Style):
        return QtGui.QFont.Style(val) # issues when casting in PyQt6 via qtpy
        # return val

    else:
        return QtGui.QFont.StyleNormal


def get_font_weight(val:typing.Union[str, FontWeightType]) -> typing.Union[int, QtGui.QFont.Weight]:
    r"""Returns an int or a QtGui.QFont.Weight eunm value

    Always returns QtGui.QFont.Normal if val has wrong type or value
    """

    if isinstance(val, str) and len(val.strip()):
        ret = standardQtFontWeights.get(val, None)
        if ret is None:
            return QtGui.QFont.Normal

        return ret

    elif isinstance(val, int):
        if val not in standardQtFontWeights.values():
            return QtGui.QFont.Normal

        return val

    elif isinstance(val, QtGui.QFont.Weight):
        return val

    else:
        return QtGui.QFont.Normal


def getEnclosingQMainWindow(obj: QtWidgets.QWidget) -> QtWidgets.QMainWindow | None:
    r"""Retrieves the highest level QMainWindow that contains this object.
    This may be:
    * the object itself, if the object is a QMainWindow, or a QWidget without
    parent (in which case the system's window manager automatically encloses
    the widget in a window instance)
    * the object's immediate parent, if the parent is a QMainWindow
    * the window enclosing all the parent hierarchy of this object
    """
    if not isinstance(obj, QtWidgets.QWidget):
        return

    parent = obj.parent()
    if parent is None or isinstance(obj, QtWidgets.QMainWindow):
        topW = obj

    while isinstance(parent, QtWidgets.QWidget):
        topW = parent
        parent = parent.parent()

    if isinstance(topW, QtWidgets.QMainWindow):
        return topW

def treeWidgetItems(tree: QtWidgets.QTreeWidget):
    r"""Generator that iterates the QTreeWidgetItems in a QTreeWidget 'tree'
    """
    it = QtWidgets.QTreeWidgetItemIterator(tree)
    while isinstance(it.value(), QtWidgets.QTreeWidgetItem):
        yield it.value()
        it += 1

def isDarkColor(color: QtGui.QColor) -> bool:
    _,_,v,_ = color.getHsv()
    return v <= 128


def isDarkGui() -> bool:
    windowColor = QtWidgets.QApplication.palette().color(QtGui.QPalette.Window)
    _,_,v,_ = windowColor.getHsv()
    return v <= 128

# @timefunc
def svgFileForIcon(icon:QtGui.QIcon) -> typing.Sequence[pathlib.Path]:
    name = icon.name()
    if not isinstance(name, str) or len(name.strip()) == 0:
        return list()

    themeName = icon.themeName()
    if not isinstance(themeName, str) or len(themeName.strip()) == 0:
        return list()


    iconFileDirectories = list(filter(lambda p: p.exists(), map(lambda s: pathlib.Path(s), icon.themeSearchPaths())))
    if len(iconFileDirectories) == 0:
        return list()

    found = list()

    for p in iconFileDirectories:
        files = list(filter(lambda x: icon.themeName() in x.as_posix(), p.rglob(f"{name}.svg")))
        if len(files):
            found.extend(list(files))

    if len(found):
        return list(set(found))

    return list()


def svg2pixmap(s:str, scale:float=1.0) -> QtGui.QPixmap:
    if not strutils.is_svg(s) and not isinstance(s, xmlutils.xml.dom.minidom.Document):
        return QtGui.QPixmap()

    w, h = xmlutils.get_svg_size(s)

    if all([v is None for v in (w,h)]):
        return QtGui.QPixmap()
    if w is None:
        w = h
    elif h is None:
        h = w
    pix = QtGui.QPixmap(QtCore.QSize(int(w),int(h)))
    renderer = QtSvg.QSvgRenderer()
    if isinstance(s, str):
        renderer.load(QtCore.QByteArray(bytes(s.encode())))
    else:
        renderer.load(QtCore.QByteArray(bytes(s.toprettyxml().encode())))
    pix.fill(QtCore.Qt.transparent)
    painter = QtGui.QPainter(pix)
    if renderer.isValid():
        defSize = renderer.defaultSize()
        renderSize = defSize * scale
        painter.save()
        bounds = QtCore.QRectF((w - renderSize.width()) / 2,
                            (h - renderSize.height()) / 2,
                            renderSize.width(), renderSize.height())
        painter.setClipRect(bounds)
        renderer.render(painter, bounds)
        painter.restore()
    painter.end()
    return pix


def formatRelativeDate(date: QtCore.QDate, fmt: QtCore.QLocale.FormatType) -> str:
    if not date.isValid():
        return ("Invalid date")

    daysTo = QtCore.QDate.currentDate().daysTo(date)

    if daysTo > 2 or daysTo < -2:
        return QtCore.QLocale.system().toString(date, fmt)

    if daysTo == 2:
        return "In two days"
    elif daysTo == 1:
        return "Tomorrow"
    elif daysTo == 0:
        return "Today"
    elif daysTo == -1:
        return "Yesterday"
    elif daysTo == -2:
        return "Two days ago"


def formatRelativeDateTime(dateTime: QtCore.QDateTime,
                           fmt: QtCore.QLocale.FormatType,
                           fancy: bool = False) -> str:
    now = QtCore.QDateTime.currentDateTime()

    secsToNow = dateTime.secsTo(now)
    secsInAnHour = 60 * 60
    if secsToNow >= 0 and secsToNow < secsInAnHour:
        minutesToNow = secsToNow / 60
        rMinutesToNow = int(np.round(minutesToNow))
        intMinutesToNow = secsToNow // 60

        if fancy:
            pfx = f"Nearly {rMinutesToNow}" if intMinutesToNow < rMinutesToNow else f"Over {intMinutesToNow}"
        else:
            pfx = f"{rMinutesToNow}"

        if minutesToNow <= 1:
            return "Just now"

        elif fmt == QtCore.QLocale.NarrowFormat:
            return f"{pfx} {strutils.pluralize('min', minutesToNow)} ago"

        return f"{pfx} {strutils.pluralize('minute', minutesToNow)} ago"

    if secsToNow <= 0 and -secsToNow < secsInAnHour:
        minutesFromNow = -secsToNow / 60
        rMinutesToNow = int(np.round(minutesToNow))
        intMinutesToNow = secsToNow // 60
        pfx = f"Nearly {rMinutesToNow}" if intMinutesToNow < rMinutesToNow else f"Over {intMinutesToNow}"
        if minutesFromNow < 1:
            return "Now"

        elif fmt == QtCore.QLocale.NarrowFormat:
            return f"{pfx} {strutils.pluralize('min', minutesToNow)} ago"

        # elif fmt == QtCore.QLocale.ShortFormat:

        return f"{pfx} {strutils.pluralize('minute', minutesToNow)} ago"

    timeFormatType = QtCore.QLocale.FormatType.ShortFormat if fmt == QtCore.QLocale.FormatType.LongFormat else fmt
    # timeFormatType = fmt

    daysToNow = dateTime.daysTo(now)

    if daysToNow < 2 and daysToNow > -2:
        dateString = formatRelativeDate(dateTime.date(), fmt)
    else:
        dateString = QtCore.QLocale.system().toString(dateTime.date(), fmt)

    formattedDate = f"{dateString} at {QtCore.QLocale.system().toString(dateTime.time(), timeFormatType)}"

    return formattedDate.replace(formattedDate[0], formattedDate[0].upper())


def autoChooseThemeName() -> str:
    windowColor = QtWidgets.QApplication.palette().color(QtGui.QPalette.Window)
    _,_,v,_ = windowColor.getHsv()
    themeName="breeze" if v > 128 else "breeze-dark"
    return themeName


def getIcon(name: str, rc_fallback: str | None = None, **kwargs) ->  QtGui.QIcon:
    icon = QtGui.QIcon.fromTheme(name)
    group = kwargs.pop("group", "actions")
    if icon.isNull():
        themeName = autoChooseThemeName()
        icon = QtGui.QIcon(f":/icons/{themeName}/{group}/{name}")
        if icon.isNull() and isinstance(rc_fallback, str) and len(rc_fallback.strip()):
            # print(f"guiutils.getIcon: themeName = '{themeName}', group='{group}', rc_fallback = '{rc_fallback}'")
            icon = QtGui.QIcon(f":/icons/{themeName}/{group}/{rc_fallback}")
            if icon.isNull():
                ret = getRCIconGroup(themeName, rc_fallback)
                # print(len(ret))
                if len(ret):
                    for key, val in ret.items():
                        # print (f"{themeName}/{key} ↦ {val}")
                        if any(rc_fallback in s.split(".")[0] for s in val):
                            return QtGui.QIcon(f":/icons/{themeName}/{key}/{rc_fallback}")
    return icon


def getRCIconNames(themeName: str = "breeze-dark") -> dict:
    if not isinstance(themeName, str) or len(themeName.strip()) == 0:
        themeName = autoChooseThemeName()
    return dict(map(lambda g: (g, QtCore.QDir(f":/icons/{themeName}/{g}").entryList()), QtCore.QDir(f":/icons/{themeName}/").entryList()))


def getRCIconGroup(themeName: str, test:str) -> dict:
    if not isinstance(themeName, str) or len(themeName.strip()) == 0:
        themeName = autoChooseThemeName()
    iconNames = getRCIconNames(themeName)

    ret = dict(
        filter(
            lambda i: len(i[1])>0,
            map(
                lambda i: (i[0], list(filter(lambda s: test in s, i[1]))),
                iconNames.items()
                )
            )
        )
    return ret


def checkIconInResources(name: str, group: str = "actions") -> bool:
    themeName = autoChooseThemeName()
    icon = QtGui.QIcon(f":/icons/{themeName}/{group}/{name}")
    return not icon.isNull()


# def process_qrc_icon_theme(theme_name): # TODO
#     theme_resource_index = QtCore.QFile(f":/icons/{theme_name}/index.theme")
#     if not theme_resource_index.exists():
#         return
#
#     theme_spec_contents = dict()
