# $Id: objectsummary.py $
# SPDX-FileCopyrightText: 2026 Cezar M. Tigaret <cezar.tigaret@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-License-Identifier: LGPL-2.1-or-later

# from __future__ import print_function

# import warnings
# import builtins
import collections  # noqa: I001
# import collections.abc
import contextlib
import dataclasses
import datetime
import decimal
import dis
import enum
import fractions
import functools
import inspect
# import itertools
import numbers
import math # noqa
# import operator
import os
import pathlib
import pkgutil
import pprint
import traceback
import types
import typing
from functools import singledispatchmethod
from collections import deque, UserDict, OrderedDict
from dataclasses import MISSING
from inspect import (getmro, ismodule, isclass, isbuiltin, isfunction, # noqa: F401
                     isgenerator, isgeneratorfunction, iscoroutinefunction,
                     iscoroutine, isawaitable, isasyncgenfunction,
                     isasyncgen, istraceback, isframe,
                     isabstract, ismethoddescriptor, isdatadescriptor,
                     isgetsetdescriptor, ismemberdescriptor,
                     signature,
                     )
from sys import getsizeof
# import weakref
import xml.etree
import xml.etree.ElementTree as ET # the default parsers in here are from xml.parsers.expat,
                                   # see documentation for xml.etree.ElementTree.XMLParser
import xml.dom
import xml.dom.minidom

import qtpy # noqa
from qtpy import (QtCore, QtGui, QtWidgets, QtXml, QtSvg, QtNetwork, ) # noqa
from qtpy.QtCore import (Signal, Slot, Property,) # noqa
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

    QAction = QtWidgets.QAction
    QActionGroup = QtWidgets.QActionGroup
    QShortcut = QtWidgets.QShortcut
    # __has_sip__ = True


HAS_METAARRAY: bool = False

try:
    import MetaArray as ma
    HAS_METAARRAY = True

except: # noqa: E722
    HAS_METAARRAY = False

HAS_MESHIO = False

try:
    import meshio
    HAS_MESHIO = True

except: # noqa: E722
    HAS_MESHIO = False

HAS_GRAPHVIZ: bool = False
try:
    import graphviz
    GraphSource: typing.TypeAlias = graphviz.Source
    HAS_GRAPHVIZ = True

except:   # noqa: E722
    GraphSource: typing.TypeAlias = types.NoneType

# HAS_NEURON: bool = False
# try:
#     import neuron
#     HAS_NEURON = True
# except:
#     HAS_NEURON = False


import matplotlib as mpl  # noqa: I001
import neo
if neo.__version__ >= '0.13.0':
    from neo.core.objectlist import ObjectList as NeoObjectList
else:
    NeoObjectList = list # alias for backward compatibility :(

from neo.core.container import Container as NeoContainer  # noqa: I001
from neo.core.dataobject import DataObject as NeoDataObject
import numpy as np
import pandas as pd
import PIL  # noqa: F401
from PIL.Image import Image as PILImage
import pyqtgraph as pg  # for their own eq operator  # noqa: F401
import quantities as pq
# import scipy
import sympy
# import vigra # imported below, from vigra_patches
# import meshio # imported above
from treelib import (Tree, Node)
from tribool import Tribool
import IPython
from IPython.display import Image as IPImage
# ### END 3rd party modules

# from core.qtutils import qVariant #, QVariantType #, qVariants, fromQVariant, isQObjectAlive)
import core.datatypes as datatypes # noqa
from core.datatypes import (is_namedtuple, TypeEnum, abbreviated_type_names,  # noqa: F401
                            dict_types, dict_typenames,
                            ndarray_type, neo_containernames,
                            sequence_types, sequence_typenames,
                            set_types, set_typenames, signal_types,
                            UnitTypes, )

from core.prog import (scipywarn, timefunc, processtimefunc, is_hashable)  # noqa
from core import taxonbridge
from core import bgbridge
from core.triggerprotocols import TriggerProtocol
from core.triggerevent import (DataMark, TriggerEvent, TriggerEventType)
import core.datasignal as datasignal # noqa
from core.datasignal import (DataSignal, IrregularlySampledDataSignal) # noqa
import core.datazone as datazone # noqa
from core.datazone import (DataZone, Interval)
from core import xmlutils, strutils # noqa
# from core import scipyen_quantities as scq
from core.utilities import (unique, library_for_module, total_size)  # noqa: F401
from core.prog import (safewrapper, safeguiwrapper, print_styled, # noqa
                       is_hashable)
from core.traitcontainers import (DataBag, DataBagTraitsObserver,) # noqa
from core import scipyendataclasses
from core.scipyendataclasses import isDataclass
# from core.datatypes import PODS
from core.vigra_patches import vigra
from core.strutils import get_int_sfx, is_svg, is_xml, is_html, is_latex, has_unicode # noqa

from ephys import ephys_protocol
# from ephys import ephys_pathways

# print(f"has brain globe: {bgbridge.hasBrainGlobe}")

# NOTE: 2026-02-07 09:14:19 FIXME/TODO
# to break cycling dependencies in systems.PrairieView, which needs this for the
# importer gui, MOVE the latter to a separate module
from systems.PrairieView import *

from imaging import vigrautils # noqa
import imaging.axiscalibration
from imaging.axiscalibration import (
    AxesCalibration,
    AxisCalibrationData,
    ChannelCalibrationData,
)
from imaging.axisutils import (axisTypeStrings, # noqa
                               getValueForAxisType,
                               getNameForAxisType)
import imaging.scandata # noqa
from imaging.scandata import (ScanData, AnalysisUnit) # noqa

from gui.itemmodels.roles import *
from gui.guiutils import getIcon
from gui.cursors import SignalCursor, DataCursor
from gui import planargraphics

STANDARD_OBJ_SUMMARY_HEADERS = ["Name","Workspace",
                                "Object Type","Data Type (dtype)",
                                "Minimum", "Maximum", "Size", "Dimensions",
                                "Shape", "Axes", "Array Order", "Memory Size",
                                "ID", "Icon"]

@dataclasses.dataclass
class ObjectDisplay:
    name: str
    display: str = dataclasses.field(default_factory = str)
    tooltip: str = dataclasses.field(default_factory = str)

    def asDict(self):
        return {"display": self.display, "tooltip": self.tooltip}

# @dataclasses.dataclass
class ObjectSummary:
    def __init__(self, obj = None, objName: str | None = None, namespace: str | None = None,
                 iconAsString:bool = False):
        objType = type(obj)
        module_name = obj.__module__ if isinstance(obj, type) else objType.__module__
        module_library = library_for_module(module_name) if isinstance(module_name, str) and len(module_name.strip()) else ""
        fqual = f"module: {module_name}\nlibrary: {module_library}"

        tip = objType.__name__
        objId = id(obj)

        self.Icon: QtGui.QIcon = getIcon("code-variable", "object-group")

        self.Name: ObjectDisplay = ObjectDisplay("Name", display=objName, tooltip=f"{tip} object")
        self.Id: ObjectDisplay = ObjectDisplay("ID", display = f"{objId}", tooltip=f"Object id ({hex(objId)})")

        self.Type: ObjectDisplay = ObjectDisplay("Object Type", display=tip, tooltip=f"Object type: {tip}\n{fqual}")
        self.Memory: ObjectDisplay = ObjectDisplay("Memory Size")

        self.Size: ObjectDisplay = ObjectDisplay("Size")
        self.Shape: ObjectDisplay = ObjectDisplay("Shape")
        self.Dtype: ObjectDisplay = ObjectDisplay("Data Type (dtype)")
        self.Minimum: ObjectDisplay = ObjectDisplay("Minimum")
        self.Maximum: ObjectDisplay = ObjectDisplay("Maximum")
        self.Dimensions: ObjectDisplay = ObjectDisplay("Dimensions")
        self.Axes: ObjectDisplay = ObjectDisplay("Axes")
        self.Order: ObjectDisplay = ObjectDisplay("Array Order")

        self._summarizeObject_(obj)

        if len(self.Memory.display.strip()) == 0:
            self.Memory.display = f"{getsizeof(obj)}"

        self.Workspace: ObjectDisplay = ObjectDisplay("Workspace", f"{namespace}")

        if isinstance(namespace, str) and len(namespace.strip()):
            self.Workspace.tooltip = f"{namespace} kernel namespace"
            self.Name.tooltip += f"\nNamespace: {namespace}"

        if isbuiltin(obj):
            self.Type.tooltip += "\n(builtin)"

    def asDict(self):
        result = {x[1].name: x[1].asDict() for x in inspect.getmembers(self, predicate = lambda x: isinstance(x, ObjectDisplay))}
        result["Icon"]                  = self.Icon

        return result


    @singledispatchmethod
    def _summarizeObject_(self, obj):
        module_name = obj.__module__ if isinstance(obj, type) else type(obj).__module__
        module_library = library_for_module(module_name) if isinstance(module_name, str) and len(module_name.strip()) else ""
        fqual = f"module: {module_name}\nlibrary: {module_library}"

        if isDataclass(obj):
            fields = dataclasses.fields(obj)
            nFields = len(fields)
            fieldsStr = f"{strutils.pluralize('field', nFields)}"
            if nFields <= 3:
                fieldNames = ", ".join([f.name for f in fields])
            else:
                if nFields > 5:
                    fieldNames = "\n".join([f.name for f in fields[:3]] + ["⋮"] + [f.name for f in fields[-2:]])
                else:
                    fieldNames = "\n".join([f.name for f in fields])
            info = f"Dataclass object with {nFields} {fieldsStr}\nFields:\n{fieldNames}"
            tip = f"{type(obj).__name__} (dataclass)"
            self.Type.tooltip = f"Object type: {tip}\n{fqual}"
            self.Size.display = f"{nFields}"
            self.Size.tooltip = f"{nFields} {fieldsStr}"
            self.Name.tooltip += f"\n{info}"
            self.Icon = getIcon("object", "object-group")

        elif "instance" in type(obj).__name__:
            self.Icon = getIcon("class")

        elif isasyncgen(obj):
            self.Type.tooltip += "\n(asynchronous generator)"

        elif iscoroutine(obj):
            self.Type.tooltip += "\n(coroutine)"

        elif isgenerator(obj):
            self.Type.tooltip += "\n(generator)"

        elif isawaitable(obj):
            self.Type.tooltip += "\n(awaitable)"

        elif isdatadescriptor(obj):
            self.Type.tooltip += "\n(data descriptor)"

        elif isgetsetdescriptor(obj):
            self.Type.tooltip += "\n(getset descriptor)"

        elif ismethoddescriptor(obj):
            self.Type.tooltip += "\n(method descriptor)"

        elif ismemberdescriptor(obj):
            self.Type.tooltip += "\n(member descriptor)"

        else:
            info = f"{obj}"
            self.Name.tooltip = f"\n{info}"

    if HAS_METAARRAY:
        @_summarizeObject_.register(ma.MetaArray)
        def __summarizeObject__(self, obj: ma.MetaArray):
            shape = obj.shape
            size = obj.asarray.size

            # sz = f"{size}"

            shp = " × ".join([f"{x}" for x in shape])

            info = f"{size} {strutils.pluralize('point', size)} ({shp})"

            self.Icon = getIcon("table")

            self.Size.display = f"{size}"
            self.Size.tooltip= f"{info}"

            self.Shape.display = f"{shp}"
            self.Shape.tooltip = f"{info}"

            self.Dimensions.display = f"{obj.ndim}"

            axesNames = obj.listColumns()
            if len(axesNames) <= 3:
                axes = ", ".join(axesNames)
            else:
                if len(axesNames) > 5:
                    axes = "\n".join(axesNames[:3] + ["⋮"] + [axesNames[-2:]])
                else:
                    axes = "\n".join(axesNames)

            if len(axes) < 5:
                self.Axes.display = axes[:5] + "…"
                self.Axes.tooltip += f":\n{axes}"
            else:
                self.Axes.display = axes

            self.Minimum.display = f"{obj.asarray.min()}"
            self.Maximum.display = f"{obj.asarray.max()}"

            self.Memory.display = f"{obj.asarray.nbytes}" # f"{getsizeof(obj)}"

    if HAS_MESHIO:
        @_summarizeObject_.register(meshio.Mesh)
        def __summarizeObject__(self, obj: meshio.Mesh):
            shape = obj.points.shape
            shp = " × ".join([f"{x}" for x in shape])
            size = obj.points.size
            info = f"{size} {strutils.pluralize('point', n)} ({shp})"

            self.Shape.display = f"{shp}"

            self.Size.display = f"{size}"
            self.Size.tooltip = f"{info}"

            self.Icon =  getIcon("grid-rectangular")

    @_summarizeObject_.register(Tree)
    def __summarizeObject__(self, obj: Tree):
        n = len(obj)
        d = obj.depth()
        info = f"{n} {strutils.pluralize('node', n)} and depth {d}"
        self.Size.display = f"{n}"
        self.Size.tooltip = f"{info}"
        self.Shape.display = f"{d}"
        self.Shape.tooltip = f"{info}"

        self.Icon =  getIcon("view-list-tree")

    @_summarizeObject_.register(Node)
    def __summarizeObject__(self, obj: Node):  # noqa: F811
        self.Icon = getIcon("object_node")

    @_summarizeObject_.register(types.NoneType)
    @_summarizeObject_.register(type(MISSING))
    @_summarizeObject_.register(type(pd.NA))
    def __summarizeObject__(self, obj: types.NoneType | type(MISSING) | type(pd.NA)):  # noqa: F811
        self.Icon = getIcon("edit-none")

    @_summarizeObject_.register(datetime.datetime)
    @_summarizeObject_.register(datetime.date)
    @_summarizeObject_.register(datetime.time)
    @_summarizeObject_.register(datetime.timedelta)
    @_summarizeObject_.register(datetime.timezone)
    def __summarizeObject__(self, obj: datetime.datetime | datetime.date | datetime.time | datetime.timedelta | datetime.timezone):  # noqa: F811
        if isinstance(obj, datetime.date):
            self.Icon = getIcon("view-calendar")
        elif isinstance(obj, datetime.time):
            self.Icon = getIcon("clock")
        elif isinstance(obj, datetime.timedelta):
            self.Icon = getIcon("player-time")
        elif isinstance(obj, datetime.timezone):
            self.Icon = getIcon("map-globe")
        else:
            self.Icon = getIcon("view-calendar-timeline")

    @_summarizeObject_.register(types.BuiltinFunctionType)
    @_summarizeObject_.register(types.BuiltinMethodType)
    @_summarizeObject_.register(types.ClassMethodDescriptorType)
    @_summarizeObject_.register(types.FunctionType)
    @_summarizeObject_.register(types.MethodType)
    @_summarizeObject_.register(types.MethodDescriptorType)
    @_summarizeObject_.register(types.MethodWrapperType)
    @_summarizeObject_.register(types.WrapperDescriptorType)
    @_summarizeObject_.register(functools.partial)
    @_summarizeObject_.register(np.ufunc)
    def __summarizeObject__(self, obj: types.BuiltinFunctionType | types.BuiltinMethodType | types.ClassMethodDescriptorType | types.FunctionType | types.MethodType |  types.MethodDescriptorType | types.MethodWrapperType | types.WrapperDescriptorType | functools.partial | np.ufunc):  # noqa: F811
        tip = f"{obj}"

        # word = "Function"
        if isinstance(obj, types.BuiltinFunctionType):
            word = "Builtin function"
        elif isinstance(obj, types.BuiltinMethodType):
            word = "Builtin method"
        elif isinstance(obj, types.MethodType):
            word = "Method"
        elif isinstance(obj, types.ClassMethodDescriptorType):
            word = "Class method descriptor"
        elif isinstance(obj, types.MethodDescriptorType):
            word = "Method descriptor"
        elif isinstance(obj, types.MethodWrapperType):
            word = "Method wrapper"
        elif isinstance(obj, types.WrapperDescriptorType):
            word = "Wrapper descriptor"
        elif isinstance(obj, np.ufunc):
            word = "Numpy array element-wise function"
        else:
            word = "Function"

        # word = "Function" if isinstance(obj, (types.FunctionType, types.BuiltinFunctionType)) else "Method"

        try:
            # NOTE: 2026-05-01 09:24:50
            # because signature of builtin functions e.g. on PyQt side) cannot be inspected
            signature = f"{inspect.signature(obj)}"

        except: # noqa
            signature = ""

        info = f"{word} {obj.__qualname__}{signature} from module {obj.__module__}"

        module_name = obj.__module__
        module_library = library_for_module(module_name) if isinstance(module_name, str) and len(module_name.strip()) else ""
        fqual = f"module: {module_name}\nlibrary: {module_library}"

        self.Name.tooltip = f"{info}"
        self.Type.tooltip = f"Object type: {tip}\n{fqual}"
        if isgeneratorfunction(obj):
            self.Type.tooltip += "\n(generator function)"

        elif iscoroutinefunction(obj):
            self.Type.tooltip += "\n(coroutine function)"

        elif isasyncgenfunction(obj):
            self.Type.tooltip += "\n(asynchronous generator function)"

        self.Icon = getIcon("code-function")

    @_summarizeObject_.register(type)
    def __summarizeObject__(self, obj: type):  # noqa: F811
        info = f"The {obj.__name__} type"

        if isabstract(obj):
            info += " (abstract base class)"

        self.Name.tooltip = f"{info}"
        self.Icon =  getIcon("datatype")

    @_summarizeObject_.register(enum.EnumType)
    def __summarizeObject__(self, obj: enum.EnumType):  # noqa: F811
        members = list(obj.__members__)

        info = f"{obj} with {len(members)} {strutils.pluralize('member', len(members))}"
        self.Name.tooltip = f"{info}"
        if len(members) > 5:
            membersStr = "\n".join(members[:3] + ["⋮"] + members[-2:])
        else:
            if max(len(m) for m in members) > 5:
                membersStr = "\n".join(members)
            else:
                membersStr = ", ".join(members)

        self.Type.tooltip += f"\n{membersStr}"
        self.Icon =  getIcon("enum")

    @_summarizeObject_.register(enum.Enum)
    @_summarizeObject_.register(enum.IntEnum)
    @_summarizeObject_.register(enum.Flag)
    @_summarizeObject_.register(TypeEnum)
    def __summarizeObject__(self, obj: enum.Enum | enum.IntEnum | enum.Flag | TypeEnum):  # noqa: F811
        info = f"{obj.name} ({obj})"
        self.Name.tooltip = f"{info}"
        self.Icon =  getIcon("enum")

    @_summarizeObject_.register(pkgutil.ModuleInfo)
    def __summarizeObject__(self, obj: pkgutil.ModuleInfo):  # noqa: F811
        self.Icon = getIcon("class-or-package")

    @_summarizeObject_.register(types.ModuleType)
    def __summarizeObject__(self, obj: types.ModuleType):  # noqa: F811
        self.Icon = getIcon("class-or-package")
        self.Name.tooltip = f"Module {obj.__name__}"

    @_summarizeObject_.register(IPython.core.macro.Macro)
    def __summarizeObject__(self, obj: IPython.core.macro.Macro):  # noqa: F811
        self.Icon = getIcon("code-block")

    @_summarizeObject_.register(str)
    def __summarizeObject__(self, obj: str):  # noqa: F811
        self.Size.display = f"{len(obj)}"
        if strutils.is_latex(obj):
            self.Icon = getIcon("texcompiler")
            # self.Icon = getIcon("lion") # linked to "animal" which is used for Taxon
            # self.Icon = getIcon("math0") # used for sympy.Symbol

        elif strutils.is_svg(obj):
            self.Icon = getIcon("graphics")

        elif strutils.is_xml(obj) or strutils.is_html(obj):
            self.Icon = getIcon("draw-text")
            # self.Icon = getIcon("format-text-code")

        else:
            self.Icon = getIcon("typewriter")
            # self.Icon = getIcon("draw-text")

    @_summarizeObject_.register(xml.dom.minidom.Document)
    @_summarizeObject_.register(QtXml.QDomDocument)
    def __summarizeObject__(self, obj: xml.dom.minidom.Document | QtXml.QDomDocument):
        self.Icon = getIcon("view-web-browser-dom-tree")

    @_summarizeObject_.register(xml.etree.ElementTree.Element)
    @_summarizeObject_.register(xml.dom.Node)
    @_summarizeObject_.register(QtXml.QDomNode)
    def __summarizeObject__(self, obj: xml.etree.ElementTree.Element | xml.dom.Node | QtXml.QDomNode):
        self.Icon = getIcon("format-text-code")

    @_summarizeObject_.register(int)
    @_summarizeObject_.register(float)
    @_summarizeObject_.register(complex)
    @_summarizeObject_.register(np.integer)
    @_summarizeObject_.register(np.floating)
    @_summarizeObject_.register(np.complexfloating)
    @_summarizeObject_.register(decimal.Decimal)
    def __summarizeObject__(self, obj: int | float | complex | np.integer | np.floating | np.complexfloating | decimal.Decimal):  # noqa: F811,PYI041
        self.Icon = getIcon("draw-number")
        self.Minimum.display = f"{obj}"
        self.Maximum.display = f"{obj}"
        self.Size.display = "1"

    @_summarizeObject_.register(numbers.Rational)
    @_summarizeObject_.register(fractions.Fraction)
    def __summarizeObject__(self, obj: fractions.Fraction | numbers.Rational):  # noqa: F811
        self.Icon = getIcon("dfrac")
        self.Minimum.display = f"{obj}"
        self.Maximum.display = f"{obj}"
        self.Size.display = "1"

    @_summarizeObject_.register(bool)
    @_summarizeObject_.register(Tribool)
    def __summarizeObject__(self, obj: bool | Tribool):  # noqa: F811
        self.Icon = getIcon("checkmark") if isinstance(obj, bool) else getIcon("box")
        self.Size.display = "1"

    @_summarizeObject_.register(bytes)
    @_summarizeObject_.register(bytearray)
    def __summarizeObject__(self, obj: bytes | bytearray):  # noqa: F811
        self.Icon = getIcon("code-block")
        self.Size.display = f"{len(obj)}"

    @_summarizeObject_.register(tuple)
    @_summarizeObject_.register(os.stat_result)
    def __summarizeObject__(self, obj: tuple | os.stat_result):  # noqa: F811
        self.Size.display = f"{len(obj)}"
        # self.Icon = getIcon("object", "object-group")
        self.Icon = getIcon("format-list-ordered", "object-group")
        if is_namedtuple(obj):
            fields = getattr(obj, "_fields", None)
            if fields:
                if len(fields) > 3:
                    if len(fields) > 5:
                        fieldsStr = "\n".join(list(fields[:3]) + ["⋮"] + list(fields[-2:]))
                    else:
                        fieldsStr = "\n".join(list(fields))
                else:
                    fieldsStr = ", ".join(list(fields))
                self.Type.tooltip += f"\nFields: {fieldsStr}"

    @_summarizeObject_.register(list)
    @_summarizeObject_.register(deque)
    def __summarizeObject__(self, obj: list | deque):  # noqa: F811
        self.Size.display = f"{len(obj)}"
        self.Icon = getIcon("format-list-ordered", "object-group")
        if len(obj):
            if all(isinstance(v, (numbers.Number, np.integer, np.floating, np.complexfloating)) for v in obj):
                self.Minimum.display = f"{min(obj)}"
                self.Maximum.display = f"{max(obj)}"
            elif all(isinstance(v, np.ndarray) and v.size > 0 and issubclass(v.dtype.type, (np.integer, np.floating, np.complexfloating)) for v in obj):
                if any(np.any(np.isnan(v)) for v in obj):
                    self.Minimum.display = f"{min(np.nanmin(v) for v in obj)}"
                    self.Minimum.tooltip = f"{min(v.min() for v in obj)} (has NaNs)"
                    self.Maximum.display = f"{max(np.nanmax(v) for v in obj)}"
                    self.Maximum.tooltip = f"{max(v.max() for v in obj)} (has NaNs)"
                else:
                    self.Minimum.display = f"{min(v.min() for v in obj)}"
                    self.Maximum.display = f"{max(v.max() for v in obj)}"


    @_summarizeObject_.register(set)
    @_summarizeObject_.register(frozenset)
    def __summarizeObject__(self, obj: set | frozenset):  # noqa: F811
        self.Size.display = f"{len(obj)}"
        # self.Icon = getIcon("box", "object-group")
        self.Icon = getIcon("format-list-unordered", "object-group")
        if all(isinstance(v, (numbers.Number, np.integer, np.floating, np.complexfloating)) for v in obj):
            self.Minimum.display = f"{min(obj)}"
            self.Maximum.display = f"{max(obj)}"

    @_summarizeObject_.register(dict)
    @_summarizeObject_.register(types.MappingProxyType)
    @_summarizeObject_.register(UserDict)
    @_summarizeObject_.register(OrderedDict)
    def __summarizeObject__(self, obj: dict | types.MappingProxyType | UserDict | OrderedDict):  # noqa: F811
        self.Icon = getIcon("view-list-tree", "object-group")
        # self.Icon = getIcon("view-readermode", "object-group")
        self.Size.display = f"{len(obj)}"

    @_summarizeObject_.register(contextlib.AbstractContextManager)
    @_summarizeObject_.register(contextlib.AbstractAsyncContextManager)
    def __summarizeObject__(self, obj: contextlib.AbstractContextManager | contextlib.AbstractAsyncContextManager):  # noqa: F811
        self.Icon = getIcon("code-context")

    @_summarizeObject_.register(types.SimpleNamespace)
    def __summarizeObject__(self, obj: types.SimpleNamespace):  # noqa: F811
        self.Size.display = f"{len(obj.__dict__)}"
        self.Icon = getIcon("code-context")

    @_summarizeObject_.register(types.FrameType)
    @_summarizeObject_.register(inspect.FrameInfo)
    @_summarizeObject_.register(inspect.Traceback)
    def __summarizeObject__(self, obj: types.FrameType | inspect.FrameInfo | inspect.Traceback): # noqa: F811
        self.Icon = getIcon("debug-step-over")

    @_summarizeObject_.register(types.CodeType)
    @_summarizeObject_.register(dis.Bytecode)
    def __summarizeObject__(self, obj: types.CodeType | dis.Bytecode):  # noqa: F811
        self.Icon = getIcon("code-block")

    @_summarizeObject_.register(pathlib.Path)
    def __summarizeObject__(self, obj: pathlib.Path):  # noqa: F811
        self.Icon = getIcon("edit-copy-path")

    @_summarizeObject_.register(sympy.Symbol)
    def __summarizeObject__(self, obj: sympy.Symbol):  # noqa: F811
        self.Icon = getIcon("math0")

    @_summarizeObject_.register(sympy.Basic)
    def __summarizeObject__(self, obj: sympy.Basic):  # noqa: F811
        self.Icon = getIcon("mathmode")

    @_summarizeObject_.register(sympy.Expr)
    def __summarizeObject__(self, obj: sympy.Expr):  # noqa: F811
        self.Icon = getIcon("formula")
        # self.Icon = getIcon("black_sum")

    @_summarizeObject_.register(NeoObjectList)
    def __summarizeObject__(self, obj: NeoObjectList):  # noqa: F811
        self.Size.display = f"{len(obj)}"
        self.Icon = getIcon("object", "object-group")

    @_summarizeObject_.register(pq.UnitQuantity)
    def __summarizeObject__(self, obj: pq.UnitQuantity):  # noqa: F811
        self.Icon = getIcon("speedometer")
        self.Size.display = f"{obj.size}"
        self.Dimensions.display = f"{obj.ndim}"
        self.Shape.display = f"{obj.shape}"
        self.Dtype.display = f"{obj.dtype}"
        self.Dtype.tooltip = f"{type(obj.dtype).__module__}.{type(obj.dtype).__name__}"
        self.Name.tooltip += f"\n{obj.dimensionality}"

    @_summarizeObject_.register(pq.Quantity)
    def __summarizeObject__(self, obj: pq.Quantity):  # noqa: F811
        self.Size.display = f"{obj.size}"
        self.Shape.display = " × ".join([f"{x}" for x in obj.shape])
        self.Dimensions.display = f"{obj.ndim}"
        if (obj.dtype != np.dtype(object)
            and obj.dtype.char != "U"
            and obj.size > 0
            ):
            hasnans = np.any(np.isnan(obj.flatten()))
            allnan = np.all(np.isnan(obj.flatten()))
            if hasnans:
                if allnan:
                    self.Maximum.display = f"{np.nan}"
                    self.Minimum.display = f"{np.nan}"
                else:
                    self.Maximum.display = f"{np.nanmax(obj.flatten())}"
                    self.Maximum.tooltip = f"{obj.flatten().max()} (has NaNs)"
                    self.Minimum.display = f"{np.nanmin(obj.flatten())}"
                    self.Minimum.tooltip = f"{obj.flatten().max()} (has NaNs)"
            else:
                self.Maximum.display = f"{obj.flatten().max()}"
                self.Minimum.display = f"{obj.flatten().min()}"

        self.Dtype.display = f"{obj.dtype}"
        self.Dtype.tooltip = f"{type(obj.dtype).__module__}.{type(obj.dtype).__name__}"
        self.Memory.display = f"{obj.nbytes}"
        self.Icon = getIcon("speedometer")

    @_summarizeObject_.register(vigra.VigraArray)
    def __summarizeObject__(self, obj: vigra.VigraArray):  # noqa: F811
        if hasattr(obj, "axistags"):
            axes = repr(obj.axistags)

            self.Axes.display = axes

        self.Order.display = f"{obj.order}"

        self.Size.display = f"{obj.size}"
        self.Shape.display = " × ".join([f"{x}" for x in obj.shape])
        self.Dimensions.display = f"{obj.ndim}"
        if (obj.dtype != np.dtype(object)
            and obj.dtype.char != "U"
            and obj.size > 0
            ):
            hasnans = np.any(np.isnan(obj.flatten()))
            allnan = np.all(np.isnan(obj.flatten()))
            if hasnans:
                if allnan:
                    self.Maximum.display = f"{np.nan}"
                    self.Minimum.display = f"{np.nan}"
                else:
                    self.Maximum.display = f"{np.nanmax(obj.flatten())}"
                    self.Maximum.tooltip = f"{obj.flatten().max()} (has NaNs)"
                    self.Minimum.display = f"{np.nanmin(obj.flatten())}"
                    self.Minimum.tooltip = f"{obj.flatten().max()} (has NaNs)"
            else:
                self.Maximum.display = f"{obj.flatten().max()}"
                self.Minimum.display = f"{obj.flatten().min()}"

        self.Dtype.display = f"{obj.dtype}"
        self.Dtype.tooltip = f"{type(obj.dtype).__module__}.{type(obj.dtype).__name__}"
        self.Memory.display = f"{obj.nbytes}"

        self.Icon = getIcon("viewimage")

    @_summarizeObject_.register(vigra.AxisInfo)
    def __summarizeObject__(self, obj: vigra.AxisInfo):  # noqa: F811
        self.Axes.display = f"{obj.key}"
        self.Icon = getIcon("code-variable")

    @_summarizeObject_.register(vigra.AxisTags)
    def __summarizeObject__(self, obj: vigra.AxisTags):  # noqa: F811
        self.Icon = getIcon("code-variable")

    @_summarizeObject_.register(vigra.AxisType)
    def __summarizeObject__(self, obj: vigra.AxisType):  # noqa: F811
        info = f"{tip}: {getNameForAxisType(obj)} ({getValueForAxisType(obj)})"
        self.Name.tooltip += f"\n{info}"
        self.Icon = getIcon("code-variable")

    @_summarizeObject_.register(NeoDataObject)
    def __summarizeObject__(self, obj: NeoDataObject):  # noqa: F811
        self.Size.display = f"{obj.size}"
        self.Shape.display = " × ".join([f"{x}" for x in obj.shape])
        self.Dimensions.display = f"{obj.ndim}"
        if (obj.dtype != np.dtype(object)
            and obj.dtype.char != "U"
            and obj.size > 0
            ):
            hasnans = np.any(np.isnan(obj.flatten()))
            allnan = np.all(np.isnan(obj.flatten()))
            if hasnans:
                if allnan:
                    self.Maximum.display = f"{np.nan}"
                    self.Minimum.display = f"{np.nan}"
                else:
                    self.Maximum.display = f"{np.nanmax(obj.flatten())}"
                    self.Maximum.tooltip = f"{obj.flatten().max()} (has NaNs)"
                    self.Minimum.display = f"{np.nanmin(obj.flatten())}"
                    self.Minimum.tooltip = f"{obj.flatten().max()} (has NaNs)"
            else:
                self.Maximum.display = f"{obj.flatten().max()}"
                self.Minimum.display = f"{obj.flatten().min()}"

        self.Dtype.display = f"{obj.dtype}"
        self.Dtype.tooltip = f"{type(obj.dtype).__module__}.{type(obj.dtype).__name__}"
        self.Memory.display = f"{obj.nbytes}"

        if isinstance(obj, neo.core.basesignal.BaseSignal):
            if isinstance(obj, neo.ImageSequence):
                self.Icon = getIcon("viewimage")

            else:
                self.Icon = getIcon("waveform")

        elif isinstance(obj, neo.SpikeTrain):
            selg.Icon = getIcon("tool-measure")

        elif isinstance(obj, neo.Epoch):
            n = len(obj)
            desc = strutils.pluralize('element', n)
            self.Name.tooltip += f" with {n} {desc}"
            self.Icon = getIcon("timeline-use-zone-on")

        elif isinstance(obj, DataZone):
            n = len(obj)
            desc = strutils.pluralize('element', n)
            self.Name.tooltip += f" with {n} {desc}"
            self.Icon = getIcon("timeline-use-zone-on")

        elif isinstance(obj, Interval):
            n = len(obj)
            desc = strutils.pluralize('element', n)
            self.Name.tooltip += f" with {n} {desc}"
            self.Icon = getIcon("timeline-use-zone-on")

        elif isinstance(obj, (neo.Event, TriggerEvent, DataMark)):
            n = len(obj)
            desc = strutils.pluralize('element', n)
            self.Name.tooltip += f" with {n} {desc}"
            self.Icon = getIcon("mark-location")

        else:
            self.Icon = getIcon("speedometer") # these are quantities !
            # self.Icon = getIcon("labplot-matrix")
            # self.Icon = getIcon("table")

    @_summarizeObject_.register(SignalCursor)
    @_summarizeObject_.register(DataCursor)
    def __summarizeObject__(self, obj: SignalCursor | DataCursor):  # noqa: F811
        self.Icon = getIcon("debug-run-cursor")

    @_summarizeObject_.register(np.ndarray)
    def __summarizeObject__(self, obj: np.ndarray):  # noqa: F811
        self.Size.display = f"{obj.size}"
        self.Shape.display = " × ".join([f"{x}" for x in obj.shape])
        self.Dimensions.display = f"{obj.ndim}"
        if (obj.dtype != np.dtype(object)
            and obj.dtype.char != "U"
            and obj.size > 0
            ):
            hasnans = np.any(np.isnan(obj.flatten()))
            allnan = np.all(np.isnan(obj.flatten()))
            if hasnans:
                if allnan:
                    self.Maximum.display = f"{np.nan}"
                    self.Minimum.display = f"{np.nan}"
                else:
                    self.Maximum.display = f"{np.nanmax(obj.flatten())}"
                    self.Maximum.tooltip = f"{obj.flatten().max()} (has NaNs)"
                    self.Minimum.display = f"{np.nanmin(obj.flatten())}"
                    self.Minimum.tooltip = f"{obj.flatten().max()} (has NaNs)"
            else:
                self.Maximum.display = f"{obj.flatten().max()}"
                self.Minimum.display = f"{obj.flatten().min()}"

        self.Dtype.display = f"{obj.dtype}"
        self.Dtype.tooltip = f"{type(obj.dtype).__module__}.{type(obj.dtype).__name__}"
        self.Memory.display = f"{obj.nbytes}"

        self.Icon = getIcon("labplot-matrix")

    @_summarizeObject_.register(NeoContainer)
    def __summarizeObject__(self, obj: NeoContainer):  # noqa: F811
        try:
            sz = pprint.pformat(obj.size)
        except:  # noqa: E722
            traceback.print_exc()
            sz = ""
        self.Size.display = sz
        self.Icon = getIcon("view-multiple-objects", "object-group")

    @_summarizeObject_.register(PILImage)
    def __summarizeObject__(self, obj: PILImage):  # noqa: F811
        self.Size.display = f"{obj.size}"
        self.Shape.display = f"{obj.width} × {obj.height}"
        self.Icon = getIcon("viewimage")

    @_summarizeObject_.register(QtGui.QPixmap)
    @_summarizeObject_.register(QtGui.QImage)
    def __summarizeObject__(self, obj: QtGui.QPixmap | QtGui.QImage):  # noqa: F811
        self.Shape.display = f"{obj.width()} × {obj.height()}"
        self.Size.display = f"{obj.width() * obj.height()}"
        self.Icon = getIcon("viewimage")

    @_summarizeObject_.register(QtGui.QBitmap)
    def __summarizeObject__(self, obj: QtGui.QBitmap):  # noqa: F811
        self.Shape.display = f"{obj.width()} × {obj.height()}"
        self.Size.display = f"{obj.width() * obj.height()}"
        self.Icon = getIcon("selection-make-bitmap-copy")

    @_summarizeObject_.register(QtGui.QIcon)
    def __summarizeObject__(self, obj: QtGui.QIcon):  # noqa: F811
        self.Icon = getIcon("graphics")

    @_summarizeObject_.register(Signal)
    def __summarizeObject__(self, obj: Signal):  # noqa: F811
        self.Icon = getIcon("send_signal")

    @_summarizeObject_.register(Slot)
    def __summarizeObject__(self, obj: Slot):  # noqa: F811
        self.Icon = getIcon("accept_signal")

    @_summarizeObject_.register(planargraphics.PlanarGraphics)
    def __summarizeObject__(self, obj: planargraphics.PlanarGraphics):  # noqa: F811
        self.Icon = getIcon("draw-path")

    @_summarizeObject_.register(QtWidgets.QGraphicsItem)
    def __summarizeObject__(self, obj: QtWidgets.QGraphicsItem):  # noqa: F811
        self.Icon = getIcon("graphics")

    @_summarizeObject_.register(IPImage)
    def __summarizeObject__(self, obj: IPImage):  # noqa: F811
        self.Icon = getIcon("graphics")

    @_summarizeObject_.register(AxesCalibration)
    def __summarizeObject__(self, obj: AxesCalibration):  # noqa: F811
        desc = strutils.pluralize('calibration', len(tuple(obj.axiskeys())))
        self.Name.tooltip += f" with {desc}"
        self.Axes.display = f"{tuple(obj.axiskeys())}"

    @_summarizeObject_.register(AxisCalibrationData)
    def __summarizeObject__(self, obj: AxisCalibrationData):  # noqa: F811
        if not obj.isChannels:
            desc = f"Axis calibration for axis {obj.index} (type {obj.type}; key {obj.key})"
            self.Name.tooltip += f"\n{desc}"
            self.Size.display = f"{obj.size}"
        else:
            c = len(obj.channels)
            desc = f"Channel axis calibration with {c} {strutils.pluralize('channel', c)}"
            self.Name.tooltip += f"\n{desc}"

    @_summarizeObject_.register(ChannelCalibrationData)
    def __summarizeObject__(self, obj: ChannelCalibrationData):
        self.Icon = getIcon("irc-channel-active")

    @_summarizeObject_.register(taxonbridge.Taxon)
    def __summarizeObject__(self, obj: taxonbridge.Taxon): # noqa: F811
        self.Icon = getIcon("animal")

    @_summarizeObject_.register(scipyendataclasses.PPLProtocol)
    def __summarizeObject__(self, obj: scipyendataclasses.PPLProtocol): # noqa: F811
        self.Icon = getIcon("project-open")

    @_summarizeObject_.register(scipyendataclasses.Procedure)
    def __summarizeObject__(self, obj: scipyendataclasses.PPLProtocol): # noqa: F811
        self.Icon = getIcon("view-task")

    @_summarizeObject_.register(scipyendataclasses.Episode)
    def __summarizeObject__(self, obj: scipyendataclasses.Episode): # noqa: F811
        self.Icon = getIcon("view-task")

    @_summarizeObject_.register(scipyendataclasses.Schedule)
    def __summarizeObject__(self, obj: scipyendataclasses.Schedule): # noqa: F811
        self.Icon = getIcon("view-time-schedule-child-insert")

    @_summarizeObject_.register(ephys_protocol.ElectrophysiologyProtocol)
    def __summarizeObject__(self, obj: ephys_protocol.ElectrophysiologyProtocol): # noqa: F811
        self.Icon = getIcon("project-open")

    @_summarizeObject_.register(TriggerProtocol)
    def __summarizeObject__(self, obj: TriggerProtocol): # noqa: F811
        self.Icon = getIcon("project-open")

    @_summarizeObject_.register(bgbridge.Structure)
    def __summarizeObject__(self, obj: bgbridge.Structure): # noqa: F811
        info = f"{type(obj).__name__} ID: {obj['id']}, {obj['name']} ({obj['acronym']})"
        self.Name.tooltip += f"\n{info}"
        self.Icon = getIcon("structure")

#     @_summarizeObject_.register(scipy.optimize.Bounds)
#     def __summarizeObject__(self, obj: scipy.optimize.Bounds):
#

    @_summarizeObject_.register(vigra.filters.Kernel1D)
    @_summarizeObject_.register(vigra.filters.Kernel2D)
    def __summarizeObject__(self, obj: vigra.filters.Kernel1D | vigra.filters.Kernel2D): # noqa: F811
        if isinstance(obj, vigra.filters.Kernel1D):
            n = int(obj.size())
            info = f"with {n} {strutils.pluralize('sample', n)}"
            self.Size.display = f"{n}"
        else:
            h = int(obj.height())
            w = int(obj.width())
            sz =h*w
            info = f"with {h} × {w} {strutils.pluralize('sample', sz)}"
            self.Size.display = f"{sz}"

        self.Name.tooltip += f"\n{info}"

    @_summarizeObject_.register(pd.DataFrame)
    @_summarizeObject_.register(pd.Series)
    @_summarizeObject_.register(pd.Index)
    def __summarizeObject__(self, obj: pd.DataFrame | pd.Series | pd.Index): # noqa: F811
        nrows = len(obj)
        self.Size.display = f"{obj.size}"
        self.Icon = getIcon("table")

        if isinstance(obj, pd.DataFrame):
            ncols = len(obj.columns)
            rows = strutils.pluralize('row', nrows)

            cols = strutils.pluralize('column', ncols)

            info = f"{nrows} {rows} × {ncols} {cols}"
            self.Dimensions.display = f"{obj.ndim}"
            self.Shape.display = f"{nrows} × {ncols}"
            self.Shape.tooltip = f"{info}"

        elif isinstance(obj, pd.Series):
            rows = strutils.pluralize('row', nrows)
            dtype = obj.dtype
            info = f"{nrows} {rows}, dtype = {dtype}"
            dtypestr = f"{dtype}"
            dtypetip = f"{type(dtype).__module__}.{type(dtype).__name__}"
            self.Dtype.display = dtypestr
            self.Dtype.tooltip = dtypetip
            self.Shape.display = f"({rows}, )"
            self.Shape.tooltip = f"{info}"
            self.Dimensions.display = f"{obj.ndim}"

        else:
            rows = strutils.pluralize('element', nrows)
            info = f"{nrows} {rows}"
            dtype = obj.dtype
            info = f"{nrows} {rows}, dtype = {dtype}"
            dtypestr = f"{dtype}"
            dtypetip = f"{type(dtype).__module__}.{type(dtype).__name__}"
            self.Dtype.display = dtypestr
            self.Dtype.tooltip = dtypetip
            self.Shape.display = f"({rows}, )"
            self.Shape.tooltip = f"{info}"
            self.Dimensions.display = f"{obj.ndim}"

    @_summarizeObject_.register(PVObject)
    def __summarizeObject__(self, obj: PVObject):  # noqa: F811
        if isinstance(obj, PVScan):
            info = f"{obj.attributes}"
        elif isinstance(obj, PVSequence):
            nframes = len(obj.frames)
            info = f"{obj.attributes['sequencetypename']} with {nframes} {strutils.pluralize('frame', nframes)}"

        elif isinstance(obj, PVFrame): # star imports from systems.PrairieView
            info = f"Channels: {obj.channels}"

        elif isinstance(obj, (PVSystemConfiguration, PVIndexedValue, PVSubIndexedValue)): # noqa # star imports from systems.PrairieView
            if (
                hasattr(obj, "description")
                and isinstance(obj.description, str)
                and len(obj.description.strip())
                ):
                info = obj.description

        self.Name.tooltip += f"\n{info}"

    @_summarizeObject_.register(QtWidgets.QMainWindow)
    @_summarizeObject_.register(mpl.figure.Figure)
    def __summarizeObject__(self, obj: QtWidgets.QMainWindow | mpl.figure.Figure):  # noqa: F811
        self.Icon = getIcon("window")

    @_summarizeObject_.register(QtWidgets.QWidget)
    def __summarizeObject__(self, obj: QtWidgets.QWidget):  # noqa: F811
        self.Icon = getIcon("widget-alternatives")

    if HAS_GRAPHVIZ:
        @_summarizeObject_.register(graphviz.Graph)
        def __summarizeObject__(self, obj: graphviz.Graph):
            self.Icon = getIcon("distribute-graph")

        @_summarizeObject_.register(graphviz.Digraph)
        def __summarizeObject__(self, obj: graphviz.Digraph):  # noqa: F811
            self.Icon = getIcon("distribute-graph-directed")

    # if HAS_NEURON:
    #     @_summarizeObject_.register(neuron.hoc.HocObject)
    #     def __summarizeObject__(self, obj: neuron.hoc.HocObject):













