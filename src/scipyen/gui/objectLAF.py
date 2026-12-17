# SPDX-FileCopyrightText: 2026 Cezar M. Tigaret <cezar.tigaret@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-License-Identifier: LGPL-2.1-or-later
r"""WARNING WORK IN PROGRESS"""
import traceback, re, itertools, functools, time, typing, types, warnings # noqa: I001, F401
import operator, inspect, random, math, pprint, datetime, pathlib, sys, os
import dis
import builtins, enum  # noqa: I001
import collections, collections.abc, dataclasses
import numbers
from numbers import Number # noqa
from sys import (getsizeof, stderr)
from copy import (copy, deepcopy,) # noqa
from inspect import (getmro, ismodule, isclass, isbuiltin, isfunction, # noqa: I001
                     isgeneratorfunction, iscoroutinefunction,
                     iscoroutine, isawaitable, isasyncgenfunction, # noqa: I001
                     isasyncgen, istraceback, isframe,
                     isabstract, ismethoddescriptor, isdatadescriptor,
                     isgetsetdescriptor, ismemberdescriptor,
                     signature,
                     )
from functools import (partial, partialmethod, reduce, singledispatch) # noqa: I001
from itertools import chain
from collections import deque, OrderedDict # noqa: I001
from dataclasses import MISSING
import numpy as np
import pandas as pd
import quantities as pq
import sympy
import PIL
from PIL.Image import Image as PILImage
from IPython.display import Image as IPImage
import neo
from neo.core.dataobject import DataObject as NeoDataObject
from neo.core.container import Container as NeoContainer

__has_graphviz__:bool = False
try:
    import graphviz
    GraphSource:typing.TypeAlias = graphviz.Source
    __has_graphviz__ = True
except: # noqa
    GraphSource:typing.TypeAlias = types.NoneType

# NOTE: SpikeTrainList is a ObjectList in recent nwo versions
if neo.__version__ >= '0.13.0':
    from neo.core.objectlist import ObjectList as NeoObjectList

else:
    NeoObjectList = list # alias for backward compatibility :(


from core.vigra_patches import vigra  # noqa: I001
import pyqtgraph   # for their own eq operator
import matplotlib as mpl
from tribool import Tribool

# import qtpy
from qtpy import (QtCore, QtGui, QtWidgets, QtXml, QtSvg, QtNetwork, )
from qtpy.QtCore import (Signal, Slot, Property,)
__has_PySide6__ = False
__has_PyQt6__ = False
__has_sip__ = False
if os.environ["QT_API"] == "pyside6":
    __has_PySide6__ = True
    # import PySide6
    from PySide6 import Shiboken  # noqa: I001
    from PySide6.QtCore import (Signal, Slot, Property,)
    # from PySide6.QtUiTools import loadUiType # -- A-HA!
    QAction = QtGui.QAction
    QActionGroup = QtGui.QActionGroup
    QShortcut = QtGui.QShortcut
else:
    if os.environ["QT_API"] == "pyqt6":
        __has_PyQt6__ = True

    from qtpy import sip
    QAction = QtWidgets.QAction
    QActionGroup = QtWidgets.QActionGroup
    QShortcut = QtWidgets.QShortcut
    __has_sip__ = True


from gui import guiutils
from core import prog
from core import qtutils
from .prog import safewrapper, deprecation, with_doc, is_hashable, scipywarn # noqa

from .strutils import get_int_sfx, is_svg, is_xml, is_html, is_latex, has_unicode # noqa
from .scipyen_quantities import unitsConvertible
from core.datatypes import (abbreviated_type_names, dict_types, dict_typenames,
                            ndarray_type, neo_containernames,
                            sequence_types, sequence_typenames,
                            set_types, set_typenames, signal_types, is_namedtuple,
                            UnitTypes, )

GeneralIndexType = typing.Union[str, int, typing.Union[typing.Sequence[str], typing.Sequence[int]], np.ndarray, range, slice, type(MISSING)]  # noqa: UP007

@singledispatch
def getIcon(obj):
    if dataclasses.is_dataclass(obj):
        return guiutils.getIcon("object", "object-group")
    return guiutils.getIcon("code-variable", "object-group")

@getIcon.register(typing.Sequence)
@getIcon.register(typing.Mapping)
@getIcon.register(collections.deque)
@getIcon.register(NeoContainer)
def _getIcon_(obj):
    return guiutils.getIcon("object", "object-group")

@getIcon.register(QtWidgets.QWidget)
def _getIcon_(obj):
    return guiutils.getIcon("text-field-framed","window")

@getIcon.register(QtWidgets.QMainWindow)
def _getIcon_(obj):
    return guiutils.getIcon("window")

@getIcon.register(mpl.figure.Figure)
def _getIcon_(obj):
    return guiutils.getIcon("window")
