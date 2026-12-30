# $Id: ephys_pathways.py $
# SPDX-FileCopyrightText: 2026 Cezar M. Tigaret <cezar.tigaret@proton.me>
# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-License-Identifier: LGPL-2.1-or-later


#### BEGIN core python modules
import os  # noqa: I001
# import sys
import collections
# import traceback
import dataclasses
from dataclasses import (dataclass, MISSING, KW_ONLY)  # noqa: F401
import datetime
# import numbers
import inspect
import itertools
import more_itertools
import typing
# from traitlets import Bunch, HasTraits
# from copy import deepcopy
# import difflib
# import re as _re
# from enum import Enum, IntEnum
# from abc import ABC
#### END core python modules

#### BEGIN 3rd party modules
# try:
#     import mypy
# except:
#     print("Please install mypy first")
#     raise
import numpy as np
import quantities as pq
import matplotlib as mpl
from matplotlib import pyplot as plt
import neo
from neo.core.objectlist import ObjectList as NeoObjectList
import h5py
import pandas as pd # noqa
from tribool import Tribool
# import pyabf
import psygnal
# from psygnal import evented

from scipy import optimize # noqa
from treelib import (Tree, Node)

# import qtpy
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

    # from qtpy import sip
    # from qtpy.uic import loadUiType
    QAction = QtWidgets.QAction
    QActionGroup = QtWidgets.QActionGroup
    QShortcut = QtWidgets.QShortcut
    # __has_sip__ = True


# import matplotlib as mpl
# from core.pyqtgraph_patch import pyqtgraph as pg
#### END 3rd party modules

#### BEGIN pict.core modules
from core.basescipyen import BaseScipyenData # noqa
# from core.traitcontainers import DataBag
from core.prog import (safewrapper, with_doc,# noqa
                       get_func_param_types, scipywarn, timefunc, timemethod,
                       DescriptorGenericValidator)
from core.datasignal import (DataSignal, IrregularlySampledDataSignal) # noqa
from core.datazone import (DataZone, Interval) # noqa
from core.triggerevent import (DataMark, MarkType, TriggerEvent, TriggerEventType, ) # noqa
from core.triggerprotocols import TriggerProtocol, TriggerProtocolList # noqa
from core.typeenum import TypeEnum
from core.scipyendataclasses import (Episode, Schedule, ScipyenDataclass,
                                     getField, getFieldOrProperty) # noqa
from core import datatypes # noqa
from core.datatypes import (check_type, type2str) # noqa
from core import workspacefunctions # noqa
from core import signalprocessing as sigp # noqa
from core import utilities # noqa
from core import neoutils
from core import strutils
from core import curvefitting as crvf # noqa
from core import models # noqa

from core.utilities import (reverse_mapping_lookup, # noqa
                            get_index_for_seq,
                            sp_set_loc,
                            normalized_index,
                            unique,
                            GeneralIndexType)
from core.strutils import counter_suffix
from core.neoutils import (get_index_of_named_signal, concatenate_blocks) # noqa
from core import scipyen_quantities as scq # noqa
from core.scipyen_quantities import (unitsConvertible, checkTimeUnits, # noqa
                             checkElectricalCurrentUnits,
                             checkElectricalPotentialUnits,
                             checkRescale)

import core.pyabfbridge as pab

from core.deferredmeasures import *

from gui.cursors import (DataCursor, SignalCursor, SignalCursorTypes) # noqa

from ephys import ephys

from ephys.ephys_protocol import ElectrophysiologyProtocol

#from .patchneo import neo


#### END pict.core modules

# ### BEGIN forward class declarations
class SynapticPathway: pass
class PathwaysStimulationLayout: pass
# class PathwayTrials: pass
class SynapticPathwayList: pass
class RecordingSource: pass
# # class PathwayTrials: pass

# ### END   forward class declarations

class RecordingEpisodeType(TypeEnum):
    r"""
    Two fundamental types are defined:
    Monitoring - monitors (tracks) some electrophysiological behaviour over time,
        e.g. synaptic currents, spikes, etc

    Conditioning - applies to plasticity induction through electrophysiological means

    Further refinment is achieved by association with a specific procedure type,
    where it makes sense e.g., treatment (with a drug), recovery (for washout).

    In a RecordingSchedule, a Monitoring episode that follows a Conditioning episode
    is considered as a "chase" i.e. tracks the evolution of responses AFTER the
    conditioning.

    """
    Monitoring      = 1 # used for monitoring (tracking) the electrophysiological
                        # behaviour of a source (e.g., synaptic responses, somatic
                        # spiking, etc);
                        # this is the most common type of electrophysiology recording
                        # episode; associates procedure types such as null, other,
                        # or treatment; WARNING: be aware of non-sensical associations
                        # with other procedure types.

    Conditioning    = 2 # used for induction of plasticity (i.e. application of
                        # the induction protocol)

@with_doc(Episode, use_header=True, header_str = "Inherits from:")
@dataclass
class RecordingEpisode(Episode):
    r"""
    Specification of an electrophysiology recording episode.

    Specialization of scipyendataclasses.Episode

    An "episode" is a contiguous series of sweeps recorded under a common set
    of experimental conditions -- typically, a subset of a larger
    experiment where distinct sets of conditions are applied in sequence.

    However, the episode contains NO segment (or sweep) data: it only defines the
    sweep boundaries (first sweep index and the number of sweeps a.k.a ``nFrames``)
    that correspond to the actual experimental episode.

    Fields (constructor parameters):
    ================================

    • protocol: An ElectrophysiologyProtocol object.
        Currently, only pyabfbridge.ABFProtocol objects are supported.

    • episodeType: RecordingEpisodeType

    • stimLayout: pathway stimulation layout for this episode

    """
    _: KW_ONLY
    protocol: ElectrophysiologyProtocol | None = None

    episodeType: DescriptorGenericValidator = DescriptorGenericValidator( # noqa
        "episodeType", RecordingEpisodeType.Monitoring,
        RecordingEpisodeType)

    stimLayout: PathwaysStimulationLayout | None = dataclasses.field(default = None)

    def __hash__(self) -> int:
        return hash(
                (
                    self.name,
                    self.description,
                    self.begin,
                    self.end,
                    self.beginFrame,
                    self.nFrames,
                    self.procedure,
                    self.protocol,
                    self.episodeType
                )
            )

    def __repr__(self) -> str:
        ret = []
        ret.append(f"{self.__class__.__name__}(name='{self.name}', type={self.type.name}), with:")
        ret.append(f"\t{self.nFrames} frames")
        ret.append(f"\tbegin={self.begin}, end={self.end}")
        ret.append(f"\tbeginFrame={self.beginFrame}, nFrames={self.nFrames}")

        # ret.append(f"\tStimulus Layout: {self.stimulusLayout}")

        if isinstance(self.protocol, ElectrophysiologyProtocol):
            ret.append(f"\tProtocol name: {self.protocol.name}")

        return "\n".join(ret)

    def _repr_pretty_(self, p, cycle):
        supertxt = super().__repr__()

        if cycle:
            p.text(supertxt)
        else:
            p.text(supertxt)
            p.breakable()
            attr_repr = [" "]

            if isinstance(self.protocol, ElectrophysiologyProtocol):
                p.text("Protocol name:")
                attr_repr.append(f"\t{self.protocol.name}")

            with p.group(4 ,"",""):
                for t in attr_repr:
                    p.text(t)
                    p.breakable()
                p.text("\n")

            p.breakable()

    def toHDF5(self,group:h5py.Group, name:str, oname:str,
                       compression:str, chunks:bool, track_order:bool,
                       entity_cache:dict) -> h5py.Group:
        r"""Overrides datatypes.Episode.toHDF5"""

        from iolib import h5io
        target_name, obj_attrs = h5io.makeObjAttrs(self, oname=oname)
        cached_entity = h5io.getCachedEntity(entity_cache, self)
        if isinstance(cached_entity, h5py.Dataset):
            group[target_name] = cached_entity
            return cached_entity

        attrs = {
                x: getattr(self, x) for x in (
                    "name", "description",
                    "begin", "end",
                    "beginFrame", "nFrames",
                    "episodeType", "procedure",
                    )
                }

        objattrs = h5io.makeAttrDict(**attrs)
        obj_attrs.update(objattrs)

        if isinstance(name, str) and len(name.strip()):
            target_name = name

        entity = group.create_group(target_name, track_order=track_order)
        entity.attrs.update(obj_attrs)

        h5io.toHDF5(self.protocol, entity, name="protocol", oname="protocol",
                            compression=compression,chunks=chunks,
                            track_order=track_order,
                            entity_cache=entity_cache)

        h5io.storeEntityInCache(entity_cache, self, entity)

        return entity

    @classmethod
    def fromHDF5(cls, entity:h5py.Group, attrs: dict | None = None,
                 cache: dict = {}): # noqa

        from iolib import h5io
        if entity in cache:
            return cache[entity]

        attrs = h5io.attrs2dict(entity.attrs)

        protocol = h5io.fromHDF5(entity["protocol"], cache=cache)

        name=attrs["name"]
        description=attrs["description"]
        begin=attrs["begin"]
        end=attrs["end"]
        beginFrame=attrs["beginFrame"]
        nFrames=attrs["nFrames"]
        episodeType=attrs["episodeType"]
        procedure=attrs["procedure"]

        return cls(name=name, description=description, begin=begin, end=end,
                   beginframe=beginFrame, nFrames=nFrames, protocol=protocol,
                   episodeType=episodeType, procedure=procedure)

    @property
    def type(self) -> RecordingEpisodeType:
        return self.episodeType

    @type.setter
    def type(self, val:RecordingEpisodeType):
        if isinstance(val, RecordingEpisodeType):
            self.episodeType = val
        else:
            scipywarn(f"Expecting a RecordingEpisodeType, instead got {val}")

@with_doc(Schedule, use_header=True, header_str = "Inherits from:")
@dataclass
class RecordingSchedule(Schedule):
    r"""Sequence of RecordingEpisode objects"""
    allowed_contents: typing.ClassVar = (RecordingEpisode, )

    def toHDF5(self, group, name, oname, compression, chunks, track_order,
                       entity_cache) -> h5py.Group:
        # NOTE: 2024-07-20 18:48:45
        # although it inherits toHDF5 and fromHDF5 from
        # datatypes.Schedule, that method encodes datatype.Episode as h5py.Datasets
        # whereas here we need to encode RecordingEpisodes as h5py.Group
        from iolib import h5io
        # print(f"{self.__class__.__name__}.toHDF5: {self.name}")
        target_name, obj_attrs = h5io.makeObjAttrs(self, oname=oname)
        cached_entity = h5io.getCachedEntity(entity_cache, self)
        if isinstance(cached_entity, h5py.Dataset):
            group[target_name] = cached_entity
            return cached_entity

        attrs = {"name": getattr(self, "name", ""),
                 "description": getattr(self, "description", "")}

        objattrs = h5io.makeAttrDict(**attrs)
        obj_attrs.update(objattrs)

        if isinstance(name, str) and len(name.strip()):
            target_name = name

        entity = group.create_group(target_name, track_order=track_order)
        entity.attrs.update(obj_attrs)
        h5io.toHDF5(self.episodes, entity, name="episodes",
                            oname="episodes", compression=compression,
                            chunks=chunks, track_order=track_order,
                            entity_cache=entity_cache)

        h5io.storeEntityInCache(entity_cache, self, entity)
        return entity

    @classmethod
    def fromHDF5(cls, entity:h5py.Dataset, attrs: dict | None = None, cache: dict = {}): # noqa

        # NOTE: 2024-07-21 10:05:58 see NOTE: 2024-07-20 18:48:45

        from iolib import h5io
        if entity in cache:
            return cache[entity]

        attrs = h5io.attrs2dict(entity.attrs)

        name = attrs["name"]
        description = attrsget("description", "")

        episodes = h5io.fromHDF5(entity["episodes"], cache)

        return cls(name=name, description=description, episodes=episodes)

    @property
    def protocols(self) -> list[ElectrophysiologyProtocol]:
        return [e.protocol for e in self.episodes]

    @property
    def stimulationLayouts(self) -> list:
        return [e.stimLayout for e in self.episodes]

class SynapticPathwayType(TypeEnum):
    r"""
    Synaptic pathway type.
    Encapsulates: Null, Test, Control, Auxiliary, UserDefined

    A Test pathway is defined by the presence of a Conditioning episode between
    two non-Conditioning episodes - see RecordingEpisodeType class.

        A non-Conditioning episode is usually a Tracking episode, but can also be
        a Crosstalk or Drug episode.

        Where justified, the test pathway may be "conditioned" more than once.
        In this case, the Conditioning episodes MUST be separated by at least
        one non-Conditioning episode (usually a Tracking episode).

        In addition, there may be any number of Crosstalk, Drug and Washout
        applied either before, or after the Conditioning episode.

    The Control pathway is defined by the presence of at least one Tracking
        episode. No Conditioning episodes are allowed in a Control pathway.

    A combination of types IS NOT ALLOWED. The values were chosen to prevent
    ambiguities. Thus,

    Null    | Control   ⇒ Control       (1)
    Null    | Test      ⇒ Test          (2)
    Control | Test      ⇒ Auxiliary     (3)
    Control | Auxiliary ⇒ UserDefined   (4)

    Any value > 4 is invalid.

    """
    Null        = 0 # undefined; can associate any episode type, EXCEPT for Conditioning and Tracking
    Undefined   = Null
    Control     = 1 # can associate any episode type, EXCEPT for Conditioning
    Test        = 2 # can associate any episode type
    Auxiliary   = 3 # can associate any episode type, EXCEPT for Tracking;
                    # NOTE: this requirement is for analysis purpose only; the
                    # pathway can be activated during any type of episode, but
                    # synaptic responses do not need to be analysed during the
                    # tracking episodes.
                    # auxiliary pathways can be:
                    # • present along the tracking pathway, during tracking only
                    # • present along the induction pathway, during induction only
                    # • present throughout
    UserDefined = 4 # can associate any episode type, EXCEPT for Tracking (see above)

@dataclass
class SynapticStimulusChannel(ScipyenDataclass):
    r"""Logical association between digital or analog outputs and synaptic stimulation.

    Attributes:

    :name: the name of this synaptic simulus; default is 'stim'

    :channel: index or name of the output channel sending TTL triggers for a
        synaptic stimulation device e.g. stimulus isolation box, uncaging laser
        modulator, LED device, 𝑒𝑡𝑐,
        Optional; default is 0

        Channel indices are expected to be >= 0 and correspond to the
            logical channel indices in the acquisition protocol.
            To use in experiments THAT DO NOT USE synaptic stimuli, set
            `channel` to -1.

        Alternatively, specifying here a str (channel name) implies that the
        stimulus is emulated via a named DAC channel (usually as an analog boxcar
        waveform). This is because, at least in ABF acquisition protocols, only
        DAC channels can be named.

        NOTE that in GUI only integer values are used, to keep things simple.


    :dig: indicates the type of the digital trigger channel when the 'channel'
        field is an int:

        When True, the channel is a digital output,
        When False, the channel is a DAC that emulates TTL triggers; this is
            implied when `channel` is a str.

        Optional; default is True

    """
    name: str = "stim"
    channel: int | str | = 0
    dig: bool = True

    def __eq__(self, other) -> bool:
        ret = type(self) is type(other)
        if not ret:
            return ret

        ret &= all(getattr(self, n) == getattr(other, n) for n in (f.name for f in  dataclasses.fields(self)))

        return ret

    def __hash__(self) -> int:
        return hash((self.name, self.channel, self.dig))

    def toHDF5(self, group, name, oname, compression, chunks, track_order,
                       entity_cache) -> h5py.Dataset:

        from iolib import h5io

        _, obj_attrs = h5io.makeObjAttrs(self, oname=oname)
        cached_entity = h5io.getCachedEntity(entity_cache, self)
        if isinstance(cached_entity, h5py.Dataset):
            group[name] = cached_entity
            return cached_entity

        attrs = {"name": self.name, "channel": self.channel, "dig": self.dig}

        objattrs = h5io.makeAttrDict(**attrs)
        obj_attrs.update(objattrs)

        entity = group.create_dataset(name, data = h5py.Empty("f"),
                                      track_order=track_order)
        entity.attrs.update(obj_attrs)
        h5io.storeEntityInCache(entity_cache, self, entity)

        return entity

    @classmethod
    def fromHDF5(cls, entity: h5py.Dataset, attrs: dict | None = None,
                 cache:dict = {}): # noqa

        from iolib import h5io
        if entity in cache:
            return cache[entity]

        attrs = h5io.attrs2dict(entity.attrs)

        name = attrs["name"]
        channel = attrs["channel"]

        if isinstance(channel, np.int64):
            channel = int(channel)

        dig = attrs["dig"]
        if isinstance(dig, np.bool_):
            dig = bool(dig)

        return cls(name, channel, dig)

class SynapticStimulusChannelList(NeoObjectList):
    allowed_contents = (SynapticStimulusChannel, )

    def __init__(self, *items, name: str | None = None, parent: object = None):
        self.name = "" if not isinstance(name, str) else name
        self._items = []

        if len(items):
            if len(items) == 1:
                # if isinstance(items[0], typing.Sequence):
                #     items = items[0]
                #
                # elif isinstance(items[0], typing.Iterable):
                if isinstance(items[0], typing.Iterable):
                    items = list(items[0])

                else:
                    raise TypeError(f"Expecting a sequence, instead, got a {type(items[0]).__name__}")

            if any(
                not isinstance(i, self.allowed_contents)
                or not any(type(i).__name__ in n for n in list(map(lambda t: t.__name__, self.allowed_contents))) # noqa
                for i in items):
                raise TypeError(f"Can only contain {self.allowed_contents[0].__name__} objects, not {type(items[0]).__name__}")

            self._items = list(items)

        if parent is not None and ScipyenDataclass not in inspect.getmro(type(parent)):
            raise TypeError(f"Parent must be a ScipyenDataclass or None; got {type(parent).__name__} instead")

        self._parent = parent

    @property
    def parent(self) -> ScipyenDataclass | None:
        return self._parent

    def __iter__(self):
        """Implements ``iter(self)``"""
        # NOTE: 2026-09-02 20:32:36 -> this is a generator!
        yield from self._items

    def __delitem__(self, i: int) -> None:
        if len(self._items) == 0:
            return

        if i < len(self._items) and i >= -len(self._items):
            del(self._items[i])

        else:
            raise IndexError(f"Index {i} out of range for {len(self._items)} items")

    def __getitem__(self, i: int) -> SynapticStimulusChannel | None:
        """``x.__getitem__(y)`` implements the indexing statement ``x[y]``"""
        if len(self._items) == 0:
            raise IndexError(f"Index {i} out of range for {len(self._items)} items")

        if i < len(self._items) and i >= -len(self._items):
            return self._items[i]

        else:
            raise IndexError(f"Index {i} out of range for {len(self._items)} items")

    def __setitem__(self, i: int, value: SynapticStimulusChannel):
        if not isinstance(value, self.allowed_contents):
            raise TypeError(f"Can only contain {self.allowed_contents[0].__name__} objects, not {type(value).__name__}")

        if len(self._items) == 0:
            raise ValueError(f"Index {i} out of range for {len(self._items)} items")

        if i < len(self._items) and i >= -len(self._items):
            self._items[i] = value

        else:
            raise IndexError(f"Index {i} out of range for {len(self._items)} items")

    def __str__(self):
        """Return str(self)"""
        return f"<{self.__class__.__name__}> with {len(self._items)} {self.allowed_contents[0].__name__} objects"

    def __repr__(self):
        header = f"<{self.__class__.__name__}>"
        if isinstance(self.name, str) and len(self.name.strip()):
            header += f" '{self.name}'"

        s = [f"{header} with {len(self._items)} {self.allowed_contents[0].__name__} objects",
            ]

        if len(self._items):
            s[0]+= ":"
            s.extend(list(map(lambda p: f"{p[0]}: {p[1]}", enumerate(self._items)))) # noqa

        return "\n".join(s)

    def __len__(self):
        """Return len(self)"""
        return len(self._items)

    def _add_items(self, other: typing.Self, in_place=False) -> typing.Self:
        self._items = self._items + other._items
        return self

    def __add__(self, other):
        """Return self + other"""
        ret = self.__class__(self._items, parent=self.parent)
        if isinstance(other, self.__class__):
            return ret._add_items(other)

        elif isinstance(other, self.allowed_contents):
            ret._items.append(other)
            return ret

        elif (isinstance(other, typing.Sequence)
              and all(isinstance(o, self.allowed_contents) for o in other)):
            ret._items.extend(list(other))
            return ret

        else:
            return ret

    def __iadd__(self, other):
        """Return self"""
        if isinstance(other, self.__class__):
            return self._add_items(other, in_place=True)

        elif isinstance(other, self.allowed_contents):
            self._items.append(other)
            return self

        elif (isinstance(other, typing.Sequence)
              and all(isinstance(o, self.allowed_contents) for o in other)):
            self._items.extend(list(other))
            return self

        else:
            return self

    def __radd__(self, other):
        """Return other + self"""
        ret = self.__class__(self._items, parent=self.parent)
        if isinstance(other, self.__class__):
            return other._add_items(ret)

        elif isinstance(other, self.allowed_contents):
            ret._items.append(other)
            return ret

        elif (isinstance(other, typing.Sequence)
              and all(isinstance(o, self.allowed_contents) for o in other)):
            ret._items.extend(list(other))
            return ret
        else:
            return ret

    def append(self, obj):
        """
        Appends a SynapticStimulusChannel

        Parameters
        ----------
        obj: SynapticStimulusChannel

        """
        if not isinstance(obj, self.allowed_contents):
            raise TypeError(f"Can only append {self.allowed_contents[0].__name__} objects")

        self._items.append(obj)

    def extend(self, iterable):
        """Extends with additional SynapticStimulusChannel objects from an iterable

        Parameters
        ----------
        iterable: iterable[SynapticStimulusChannel]

        """
        if all (isinstance(o, self.allowed_contents) for o in iterable):
            self._items.extend(iterable)
        else:
            raise TypeError(f"Can only append {self.allowed_contents[0].__name__} objects")

    def insert(self, index:int, obj: object):
        if isinstance(obj, self.allowed_contents):
            self._items.insert(index, obj)
        else:
            raise TypeError(f"Can only insert {self.allowed_contents[0].__name__} objects")

    def clear(self):
        self._items.clear()

    def pop(self, index: int = -1, /,) -> object:
        return self._items.pop(index)

    def remove(self, obj:object):
        self._items.remove(obj)

    def reverse(self):
        return self.__class__(reversed(self._items))

    def count(self, obj) -> int:
        return self._items.count(obj)

    def index(self, *args):
        return self._index(*args)

def synstim(name:str, channel: int| None = None, dig: bool=True) -> SynapticStimulusChannel:
    r"""Shorthand constructor of SynapticStimulusChannel (saves typing)"""
    return SynapticStimulusChannel(name, channel, dig)

@dataclass
class AuxiliaryInput(ScipyenDataclass):
    r""" ADC for recording a signal other than the primary amplifier output.

    This can be, for example, a secondary amplifier output, 'copies' (or signal proxies)
    of digital TTLs or DAQ command output signals sent to the amplifier,
    output from auxiliary measurement device, 𝑒𝑡𝑐.).

    Attributes:
    ===========
    • name (str): name of this auxiliary input specification; default is 'aux_in'.
    • adc (int, str): index or name of the ADC channel used to record the auxiliary input.
    Optional; default is 0.
    • cmd (bool, None): default is None;
    when True, this is a 'copy' of a command signal, or of an appropriately chosen
        secondary amplifier output, as a 'proxy' of the command signal (e.g.
        membrane potential in voltage clamp, or membrane current in current clamp)¹;
    when False, this indicates that this auxiliary input is a copy or a trigger (TTL-like)
        signal (either from a digital output or from a DAC);
    when None, this auxiliary input carries any other signal NOT mentioned above.

    Channel indices are expected to be >= 0 and correspond to the logical channel ,
        indices in the acquisition protocol.\n ,
    Channel names are as assigned in the acquisition protocol (if available).

    NOTE: The order of parameters matters, unless they are given as name↦value pairs.

    ¹ In modern amplifiers the recording electrode switches between voltage measurement and current injection, ,
    with a high cycle rate; therefore, both membrane potential and current are theoretically available

"""
    name: str = "aux_in"
    adc: int = 0
    # adc: typing.Union[int, str] = 0
    cmd: Tribool = dataclasses.field(default_factory = Tribool) # reflects an input that "copies" a command signal

    def __eq__(self, other) -> bool:
        ret = type(self) == type(other)
        if not ret:
            return ret

        ret &= all(getattr(self, f) == getattr(other, f) for f in map(lambda f: f.name, datalasses.fields(self))) # noqa

        return ret

    def __hash__(self) -> int:
        return hash((self.name, self.adc, self.cmd))

    def toHDF5(self, group, name, oname, compression, chunks, track_order,
                       entity_cache) -> h5py.Dataset:
        from iolib import h5io
        target_name, obj_attrs = h5io.makeObjAttrs(self, oname=oname)
        cached_entity = h5io.getCachedEntity(entity_cache, self)
        if isinstance(cached_entity, h5py.Dataset):
            group[target_name] = cached_entity
            return cached_entity

        attrs = {"name":self.name, "adc":self.adc, "cmd":self.cmd}

        objattrs = h5io.makeAttrDict(**attrs)
        obj_attrs.update(objattrs)

        if isinstance(name, str) and len(name.strip()):
            target_name = name

        entity= group.create_dataset(target_name, h5py.Empty("f"),
                                     track_order=track_order)
        entity.attrs.update(obj_attrs)

        h5io.storeEntityInCache(entity_cache, self, entity)

        return entity

    @classmethod
    def fromHDF5(cls, entity:h5py.Dataset, attrs: dict | None = None,
                 cache: dict = {}): # noqa

        from iolib import h5io

        if entity in cache:
            return cache[entity]

        attrs = h5io.attrs2dict(entity.attrs)

        name=attrs["name"]
        adc =attrs["adc"]
        cmd =attrs["cmd"]

        return cls(name, adc, cmd)


# AuxiliaryInput.name.__doc__ = "str: name of the auxiliary input specification; default is 'aux_in'"
# AuxiliaryInput.adc.__doc__  = "int, str, None: index or name of the ADC channel used to record the auxiliary input; default is None."
# AuxiliaryInput.cmd.__doc__  = "Tribool, None: indicates if the auxiliary ADC records (is a proxy of) a clamping command signal (True), a trigger (TTL-like) signal (False) or any other analog input (None); default is None"

class AuxiliaryInputList(NeoObjectList):
    allowed_contents = (AuxiliaryInput, )

    def __init__(self, *items, name: str | None = None, parent: object = None):
        self.name = "" if not isinstance(name, str) else name
        self._items = []

        if len(items):
            if len(items) == 1 and isinstance(items[0], typing.Iterable):
                items = list(items[0])

            if any(
                not isinstance(i, self.allowed_contents)
                or not any(type(i).__name__ in n for n in (t.__name__ for t in self.allowed_contents))
                for i in items
                ):
                raise TypeError(f"Can only contain {self.allowed_contents[0].__name__} objects, not {type(item).__name__}")

            self._items = list(items)

        if parent is not None and ScipyenDataclass not in inspect.getmro(type(parent)):
            raise TypeError(f"Parent must be a ScipyenDataclass or None; got {type(parent).__name__} instead")

        self._parent = parent

    @property
    def parent(self) -> ScipyenDataclass | None:
        return self._parent

    def __iter__(self):
        """Implements ``iter(self)``"""
        yield from self._items

    def __delitem__(self, i: int) -> None:
        if len(self._items) == 0:
            return

        if i < len(self._items) and i >= -len(self._items):
            del(self._items[i])
        else:
            raise IndexError(f"Index {i} out of range for {len(self._items)} items")

    def __getitem__(self, i: int | slice | str) -> AuxiliaryInput | None:
        """``x.__getitem__(y)`` implements for the indexing statement ``x[y]``"""
        if len(self._items) == 0:
            raise IndexError(f"Index {i} out of range for {len(self._items)} items")

        if isinstance(i, int):
            if i < len(self._items) and i >= -len(self._items):
                return self._items[i]

            else:
                raise IndexError(f"Index {i} out of range for {len(self._items)} items")

        elif isinstance(i, slice):
            return self._items[i]

        elif isinstance(i, str):
            found = [x for x in filter(lambda x: x.name == i, self._items)]

            if len(found) == 0:
                raise IndexError("A pathway named '{i}' does not exist")

            if len(found) == 1:
                return found[0]

            return found

    def __setitem__(self, i: int, value: AuxiliaryInput):
        if not isinstance(value, self.allowed_contents):
            raise TypeError(f"Can only contain {self.allowed_contents[0].__name__} objects, not {type(value).__name__}")

        if not isinstance(i, int):
            raise TypeError("Elements can only be assigned through integer indexing")

        if len(self._items) == 0:
            raise ValueError(f"Index {i} out of range for {len(self._items)} items")

        if i < len(self._items) and i >= -len(self._items):
            self._items[i] = value

        else:
            raise IndexError(f"Index {i} out of range for {len(self._items)} items")

    def __str__(self):
        """Return str(self)"""
        return f"<{self.__class__.__name__}> with {len(self._items)} {self.allowed_contents[0].__name__} objects"

    def __repr__(self):
        header = f"<{self.__class__.__name__}>"
        if isinstance(self.name, str) and len(self.name.strip()):
            header += f" '{self.name}'"

        s = [f"{header} with {len(self._items)} {self.allowed_contents[0].__name__} objects",
            ]

        if len(self._items):
            s[0]+= ":"
            # s.extend(list(map(lambda p: f"{p[0]}: {p[1]}", enumerate(self._items))))
            s.extend([f"{p[0]}: {p[1]}" for p in enumerate(self._items)])

        return "\n".join(s)

    def __len__(self):
        """Return len(self)"""
        return len(self._items)

    def _add_items(self, other: typing.Self, in_place=False) -> typing.Self:
        self._items = self._items + other._items
        return self

    def __add__(self, other):
        """Return self + other"""
        ret = self.__class__(self._items, parent=self.parent)
        if isinstance(other, self.__class__):
            return ret._add_items(other)

        elif isinstance(other, self.allowed_contents):
            ret._items.append(other)
            return ret

        elif (isinstance(other, typing.Sequence)
              and all(isinstance(o, self.allowed_contents) for o in other)):
            ret._items.extend(list(other))
            return ret

        else:
            return ret

    def __iadd__(self, other):
        """Return self"""
        if isinstance(other, self.__class__):
            return self._add_items(other, in_place=True)

        elif isinstance(other, self.allowed_contents):
            self._items.append(other)
            return self

        elif (isinstance(other, typing.Sequence)
              and all(isinstance(o, self.allowed_contents) for o in other)):
            self._items.extend(list(other))
            return self

        else:
            return self

    def __radd__(self, other):
        """Return other + self"""
        ret = self.__class__(self._items, parent=self.parent)
        if isinstance(other, self.__class__):
            return other._add_items(ret)

        elif isinstance(other, self.allowed_contents):
            ret._items.append(other)
            return ret

        elif (isinstance(other, typing.Sequence)
              and all(isinstance(o, self.allowed_contents) for o in other)):
            ret._items.extend(list(other))
            return ret
        else:
            return ret

    def append(self, obj):
        """
        Appends an AuxiliaryInput

        Parameters
        ----------
        obj: AuxiliaryInput

        """
        if not isinstance(obj, self.allowed_contents):
            raise TypeError(f"Can only append {self.allowed_contents[0].__name__} objects")
        self._items.append(obj)

    def insert(self, index:int, obj: object):
        if isinstance(obj, self.allowed_contents):
            self._items.insert(index, obj)
        else:
            raise TypeError(f"Can only insert {self.allowed_contents[0].__name__} objects")

    def clear(self):
        self._items.clear()

    def extend(self, iterable):
        """Extends with additional AuxiliaryInput objects from an iterable

        Parameters
        ----------
        iterable: iterable[AuxiliaryInput]

        """
        if all (isinstance(o, self.allowed_contents) for o in iterable):
            self._items.extend(iterable)
        else:
            raise TypeError(f"Can only append {self.allowed_contents[0].__name__} objects")

    def pop(self, index: int = -1, /,) -> object:
        return self._items.pop(index)

    def remove(self, obj:object):
        self._items.remove(obj)

    def reverse(self):
        return self.__class__(reversed(self._items))

    def count(self, obj) -> int:
        return self._items.count(obj)

    def index(self, *args):
        return self._index(*args)

def auxinput(name:str, adc: int | None = None, cmd: bool | None =None) -> AuxiliaryInput:
    r"""Constructs a run-of-the-mill AuxiliaryInput"""
    if adc is None:
        adc = 0

    elif not isinstance(adc, int):
        raise TypeError(f"'adc' expected an int; instead, got {type(adc).__name__}")

    return AuxiliaryInput(name, adc, cmd)

@dataclass
class AuxiliaryOutput(ScipyenDataclass):
    r""" An auxiliary (analog — DAC — or a digital — DIG) output channel of the DAQ device.

    This channel is used for sending waveforms other than for clamping or synaptic
    stimulation (the latter being specified using SynapticStimulusChannel objects).

    Attributes:
    ===========
    • name (str): name of this auxiliary output specification; default is 'aux_out'.
    • channel (int, str): specifies the auxiliary output channel (index or name if a DAC channel, otherwise index only)
    Optional; default is 0.
    • digttl (bool or None): flag to indicate if the output is used to send out triggers, with:
    True ⇒ the auxiliary output is a DIG channel (hence sending out exclusively TTL-like waveforms)
    False ⇒ the auxiliary output is a DAC channel used to emulaate TTLs
    None ⇒ the auxiliary outoyut is a DAC channel used to send arbitrary¹ waveforms
    Optional, default is None.

    Channel indices are expected to be >= 0 and correspond to the logical channel
        indices in the acquisition protocol.
    Channel names are as assigned in the acquisition protocol (if available).

    NOTE: The order of parameters matters, unless they are given as name↦value pairs.

    ¹ From the range of waveforms available in the acquisition software.

"""
    name: str = "aux_out"
    channel: int = 0
    digttl: Tribool = Tribool() # noqa

    def __eq__(self, other) -> bool:
        ret = type(self) == type(other)
        if not ret:
            return ret

        ret &= all(getattr(self, fldname) == getattr(other, fldname) for fldname in (fld.name for fld in datalasses.fields(self)))

        return ret

    def __hash__(self) -> int:
        return hash((self.name, self.channel, self.digttl))

    def toHDF5(self, group, name, oname, compression, chunks, track_order,
                       entity_cache) -> h5py.Dataset:

        from iolib import h5io
        target_name, obj_attrs = h5io.makeObjAttrs(self, oname=oname)
        cached_entity = h5io.getCachedEntity(entity_cache, self)
        if isinstance(cached_entity, h5py.Dataset):
            group[target_name] = cached_entity
            return cached_entity

        attrs = {"name":self.name, "channel":self.channel, "digttl":self.digttl}

        objattrs = h5io.makeAttrDict(**attrs)
        obj_attrs.update(objattrs)

        if isinstance(name, str) and len(name.strip()):
            target_name = name

        entity= group.create_dataset(target_name, h5py.Empty("f"),
                                     track_order=track_order)
        entity.attrs.update(obj_attrs)

        h5io.storeEntityInCache(entity_cache, self, entity)

        return entity

    @classmethod
    def fromHDF5(cls, entity: h5py.Dataset, attrs: dict | None = None, cache: dict = {}):  # noqa: B006
        from iolib import h5io

        if entity in cache:
            return cache[entity]

        attrs = h5io.attrs2dict(entity.attrs)

        name=attrs["name"]
        channel =attrs["channel"]
        digttl =attrs["digttl"]

        return cls(name, channel, digttl)

class AuxiliaryOutputList(NeoObjectList):
    allowed_contents = (AuxiliaryOutput, )

    def __init__(self, *items, name: str | None = None, parent: object = None):
        self.name = "" if not isinstance(name, str) else name
        self._items = []

        if len(items):
            if len(items) == 1 and isinstance(items[0], typing.Sequence):
                items = items[0]

            if any(
                not isinstance(i, self.allowed_contents)
                or not any(type(i).__name__ in n for n in (t.__name__ for t in self.allowed_contents))
                for i in items):
                raise TypeError(f"Can only contain {self.allowed_contents[0].__name__} objects, not {type(item).__name__}")

            self._items = list(items)

        if parent is not None and ScipyenDataclass not in inspect.getmro(type(parent)):
            raise TypeError(f"Parent must be a ScipyenDataclass or None; got {type(parent).__name__} instead")

        self._parent = parent

    @property
    def parent(self) -> ScipyenDataclass | None:
        return self._parent

    def __iter__(self):
        """Implements ``iter(self)``"""
        yield from self._items

    def __delitem__(self, i: int) -> None:
        if len(self._items) == 0:
            return

        if i < len(self._items) and i >= -len(self._items):
            del(self._items[i])

        else:
            raise IndexError(f"Index {i} out of range for {len(self._items)} items")

    def __getitem__(self, i: int | slice | str) -> AuxiliaryOutput | None:
        """``x.__getitem__(y)`` implements the indexing statement ``<==> x[y]``"""
        if len(self._items) == 0:
            raise IndexError(f"Index {i} out of range for {len(self._items)} items")

        if isinstance(i, int):
            if i < len(self._items) and i >= -len(self._items):
                return self._items[i]

            else:
                raise IndexError(f"Index {i} out of range for {len(self._items)} items")

        elif isinstance(i, slice):
            return self._items[i]

        elif isinstance(i, str):
            found = [x for x in filter(lambda x: x.name == i, self._items)]

            if len(found) == 0:
                raise IndexError("A pathway named '{i}' does not exist")

            if len(found) == 1:
                return found[0]

            return found

    def __setitem__(self, i: int, value: AuxiliaryOutput):
        if not isinstance(value, self.allowed_contents):
            raise TypeError(f"Can only contain {self.allowed_contents[0].__name__} objects, not {type(value).__name__}")

        if not isinstance(i, int):
            raise TypeError("Elements can only be assigned through integer indexing")

        if len(self._items) == 0:
            raise ValueError(f"Index {i} out of range for {len(self._items)} items")

        if i < len(self._items) and i >= -len(self._items):
            self._items[i] = value

        else:
            raise IndexError(f"Index {i} out of range for {len(self._items)} items")

    def __str__(self):
        """Return str(self)"""
        return f"<{self.__class__.__name__}> with {len(self._items)} {self.allowed_contents[0].__name__} objects"

    def __repr__(self):
        header = f"<{self.__class__.__name__}>"
        if isinstance(self.name, str) and len(self.name.strip()):
            header += f" '{self.name}'"

        s = [f"{header} with {len(self._items)} {self.allowed_contents[0].__name__} objects",
            ]

        if len(self._items):
            s[0]+= ":"
            # s.extend(list(map(lambda p: f"{p[0]}: {p[1]}", enumerate(self._items))))
            s.extend([f"{p[0]}: {p[1]}" for p in enumerate(self._items)])

        return "\n".join(s)

    def __len__(self):
        """Return len(self)"""
        return len(self._items)

    def _add_items(self, other: typing.Self, in_place=False) -> typing.Self:
        self._items = self._items + other._items
        return self

    def __add__(self, other):
        """Return self + other"""
        ret = self.__class__(self._items, parent=self.parent)
        if isinstance(other, self.__class__):
            return ret._add_items(other)

        elif isinstance(other, self.allowed_contents):
            ret._items.append(other)
            return ret

        elif (isinstance(other, typing.Sequence)
              and all(isinstance(o, self.allowed_contents) for o in other)):
            ret._items.extend(list(other))
            return ret

        else:
            return ret

    def __iadd__(self, other):
        """Return self"""
        if isinstance(other, self.__class__):
            return self._add_items(other, in_place=True)

        elif isinstance(other, self.allowed_contents):
            self._items.append(other)
            return self

        elif (isinstance(other, typing.Sequence)
              and all(isinstance(o, self.allowed_contents) for o in other)):
            self._items.extend(list(other))
            return self

        else:
            return self

    def __radd__(self, other):
        """Return other + self"""
        ret = self.__class__(self._items, parent=self.parent)
        if isinstance(other, self.__class__):
            return other._add_items(ret)

        elif isinstance(other, self.allowed_contents):
            ret._items.append(other)
            return ret

        elif (isinstance(other, typing.Sequence)
              and all(isinstance(o, self.allowed_contents) for o in other)):
            ret._items.extend(list(other))
            return ret
        else:
            return ret

    def append(self, obj):
        """
        Appends an AuxiliaryOutput

        Parameters
        ----------
        obj: AuxiliaryOutput

        """
        if not isinstance(obj, self.allowed_contents):
            raise TypeError(f"Can only append {self.allowed_contents[0].__name__} objects")
        self._items.append(obj)

    def insert(self, index:int, obj: object):
        if isinstance(obj, self.allowed_contents):
            self._items.insert(index, obj)
        else:
            raise TypeError(f"Can only insert {self.allowed_contents[0].__name__} objects")

    def clear(self):
        self._items.clear()

    def extend(self, iterable):
        """Extends with additional AuxiliaryOutput objects from an iterable

        Parameters
        ----------
        iterable: iterable[AuxiliaryOutput]

        """
        if all (isinstance(o, self.allowed_contents) for o in iterable):
            self._items.extend(iterable)
        else:
            raise TypeError(f"Can only append {self.allowed_contents[0].__name__} objects")

    def pop(self, index: int = -1, /,) -> object:
        return self._items.pop(index)

    def remove(self, obj:object):
        self._items.remove(obj)

    def reverse(self):
        return self.__class__(reversed(self._items))

    def count(self, obj) -> int:
        return self._items.count(obj)

    def index(self, *args):
        return self._index(*args)


def auxoutput(name: str, channel: int | None =None, digttl: bool | None = None) -> AuxiliaryOutput:
    r"""Constructs a run-of-the-mill AuxiliaryOutput"""
    if channel is None:
        channel = 0

    if not isinstance(channel, int):
        raise TypeError(f"'channel' expected an int; instead, got {type(channel).__name__}")

    return AuxiliaryOutput(name, channel, digttl)

@dataclass
class PathwaysCrossTalk(ScipyenDataclass):
    r"""Encapsulates an ordered pair of synaptic pathways tested for crosstalk.

"""
    path0: SynapticPathway | str | int = dataclasses.field(default_factory=SynapticPathway)
    path1: SynapticPathway | str | int = dataclasses.field(default_factory=SynapticPathway)

    def __hash__(self) -> int:
        return hash((self.path0, self.path1))

@dataclass
class SweepPathCommands(ScipyenDataclass):
    r"""Encapsulates the DAC and DIG commands sent to the pathway during a given
    sweep.

    DAC commands:
    =============

    These are digital-to-anlog signals sent to the amplifier as "command" signals
    in voltage- or current-clamp.

    In the pClamp software, these commands are configured and sent to the pathway
    during specific sweep recording subintervals known as "Epochs", and represented
    in Scipyen as AbfEpoch objects.



    DIG commands:
    =============
    The commands sent via digital channels (DIG) are TTL signals that trigger
    external devices, such as stimulus isolation boxes, image acquisition or
    photostimulation devices, etc.

    TTL triggers:
    =============
    Theoretically there are two ways to send TTL triggers:

    1. via DIG channels (see above)

    2. via analog waveforms through a DAC channel *NOT* used as voltage- or
    current-clamp command channel.

        These pulses are typically short (~ 1 ms) boxcar waveforms of ±5V
    amplitude, with their polarity depending on what the triggered device expects.

    Scipyen represents TTL triggers as TriggerEvent objects that inherit from
    the neo.Event clss and are uniquely defined by the following attributes:

    * ``times``: a Quantity array of time stamps of the actual triggers, acommodating
        a single TTL 'pulse', or a train of TTL signals ('TTL train')

    * ``name``: the name of the TriggerEvent object

    * ``labels``: the label associated with each element in the ``times`` array

    * ``type``: a TriggerEventType enum value indicating the semantic role of the
        trigger:

        * undefined

        * presynaptic

        * postsynaptic

        * photostimulation

        * imaging_frame

        * imaging_line

        * sweep

        * user

    In the context of a "synaptic pathway", the trigger events used for synaptic
    stimulation should have 'presynaptic' ``type``.

    """
    pathway: SynapticPathway = dataclasses.field(default_factory=SynapticPathway)
    abfEpochs: dict = dataclasses.field(default_factory = dict)
    triggers: typing.Sequence[TriggerEvent] = dataclasses.field(default_factory = list)

    def __hash__(self) -> int:
        return hash((self.pathway, self.abfEpochs, self.triggers))

class PathwaysStimulationLayout:
    r"""Represents the sequence of pathway stimulations per recorded sweep.

    Applies to electrophysiology recordings obtained with episodic stimulation (i.e.
    in 'sweeps')

    .. |nbsp| unicode:: 0xA0
        :trim:

    This helps identifying cases where an protocol is configured to |nbsp|
    digitally stimulate more than one synaptic pathway during the same sweep.

    This strategy is typically used to test cross-talk, or overlap, between two synaptic |nbsp|
    pathways based on short-term plasticity phenomena such as paired-pulse |nbsp|
    facilitation, reporting the order in which |nbsp|
    the pathways are individually stimulated, in each sweep.


    The layout is stored as a (possibly empty) mapping key -> value, where:

        :key: index (``int``) of sweep in the protocol (0-based)

        :value: a ``list`` of tuples (X, Y, Z) with

            :X: SynapticPathway object (or name, or index)

            :Y: Dict mapping ABFEpoch number to a tuple of ABFEpoch and its role (see parseEpochs) for this pathway & sweep combination

            :Z: List of TriggerEvent objects with the time stamps for the activation of the SynapticPathway object X

            This captures the case when more than one pathway is activated during the same sweep.


    .. note::
        The fundamental difference from the ``getPathwayStimulationSequence`` function |nbsp|
    is that this class reports *which synaptic pathway* is stimulated during every |nbsp|
    protocol sweep, and *when* is that pathway stimulated, relative to the start of that sweep. |nbsp|
    In contrast, the ``getPathwayStimulationSequence`` function reports the sweep number(s) |nbsp|
    where a given ``SynapticPathway`` is stimulated, and the stimulation times within that sweep.

    Examples:
    ---------

    Example 1:
    ==========

    Consider a ``RecordingSource`` object "source" defining two SynapticPathway objects, |nbsp|
    and an ``ABFProtocol`` object "protocol" configured to deliver a pair of stimuli |nbsp|
    to each pathway, respectively via digital channels DIG 0 and DIG 1, on alternative sweeps. |nbsp|

    ::

        source = twoPathwaysSource(0, 0, name="Two-pathways CA3-CA1 EPSCs")

    The stimulus pair is delivered at 0.26562 s since the start of the sweep, with 50 ms inter-stimulus interval) , according |nbsp|
    to the schematic below.

    .. note::
        In this example there is one epoch triggering a pathway in |nbsp|
        all sweeps, but the epochs uses a TTL train instead of a pulse.


    ::

        sweep 0 (even sweeps):

            path 0 (DIG 0)  ______|_|_________

            path 1 (DIG 1)  __________________



        sweep 1 (odd sweeps):

            path 0 (DIG 0)  __________________

            path 1 (DIG 1)  ______|_|_________


        PathwaysStimulationLayout(source.pathways, protocol, reportPathNames=True)

        ->

        {0: [('path0', {}, [TriggerEvent 'presynaptic' (presynaptic): EPSC0@0.26562 s, EPSC1@0.31562 s])],
        1: [('path1', {}, [TriggerEvent 'presynaptic' (presynaptic): EPSC0@0.26562 s, EPSC1@0.31562 s])]}


    Example 2:
    ==========
    The same source as in Example 1, but the protocol stimulates the pathways |nbsp|
    according to the scheme below (NOTE: a 'cross-talk' layout):


    ::

        sweep 0 (even sweeps):

            path 0 (DIG 0)  ______|___________

            path 1 (DIG 1)  ________|_________


        sweep 1 (odd sweeps):

            path 0 (DIG 0)  ________|_________

            path 1 (DIG 1)  ______|___________


    .. note::
        The postsynaptic cells still receives a pair of synaptic stimuli, but each |nbsp|
        stimulus in the pair comes via a *distinct* pathway; the *order* in which the |nbsp|
        pathways are stimulated is *different* in subsequent sweeps. Stimulus timings |nbsp|
        are as in Exmaple 1, above.

    ::

        PathwaysStimulationLayout(source.pathways, protocol, reportPathNames=True)

        ->

        {0: [('path0', {}, [TriggerEvent 'presynaptic' (presynaptic): ['EPSC0']@[0.2656] s]),
            ('path1', {}, [TriggerEvent 'presynaptic' (presynaptic): ['EPSC0']@[0.3156] s])],
        1: [('path1', {}, [TriggerEvent 'presynaptic' (presynaptic): ['EPSC0']@[0.2656] s]),
            ('path0', {}, [TriggerEvent 'presynaptic' (presynaptic): ['EPSC0']@[0.3156] s])]}



    """
    def __init__(self, source: RecordingSource | typing.Sequence[SynapticPathway],
                 protocol: ElectrophysiologyProtocol, /,
                 temporalOrder: bool = True,
                 **kwargs,
                 ):
        r"""Constructor for PathwaysStimulationLayout.

        .. |nbsp| unicode:: 0xA0
            :trim:

        Parameters:
        -----------

        :pathways: sequence (tuple or list) of ``SynapticPathway`` objects

        :protocol: Acquisition protocol used in the experiment. Currently, only Clampex |nbsp|
            protocols (``ABFProtocol`` objects) are supported.

        :temporalOrder: When ``True`` (default), the reported pathway stimulation sequence |nbsp|
            reflects the temporal order of the pathway stimulations (see Examples, below) |nbsp|

            When ``False`` the reported pathway stimulation sequence reflects the |nbsp|
            order of the pathways in the pathways sequence (``pathways`` parameter).
        """
        # print(f"{self.__class__.__name__}.__init__: kwargs = {kwargs}")
        if isinstance(source, RecordingSource):
            assert len(source.pathways) and all(isinstance(p, SynapticPathway) for p in source.pathways), "'source' must be a RecordingSource with a non-empty sequence of SynapticPathway objects"
            self._source_ = source
            self._pathways_ = source.pathways

        elif isinstance(source, typing.Sequence):
            assert len(source) and all(isinstance(p, SynapticPathway) for p in source), "'source' must be a sequence of SynapticPathway objects"
            adc = source[0].adc
            dac = source[0].dac
            assert all(p.adc == adc for p in source[1:]), "All synaptic pathways should use the same ADC channel"
            assert all(p.dac == dac for p in source[1:]), "All synaptic pathways should use the same DAC channel"
            electrodeMode = kwargs.pop("electrodeMode", None)
            assert isinstance(electrodeMode, ephys.ElectrodeMode), f"The 'electrodeMode' keyword parameter must be specified with an ephys.ElectrodeMode enum value; got {type(electrodeMode).__name__} instead"
            name = kwargs.pop("name", None)
            assert (isinstance(name, str) and len(name.strip()) > 0), f"The 'name' keyword parameter must be specified with a non empty string; instead got {name}"

            self._pathways_ = source
            syn = tuple(map(lambda p: p.stimulus, self._pathways_)) # noqa
            self._source_ = RecordingSource(name, adc, dac, syn, electrodeMode = electrodeMode)

        else:
            raise TypeError(f"'source' must be a RecordingSource or a sequence of SynapticPathway objects; instead got {type(source).__name__}")

        assert isinstance(protocol, ElectrophysiologyProtocol), f"'protocol' expected to be an ABFProtocol; instead got a  {type(protocol).__name__}"
        self._protocol_ = protocol

        self.name = kwargs.pop("name", self.__class__.__name__)
        self.description = kwargs.pop("description", "")

        self._layout_ = self._parseLayout_(temporalOrder)

    def _parseLayout_(self, temporalOrder: bool = True) -> dict:
        stimulusLayout = {}

        stimByPaths = tuple((p, getPathwayStimulationSequence(p, self._protocol_)) for p in self._pathways_)

        for sweep in range(self._protocol_.nSweeps):
            for path, pStim in stimByPaths:
                if sweep in pStim:
                    triggers = pStim[sweep]
                    epochsDict = parseEpochs(path, self._protocol_, sweep)

                    sPC = SweepPathCommands(pathway=path, abfEpochs=epochsDict,
                                            triggers=triggers)

                    if sweep in stimulusLayout:
                        stimulusLayout[sweep].append(sPC)

                    else:
                        stimulusLayout[sweep] = [sPC]

        if temporalOrder:
            for sweep in stimulusLayout: # noqa
                pps = sorted(stimulusLayout[sweep],
                            key = lambda sPC: min(tr.times[0] for tr in sPC.triggers))
                            # key = lambda sPC: min(list(map(lambda tr: tr.times[0], sPC.triggers)))
                            # )

                stimulusLayout[sweep] = pps

        return stimulusLayout

    @property
    def protocol(self):
        r"""The ABFProtocol used to generate this PathwaysStimulationLayout instance"""
        return self._protocol_

    @property
    def pathways(self):
        r"""The SynapticPathways associated with this instance of PathwaysStimulationLayout"""
        return self._pathways_

    @property
    def source(self) -> RecordingSource:
        return self._source_

    @property
    def electrodeMode(self) -> ephys.ElectrodeMode:
        return self._source_.electrodeMode

    @property
    def sweeps(self) -> dict[int, list[SweepPathCommands]]:
        r"""Underlying dictionary holding the layout.
        .. |nbsp| unicode:: 0xA0
            :trim:

        This is a **read-only** mapping of sweep indexes (``int``) to sequences of |nbsp|
        SweepPathCommands objects, which is populated by "parsing" an ABFProtocol.
        """
        return self._layout_

    @property
    def pathwaysADCs(self):
        yield from (self.protocol.getADC(pathway.adc) for pathway in self.pathways)

    def embedProtocolEpochWithRole(self, data: neo.Block, role: pab.ABFEpochRole,
                         pathway: int | SynapticPathway, /,
                         sweep: int | None = None,
                         ensureUnique: bool = False,
                         isTrial: bool = False,
                         forceAppend: bool = False):
        if isinstance(pathway, int):
            pathway = self.pathways[pathway]

        if not isinstance(sweep, int):
            sweeps = self.getSweepsForPathway(pathway)

        else:
            sweeps = sweep


        epochs = self.getEpochsWithRole(pathway, role, ensureUnique, sweeps, asNeoEpoch=True)

        if isinstance(epochs, neo.Epoch):
            if isinstance(sweeps, int):
                self.embedEpochInData(epochs, data, sweeps)
            else:
                for sweep in sweeps:
                    self.embedEpochInData(epochs, data, sweep)

        elif isinstance(epochs, dict):
            for sweep, ep in epochs.items():
                if isinstance(ep, neo.Epoch):
                    self.embedEpochInData(ep, data, sweep)
                else:
                    for e in ep:
                        self.embedEpochInData(e, data, sweep)

    def getProtocolEpochs(self, pathway: int | SynapticPathway, /, sweep: int | None = None) -> tuple:
        if isinstance(pathway, int):
            pathway = self.pathways[pathway]

        if not isinstance(sweep, int):
            sweeps = self.getSweepsForPathway(pathway)

        else:
            sweeps = sweep

        if isinstance(sweeps, int):
            sweep = sweeps
            protocolSweepStart = self.protocol.getSweepTime(sweep)
            epoch = self.protocol.getEpochsTable(sweep, self.source.dac, asNeoEpoch=True)

        elif isinstance(sweeps, typing.Sequence) and all(isinstance(sweep, int) for sweep in sweeps):
            if len(sweeps) == 1:
                sweep = sweeps[0]
                protocolSweepStart = self.protocol.getSweeptime(sweep)
                epoch = self.protocol.getEpochsTable(sweeps, self.source.dac, asNeoEpoch=True)

            else:
                protocolSweepStart = [self.protocol.getSweeptime(sweep) for sweep in sweeps]
                epoch = [self.protocol.getEpochsTable(sweep, self.source.dac, asNeoEpoch=True) for sweep in sweeps]
                sweep = sweeps[-1]

        else:
            raise RuntimeError("Cannot get sweeps for pathway")

        return epoch, protocolSweepStart, sweep

    def embedProtocolEpochs(self, data: neo.Block, pathway: int | SynapticPathway, /,
                                  sweep: int | None = None,
                                  isTrial: bool = False,
                                  forceAppend: bool = False):
        # ATTENTION: 2026-12-20 00:07:50 TODO
        # • if data is a recorded Trial then the epoch needs to be embedded in the segment
        # that correspond to the sweep
        #
        # • if data is a synthetic Block (i.e. with concatenated sweeps for the SAME pathway)
        #   then the epoch needs to be embedded in every segment
        #
        # For now, by default, we consider data to be a synthetic block (`isTrial` is False)

        epoch, protocolSweepStart, sweep = self.getProtocolEpochs(pathway, sweep)

        if isTrial:
            assert len(data.segments) == self.protocol.nSweeps, f"Mismatch between the number of protocol sweeps ({self.protocol.nSweeps}) and the number of segments in data ({len(data.segments)})"

            if isinstance(sweeps, typing.Sequence):
                for ks, sweep in enumerate(sweeps):
                    if isinstance(epoch, neo.Epoch):
                        self.embedEpochInData(epoch, data, sweep, protocolSweepStart[ks], forceAppend)

                    elif isinstance(epoch, typing.Sequence) and all(isinstance(e, neo.Epoch) for e in epoch):
                        self.embedEpochInData(epoch[ks], data, sweep, protocolSweepStart[ks], forceAppend)

                    else:
                        raise RuntimeError(f"Invalid epoch specification: {epoch}")

            elif isinstance(sweeps, int):
                if isinstance(epoch, neo.Epoch):
                    self.embedEpochInData(epoch, data, sweeps, protocolSweepStart, forceAppend)

                elif isinstance(epoch, typing.Sequence) and all(isinstance(e, neo.Epoch) for e in epoch):
                    self.embedEpochInData(epoch[ks], data, sweeps, protocolSweepStart, forceAppend)

                else:
                    raise RuntimeError(f"Invalid epoch specification: {epoch}")

            else:
                raise RuntimeError(f"Invalid sweep specification: {sweeps}")

        else:
            # here `sweeps` should be a single int, because ALL segments in data belong to the same
            # pathway (hence should contain data recorded in the same sweep across multiple trials)
            if isinstance(epoch, typing.Sequence):
                raise RuntimeError(f"Too many epochs ({len(epoch)}) for a concatenated pathway block")

            for k in range(len(data.segments)):
                self.embedEpochInData(epoch, data, k, protocolSweepStart, forceAppend)

    def getSweepsForPathway(self, pathway: SynapticPathway | int) -> int | tuple[int] | None:
        result = []
        if isinstance(pathway, int):
            pathway = self.pathways[pathway]

        for sweep, sPCs in self.sweeps.items():
            if len(sPCs) == 0:
                continue

            for sPC in sPCs:
                if sPC.pathway == pathway:
                    result.append(sweep)

        if len(result) > 1:
            return tuple(result)

        elif len(result) == 1:
            return result[0]

    def embedEpochInData(self, epoch: neo.Epoch, data: neo.Block, sweep: int,
                           protocolSweepStart: pq.Quantity,
                           forceAppend:bool=False):
        # NOTE: 2026-12-20 00:38:02:
        # By design, all signals in a segment should have the same (time) domain
        signal = None
        if len(data.segments[sweep].analogsignals):
            signal = data.segments[sweep].analogsignals[0]
            t0 = signal.t_start

        elif len(data.segments[sweep].irregularlysampledsignals):
            signal = data.segments[sweep].irregularlysampledsignals[0]
            t0 = signal.t_start

        elif len(data.segments[sweep].spiketrains):
            signal = data.segments[sweep].spiketrains[0]
            t0 = signal.times[0]

        elif len(data.segments[sweep].events):
            signal = data.segments[sweep].events[0]
            t0 = signal.times[0]
        else:
            t0 = 0*pq.s

        # print(f"{self.__class__.__name__}.embedEpochInData(sweep={sweep}, protocolSweepStart = {protocolSweepStart}) -> t0 = {t0}")

        if signal is not None:
            if epoch.units != signal.times.units:
                if not unitsConvertible(epoch.units, signal.times.units):
                    raise ValueError(f"Cannot embed epoch with {epoch.times.units} domain units when signals have {signal.times.units} domain units")

                # NOTE: 2026-12-20 00:32:18
                # because times and duration and read-only in a neo.Epoch,
                # a new Epoch MUST be created here
                times = epoch.times.rescale(signal.times.units)
                durations = epoch.durations.rescale(signal.times.units)

                newEpoch = neo.Epoch(times = times, durations=durations, units = times.units,
                                        name = epoch.name, labels = epoch.labels,
                                        **epoch.annotations)

            newEpoch = ephys.adapt_location_to_lower_domain_bounds(newEpoch, protocolSweepStart, t0)

        else:
            newEpoch = epoch

        if neoutils.contains(data.segments[sweep].epochs, newEpoch):
            scipywarn(f"An epoch named {epoch.name} already exists")
            if not forceAppend:
                return

        data.segments[sweep].epochs.append(newEpoch)




    def _getSweepEpochsWithRoleForPathway_(self, pathway: SynapticPathway | int, sweep: int,
                            role: pab.ABFEpochRole,
                            ensureUnique: bool = True,
                            asNeoEpoch: bool = False) -> pab.ABFEpoch | list[pab.ABFEpoch] | None:
        if isinstance(pathway, int):
            pathway = self.pathways[pathway]

        assert isinstance(pathway, SynapticPathway), f"'pathway' expected to be an SynapticPathway; instead, got a {type(pathway).__name__}"
        assert isinstance(role, pab.ABFEpochRole), f"'role' expected to be an ABFEpochRole; instead, got a {type(role).__name__}"

        # sPC is a sweep/pathway combination
        # sweepSPCs = list(filter(lambda sPC: sPC.pathway == pathway, self.sweeps[sweep]))
        sweepSPCs = [sPC for sPC in self.sweeps[sweep] if sPC.pathway==pathway] #list(filter(lambda sPC: sPC.pathway == pathway, self.sweeps[sweep]))

        if len(sweepSPCs) == 0:
            scipywarn(f"No SweepPathCommands found for pathway {pathway}")
            return

        if len(sweepSPCs) > 1:
            scipywarn(f"Pathway {pathway.name} has multiple SweepPathCommands entries for sweep {sweep}; will use the first one!")

        sPC = sweepSPCs[0]

        if len(sPC.abfEpochs) == 0:
            scipywarn(f"No ABF EPochs for this {sPC}")
            return

        # -> list of lists; inner lists are pairs of epoch, epoch role!
        # epochs_roles = list(filter(lambda e: e[1] == role, sPC.abfEpochs.values()))
        epochs_roles = [e for e in sPC.abfEpochs.values() if e[1] == role] # list(filter(lambda e: e[1] == role, sPC.abfEpochs.values()))

        if len(epochs_roles) == 0:
            scipywarn(f"No ABF EPochs with role {role}")
            return

        if len(epochs_roles) > 1:
            if ensureUnique:
                scipywarn(f"There are {len(epochs_roles)} membrane test epochs for pathway {pathway.name} in sweep {sweep}; will use the first one!")
                e = epochs_roles[0][0]
                return self._protocol_.getNeoEpoch(epoch=e, dac=pathway.dac, sweep=sweep) if asNeoEpoch else e

            else:
                return [self._protocol_.getNeoEpoch(epoch=e[0], dac=pathway.dac, sweep=sweep) if asNeoEpoch else e[0] for e in epochs_roles]
                # return list( # noqa
                #     map(
                #         lambda e: self._protocol_.getNeoEpoch(epoch=e[0], dac=pathway.dac, sweep=sweep) if asNeoEpoch else e[0],
                #         epochs_roles
                #         )
                #     )

        else:
            e = epochs_roles[0][0]
            return self._protocol_.getNeoEpoch(epoch=e, dac=pathway.dac, sweep=sweep) if asNeoEpoch else e

    def __hash__(self) -> int:
        return hash(
                (
                    self.name,
                    self.description,
                    self._protocol_,
                    self._source_,
                    self._pathways_,
                    self._layout_
                )
            )

    def getEpochsWithRole(self, pathway: SynapticPathway | int, role: pab.ABFEpochRole,
                         ensureUnique: bool = False,
                         sweep: int | typing.Sequence[int] | None = None,
                         asNeoEpoch: bool = False) -> dict | list | None:
        r"""Queries the epoch(s) fulfilling a specific role.

        .. |nbsp| unicode:: 0xA0
        :trim:

        Searches and returns the epochs that fulfil a specific role (see ABFEpochRole) |nbsp|
        on a given pathway, during a given sweep.


        Parameters:
        -----------
        :pathway: Must exist in the stimulation layout; when an int, this is the index of the pathway in the layout

        :role: Specific role for the Epoch. See ABFEpochRole enumeration for details.

        :ensureUnique: When True, warns if the stimulation layout for a specific pathway & sweep
            combination has more than one ABF epoch with the specified role, and returns
            the first epoch that was found. When False (the default) the method returns
            a sequence of epochs or just an epoch, if there is only one fulfilling the role.

        :sweep: Optional, default is None. When None, the method will query the stimulus
            layout for all the sweeps where the specified pathway is recorded. When an int,
            the query will be restricted to the combination of pathway and the specified sweep,
            if it exists in the stimulus layout.

            When specified, the sweep must correspond to the protocol sweep where `pathway` is used.

        :asNeoEpoch: When True, the epochs will be returned as neo.Epoch objects with timings as output during the actual recording.
                This is useful for further analysis of recorded data.

                Optional, default is False.

        Returns:
        --------

        .. note::
            Below, an 'epoch' is either an pyabfbridge.ABFEpoch object or a neo.Epoch object, depending on the value of the 'asNeoEpoch' parameter.

        * When sweep is an integer (index of sweep in the protocol), then for the combination of 'pathway' and 'sweep':
            * if 'ensureUnique' is True, returns the single epoch fulfilling 'role', or None if no such epoch exists.

            * if 'ensureUnique' is False, returns a list of epochs fulfilling this role, or None if no such epoch exists

        * When 'sweep' is None, then for all the protocol sweeps where 'pathway' is recorded, returns a dictionary that

                maps sweep index to an epoch or list of epochs fulfiling the 'role', for the sweep where such epochs are found

                The dictionary may be empty.

        If 'pathway' is not recorded in the given sweep (or in any of the protocol's sweeps) returns None.

        """
        if isinstance(pathway, int):
            pathway = self.pathways[pathway]

        sweeps = self.getSweepsForPathway(pathway)

        if isinstance(sweeps, int):
            sweeps = [sweeps]

        elif not isinstance(sweeps, typing.Sequence) or len(sweeps) == 0 or not all(isinstance(s, int) for s in sweeps):
            return

        result = {}

        if isinstance(sweep, int):
            if sweep not in sweeps:
                scipywarn(f"Protocol sweep {sweep} is not used for pathway {pathway}")
                return
            else:
                return self._getSweepEpochsWithRoleForPathway_(pathway, sweep, role, ensureUnique, asNeoEpoch)

        for sweep in sweeps: # noqa
            if sweep not in self.sweeps:
                continue

            epochs = self._getSweepEpochsWithRoleForPathway_(pathway, sweep, role, ensureUnique, asNeoEpoch)

            if (isinstance(epochs, (pab.ABFEpoch, neo.Epoch))
                or (isinstance(epochs, list)
                  and len(epochs)
                  and all(isinstance(e, (pab.ABFEpoch, neo.Epoch)) for e in epochs)
                  )):
                result[sweep] = epochs

        return result

    def getMembraneTestEpoch(self, pathway: SynapticPathway | int,
                             sweep: int | None = None,
                             asNeoEpoch: bool = False) -> pab.ABFEpoch | neo.Epoch | dict[int, pab.ABFEpoch] | dict[int, neo.Epoch]:
        r"""Returns the ABF epochs used for membrane test in a pathway during a given sweep.

        .. |nbsp| unicode:: 0xA0
        :trim:

        Parameters:
        -----------

        :pathway: The pathway where membrane test epochs are to be queried.

        :sweep: Index of the sweep (0-based) or None (default).

        :asNeoEpoch: When True, all returned epochs are neo.Epoch objects; otherwise, they are pyabfbridge.ABFEpoch objects.

        Returns:
        --------
        When ``sweep`` is None (default) returns a dictionary mapping sweep index to a possibly empty list of epochs

        When ``sweep`` is specified, returns the epoch used for membrane test or None if such epoch is not found.

        .. note::
                Membrane test epochs should be unique in any given sweep

        """
        if isinstance(pathway, int):
            pathway = self.pathways[pathway]

        return self.getEpochsWithRole(pathway, pab.ABFEpochRole.MembraneTestRole,
                                     True, sweep, asNeoEpoch)


    def getBaselineEpoch(self, pathway: SynapticPathway | int,
                        sweep: int | None = None,
                        asNeoEpoch: bool = False) -> pab.ABFEpoch | neo.Epoch | dict[int, pab.ABFEpoch] | dict[int, neo.Epoch] | None:
        r"""Returns the epoch used for measuring the signal baseline.

        .. |nbsp| unicode:: 0xA0
        :trim:

        See self.getMembraneTestEpoch for details about parameters and return types.

        .. note::
            There shoud be only one such epoch in any given sweep.

            The notion of signal 'baseline' refers to the region of the signal |nbsp|
        *before* any challenge applied to the recording source (membrane test, |nbsp|
        stimulation, etc).

        """
        if isinstance(pathway, int):
            pathway = self.pathways[pathway]

        return self.getEpochsWithRole(pathway, pab.ABFEpochRole.BaselineRole,
                                     True, sweep, asNeoEpoch)

    def getStimulationEpochs(self, pathway: SynapticPathway | int,
                             sweep: int | None = None,
                             asNeoEpoch: bool = False) -> pab.ABFEpoch | neo.Epoch | list[pab.ABFEpoch] | list[neo.Epoch] | dict[int, pab.ABFEpoch] | dict[int, neo.Epoch] | dict[int, list[neo.Epoch]] | None:
        r"""Returns the epoch(s) where the pathway is stimulated during the given sweep.

        .. |nbsp| unicode:: 0xA0
        :trim:

        See self.getMembraneTestEpoch for details about parameters.

        .. note::
            Unlike for self.getMembraneTestEpoch or self.getBaselineEpoch, there can be more than one stimulation epoch in any given sweep.

        """
        if isinstance(pathway, int):
            pathway = self.pathways[pathway]

        return self.getEpochsWithRole(pathway, pab.ABFEpochRole.StimulusRole,
                                      False, sweep, asNeoEpoch)

    def getCrossTalkLayout(self) -> dict:
        r"""Shows the layout of sweeps & pathways for cross-talk tests.

        .. |nbsp| unicode:: 0xA0
            :trim:

            Returns a mapping of sweep index (int) to a PathwaysCrossTalk named tuple. |nbsp|
            The mapping may be empty if the protocol does not test for pathway cross-talk.

            """
        return dict(filter(lambda i: self.isXTalkLayout(i[1]), self.sweeps.items()))

    @staticmethod
    def isXTalkLayout(l) -> bool:
        return (isinstance(l, (tuple, list, collections.deque))
                and len(l) == 2
                and all(isinstance(l_, SweepPathCommands) for l_ in l)
                and l[0].pathway != l[1].pathway
                )

    @property
    def layout(self) -> dict:
        r"""Alias ot self.sweeps"""
        return self.sweeps

    def triggerTraces(self):
        nPaths = len(self.pathways)

        δy = 1/nPaths

        tVal = 0.9

        # δt = self.protocol.sweepDuration/10

        traces = []

        for k, p in enumerate(self.pathways):
            pSweeps = self.getSweepsForPathway(p)
            if isinstance(pSweeps, int):
                pSweeps = [pSweeps]
            for ks in pSweeps:
                s = self.sweeps[ks]
                s_start = self.protocol.sweepTimes[ks]
                for kc, cmd in enumerate(s):
                    trace = neo.AnalogSignal(
                        np.full([self.protocol.sweepSampleCount,1], 1-(δy * (k+1))),
                        units = pq.dimensionless, t_start = ks * self.protocol.sweepDuration * 1.1,
                        sampling_rate = self.protocol.samplingRate,
                        name=f"{p.name} sweep {ks} command {kc}"
                    )

                    for trigger in cmd.triggers:
                        for t in trigger.times:
                            trace[trace.time_index(t+trace.t_start-s_start)] = trace[0] + δy * tVal

                    traces.append(trace)


        return traces

    def plotTriggerTraces(self, fig: mpl.figure.Figure | None = None, show: bool=False) -> mpl.figure.Figure:
        traces = self.triggerTraces()
        if not isinstance(fig, mpl.figure.Figure):
            if show:
                fig = plt.Figure()
                ax = plt.gca()
            else:
                fig = mpl.figure.Figure()
                ax = fig.subplots()
        fig.set_size_inches(4,2.5)
        fig.set_layout_engine("constrained", w_pad=0.1)

        for trace in traces:
            ax.plot(trace.times, trace, label=trace.name)

        ax.spines["top"].set_visible(False)
        ax.spines["bottom"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_visible(False)
        ax.xaxis.set_ticks([])
        ax.yaxis.set_ticks([])
        ax.legend()

        return fig

    def asciiTriggerTraces(self):
        r"""Prints a schematic of trigger events as ASCII"""
        print("\n")
        for k, p in enumerate(self.pathways):
            pSweeps = self.getSweepsForPathway(p)
            if isinstance(pSweeps, int):
                pSweeps = [pSweeps]
            for ks in pSweeps:
                sDuration = self.protocol.sweepDuration
                s = self.sweeps[ks]
                s_start = self.protocol.sweepTimes[ks]
                for kc, cmd in enumerate(s):
                    trace = ["_"] * 70

                    for trigger in cmd.triggers:
                        for t in trigger.times:
                            tt = int(70*(t-s_start)/sDuration)
                            trace[tt] = "|"

                    print(f"{p.name} sweep {ks} command {kc}:\n")
                    print(f"{''.join(trace)}\n\n")

# @evented
@dataclass
class SynapticPathway(ScipyenDataclass):
    r"""Logical association of a SynapticStimulusChannel with a recording configuration.

    Specifies the "type" of the SynapticPathway, which represents the role
    of the SynapticPathway in an experiment.

    NOTE: This is all notional.

    An experiment may not actually stimulate any synapses. In this case, the
    SynapticPathway type may be a SynapticPathwayType.Null and/or its
    SynapticStimulus channel be set to -1.

    """
    name: str = "pathway"
    adc: int = 0 # physical index of the ADC channel used in recording this pathway
    dac: int = 0 # physical index of the DAC channel used in recording this pathway
    stimulus: SynapticStimulusChannel = dataclasses.field(default_factory = SynapticStimulusChannel)
    # rec_datetime: datetime.datetime = dataclasses.field(default = datetime.datetime.now())

    # NOTE: 2024-10-16 11:57:17
    # 'clampMode' is not needed, in a SynapticPathway, which can be recorded in
    # either clamp mode, and the clamp mode can change during a session (i.e.,
    # a sequence of recording trials).
    #
    # On the other hand it makes sense to define an electrode mode, as it cannot
    # change during the session - once impaled, it would be tricky to also patch
    # the cell, and vice-versa (although re-patching the cells has been reported,
    # e.g. see Lamsa et al, Science 315:1262, 2007, for the purpose of this
    # software one can consider a repatched cell as the same source, with same
    # electrode mode, but undergoing different episodes).
    #
    # Therefore:
    # NOTE: 2024-10-16 13:36:07
    # add clampMode to RecordingEpisode!
    electrode: dataclasses.InitVar[ephys.ElectrodeMode | int | str] = ephys.ElectrodeMode.Null

    pathType: dataclasses.InitVar[SynapticPathwayType | int | str] = SynapticPathwayType.Null

    schedule: RecordingSchedule = dataclasses.field(default_factory = RecordingSchedule)

    # CAUTION 2024-10-17 22:31:14 FIXME
    # these measurements MUST be mapped to the episode boundaries, so that one
    # can easily access the measurement values during a particular episode or
    # across several episodes of the schedule!
    # measurements: typing.Mapping[str, typing.Union[neo.IrregularlySampledSignal, IrregularlySampledDataSignal]] = dataclasses.field(default_factory = dict)

    # NOTE: 2026-05-13 14:52:36
    # using DeferredSignalMeasure objects (but others, too):
    # map the name of the measure (as it would appear in a results table) to
    # a sequence of measures (DeferredSignalMeasure, functions, etc): each of these
    # are to be executed in the order given in the sequence
    #
    measurements: dict[str, list] = dataclasses.field(default_factory = dict)

    pathwayScheduleEpisodeChanged: typing.ClassVar[
        psygnal.Signal
        ] = psygnal.Signal(
            typing.Self, Schedule, Episode, str, object, object
            )

    def __post_init__(self, electrode: ephys.ElectrodeMode | int | str = ephys.ElectrodeMode.Null, # noqa: RUF033
                      pathType: SynapticPathwayType | int | str = SynapticPathwayType.Null):  # noqa: RUF033

        if isinstance(electrode, (int, str)):
            if electrode not in ephys.ElectrodeMode:
                raise ValueError(f"Invalid electrode mode {electrode}")

            electrode = ephys.ElectrodeMode.type(electrode)

        if not isinstance(electrode, ephys.ElectrodeMode):
            raise TypeError(f"Invalid electrode mode {electrode}")

        self._electrodeMode_ = electrode
        self.electrode = self._electrodeMode_

        if isinstance(pathType, (int, str)):
            if pathType not in SynapticPathwayType:
                raise ValueError(f"Invalid synaptic pathway type {pathType}")

            pathType = SynapticPathwayType.type(pathType)

        if not isinstance(pathType, SynapticPathwayType):
            raise TypeError(f"Invalid synaptic pathway type {pathType}")

        self._pathwayType_ = pathType
        self.pathType = self._pathwayType_
        self.schedule.name = f"{self.name}_schedule"
        self.schedule.episodeChangedInSchedule.connect(self.onScheduleEpisodeChange)
        # self.schedule.parent = self

        super().__post_init__()

    def fieldEvent(self, info: psygnal.EmissionInfo):
        if len(info.path) == 1:
            fieldName = info.signal.name
            if fieldName == "name":
                newVal = info.args[0]
                self.schedule.name = f"{newVal}_schedule"
                self.stimulus.name = f"{newVal}_stimulus"

        # else:
        #     scipywarn(f"{self.__class__.__name__}.fieldEvent -> {info}\n\t-> IMPLEMENT ME!!!")

    def onScheduleEpisodeChange(self, schedule, episode, episodeAttribute, newVal, oldVal):
        # print(f"{self.__class__.__name__}.onScheduleEpisodeChange({schedule}, {episode})")
        self.pathwayScheduleEpisodeChanged.emit(self, schedule, episode, episodeAttribute, newVal, oldVal)

    def __hash__(self) -> int:
        return hash(
                (
                    self.name, self.adc, self.dac, self.stimulus,
                    self.electrodeMode, self.pathwayType,
                    tuple(self.measurements)
                )
            )

    @property
    def rec_datetime(self) -> datetime.datetime:
        if len(self.schedule):
            return self.schedule[0].begin
        return datetime.datetime.now()

    @property
    def electrodeMode(self) -> ephys.ElectrodeMode:
        return self._electrodeMode_

    @electrodeMode.setter
    def electrodeMode(self, val: int | str | ephys.ElectrodeMode):
        if isinstance(val, (int, str)):
            if val not in ephys.ElectrodeMode:
                raise ValueError(f"Invalid electrode mode {val}")

            val = ephys.ElectrodeMode.type(val)

        if not isinstance(val, ephys.ElectrodeMode):
            raise TypeError(f"Invalid electrode mode {val}")

        self._electrodeMode_ = val
        self.electrode = self._electrodeMode_

    @property
    def pathwayType(self) -> SynapticPathwayType:
        return self._pathwayType_

    @pathwayType.setter
    def pathwayType(self, val: SynapticPathwayType | int | str):
        if isinstance(val, (int, str)):
            if val not in SynapticPathwayType:
                raise ValueError(f"Invalid syaptic pathway type {val}")

            val = SynapticPathwayType.type(val)

        if not isinstance(val, SynapticPathwayType):
            raise TypeError(f"Invalid synaptic pathway type {val}")

        self._pathwayType_ = val
        self.pathType = self._pathwayType_

    def __repr__(self) -> str:
        import dataclasses
        fields  = dataclasses.fields(self.__class__)
        all_attr_names = [f.name for f in fields] + [x[0] for x in inspect.getmembers_static(self, lambda x: isinstance(x, property))]
        ret = [f"{self.__class__.__name__}"]
        ret += ["("]

        a_val = lambda a: getFieldOrProperty(self, a).name if a in ('electrodeMode', 'pathwayType') else f"'{getFieldOrProperty(self, a)}'" if a == 'name' else getFieldOrProperty(self, a)

        sub_fields = []

        for a in all_attr_names:
            try:
                value = a_val(a)
                sub_fields.append(f"{a}={value}")
            except: # noqa
                pass

        if len(sub_fields):
            ret += ", ".join(sub_fields)

        ret += [")"]

        return "".join(ret)

    def __eq__(self, other) -> bool:
        # from dataclasses import fields
        ret = type(self) is type(other)

        if not ret:
            return ret

        return hash(self) == hash(other)

    def toHDF5(self, group, name, oname, compression, chunks, track_order,
                       entity_cache) -> h5py.Group:

        from iolib import h5io
        target_name, obj_attrs = h5io.makeObjAttrs(self, oname=oname)
        cached_entity = h5io.getCachedEntity(entity_cache, self)
        if isinstance(cached_entity, h5py.Dataset):
            group[target_name] = cached_entity
            return cached_entity

        attrs = {"name": self.name,
                 "adc": self.adc,
                 "dac":self.dac,
                 "pathwayType": self.pathwayType,
                 "electrodeMode": self.electrodeMode,
                 }

        objattrs = h5io.makeAttrDict(**attrs)
        obj_attrs.update(objattrs)

        if isinstance(name, str) and len(name.strip()):
            target_name = name

        entity = group.create_group(target_name, track_order=track_order)
        entity.attrs.update(obj_attrs)

        h5io.toHDF5(self.stimulus, entity, name="stimulus", oname="stimulus",
                            compression=compression, chunks=chunks,
                            track_order=track_order,
                            entity_cache=entity_cache)

        h5io.toHDF5(self.schedule, entity, name="schedule", oname="schedule",
                            compression=compression, chunks=chunks,
                            track_order=track_order,
                            entity_cache=entity_cache)

        h5io.toHDF5(self.measurements, entity, name="measurements", oname="measurements",
                            compression=compression, chunks=chunks,
                            track_order=track_order,
                            entity_cache=entity_cache)

        h5io.storeEntityInCache(entity_cache, self, entity)

        return entity

    @classmethod
    def fromHDF5(cls, entity:h5py.Group, attrs: dict | None = None, cache:dict = {}):  # noqa: B006
        from iolib import h5io
        if entity in cache:
            return cache[entity]

        attrs = h5io.attrs2dict(entity.attrs)
        name = attrs["name"]
        pathwayType = attrs["pathwayType"]
        electrodeMode = attrs["electrodeMode"]
        adc = attrs["adc"]
        dac = attrs["dac"]
        schedule = h5io.fromHDF5(entity["schedule"], cache=cache)
        stimulus = h5io.fromHDF5(entity["stimulus"], cache=cache)
        measurements = h5io.fromHDF5(entity["measurements"], cache=cache)

        return cls(name=name, adc=adc, dac=dac, pathType=pathwayType,
                   stimulus=stimulus, electrode=electrodeMode,
                   schedule=schedule, measurements=measurements)#, source=source)

    @classmethod
    def fromDict(cls, **kwargs):
        r"""Constructs an instance of this class using 'kwargs' keys that match the class fields.
        Keys in kwargs that are NOT valid field names for this class are silently
        ignored.
        """
        field_names = tuple(f.name for f in dataclasses.fields(cls))

        initkwargs = {i: kwargs[i] for i in field_names if i in kwargs}

        return cls(**initkwargs)


class SynapticPathwayList(NeoObjectList): # noqa
    allowed_contents  = (SynapticPathway, )

    def __init__(self, *items, name: str | None = None, parent: object = None):

        self.name = "" if not isinstance(name, str) else name
        self._items = []

        if len(items):
            if len(items) == 1 and isinstance(items[0], typing.Iterable):
                items = list(items[0])

            if any(
                not isinstance(i, self.allowed_contents)
                or not any(type(i).__name__ in n for n in (t.__name__ for t in self.allowed_contents))
                for i in items
                ):
                raise TypeError(f"Can only contain {self.allowed_contents[0].__name__} objects, not {type(item).__name__}")

            self._items = list(items)

        if parent is not None and ScipyenDataclass not in inspect.getmro(type(parent)):
            raise TypeError(f"Parent must be a ScipyenDataclass or None; got {type(parent).__name__} instead")

        self._parent = parent

    @property
    def parent(self) -> ScipyenDataclass | None:
        return self._parent

    @parent.setter
    def parent(self, obj: ScipyenDataclass | None = None):
        if isinstance(obj, ScipyenDataclass):
            self._parent = obj
        else:
            self._parent = None

    def __iter__(self):
        """Implements ``iter(self)``"""
        yield from self._items

    def __delitem__(self, i: int) -> None:
        if len(self._items) == 0:
            return

        if i < len(self._items) and i >= -len(self._items):
            del(self._items[i])
        else:
            raise IndexError(f"Index {i} out of range for {len(self._items)} items")

    def __setitem__(self, i: int, value: SynapticPathway):
        if not isinstance(value, self.allowed_contents):
            raise TypeError(f"Can only contain {self.allowed_contents[0].__name__} objects, not {type(value).__name__}")

        if not isinstance(i, int):
            raise TypeError("Elements can only be assigned through integer indexing")

        if len(self._items) == 0:
            raise ValueError(f"Index {i} out of range for {len(self._items)} items")

        if i < len(self._items) and i >= -len(self._items):
            self._items[i] = value

        else:
            raise IndexError(f"Index {i} out of range for {len(self._items)} items")

    def __getitem__(self, i: int | slice | str) -> SynapticPathway | None:
        """``x.__getitem__(y)`` implements the indexing statement ``x[y]``"""
        if len(self._items) == 0:
            raise IndexError(f"Index {i} out of range for {len(self._items)} items")

        if isinstance(i, int):
            if i < len(self._items) and i >= -len(self._items):
                return self._items[i]

            else:
                raise IndexError(f"Index {i} out of range for {len(self._items)} items")

        elif isinstance(i, slice):
            return self._items[i]

        elif isinstance(i, str):
            found = [x for x in filter(lambda x: x.name == i, self._items)]

            if len(found) == 0:
                raise IndexError("A pathway named '{i}' does not exist")

            if len(found) == 1:
                return found[0]

            return found


    # def __setitem__(self, i: int, value: SynapticPathway):
    #     if not isinstance(value, self.allowed_contents):
    #         raise TypeError(f"Can only contain {self.allowed_contents[0].__name__} objects, not {type(value).__name__}")
    #
    #     if len(self._items) == 0:
    #         raise ValueError(f"Index {i} out of range for {len(self._items)} items")
    #
    #     if i < len(self._items) and i >= -len(self._items):
    #         self._items[i] = value
    #
    #     else:
    #         raise IndexError(f"Index {i} out of range for {len(self._items)} items")

    def __str__(self):
        """Return str(self)"""
        return f"<{self.__class__.__name__}> with {len(self._items)} {self.allowed_contents[0].__name__} objects"

    def __repr__(self):
        header = f"<{self.__class__.__name__}>"
        if isinstance(self.name, str) and len(self.name.strip()):
            header += f" '{self.name}'"

        s = [f"{header} with {len(self._items)} {self.allowed_contents[0].__name__} objects",
            ]

        if len(self._items):
            s[0]+= ":"
            s.extend([f"{kp}: {p}" for kp, p in enumerate(self._items)])
            # s.extend(list(map(lambda p: f"{p[0]}: {p[1]}", enumerate(self._items))))

        return "\n".join(s)

    def __len__(self):
        """Return len(self)"""
        return len(self._items)

    def _add_items(self, other: typing.Self, in_place=False) -> typing.Self:
        self._items = self._items + other._items
        return self

    def __add__(self, other):
        """Return self + other"""
        ret = self.__class__(self._items, parent=self.parent)
        if isinstance(other, self.__class__):
            return ret._add_items(other)

        elif isinstance(other, self.allowed_contents):
            ret._items.append(other)
            return ret

        elif (isinstance(other, typing.Sequence)
              and all(isinstance(o, self.allowed_contents) for o in other)):
            ret._items.extend(list(other))
            return ret

        else:
            return ret

    def __iadd__(self, other):
        """Return self"""
        if isinstance(other, self.__class__):
            return self._add_items(other, in_place=True)

        elif isinstance(other, self.allowed_contents):
            self._items.append(other)
            return self

        elif (isinstance(other, typing.Sequence)
              and all(isinstance(o, self.allowed_contents) for o in other)):
            self._items.extend(list(other))
            return self

        else:
            return self

    def __radd__(self, other):
        """Return other + self"""
        ret = self.__class__(self._items, parent=self.parent)
        if isinstance(other, self.__class__):
            return other._add_items(ret)

        elif isinstance(other, self.allowed_contents):
            ret._items.append(other)
            return ret

        elif (isinstance(other, typing.Sequence)
              and all(isinstance(o, self.allowed_contents) for o in other)):
            ret._items.extend(list(other))
            return ret
        else:
            return ret

    def append(self, obj):
        """
        Appends a SynapticPathway

        Parameters
        ----------
        obj: SynapticPathway

        """
        # print(f"{self.__class__.__name__}.append({obj})")
        if not isinstance(obj, self.allowed_contents):
            raise TypeError(f"Can only append {self.allowed_contents[0].__name__} objects")
        self._items.append(obj)

    def extend(self, iterable):
        """Extends with additional SynapticPathway objects from an iterable

        Parameters
        ----------
        iterable: iterable[SynapticPathway]

        """
        if all (isinstance(o, self.allowed_contents) for o in iterable):
            self._items.extend(iterable)
        else:
            raise TypeError(f"Can only append {self.allowed_contents[0].__name__} objects")

    def insert(self, index:int, obj: object):
        if isinstance(obj, self.allowed_contents):
            self._items.insert(index, obj)
        else:
            raise TypeError(f"Can only insert {self.allowed_contents[0].__name__} objects")

    def clear(self):
        self._items.clear()

    def pop(self, index: int = -1, /,) -> object:
        return self._items.pop(index)

    def remove(self, obj:object):
        self._items.remove(obj)

    def reverse(self):
        return self.__class__(reversed(self._items))

    def count(self, obj) -> int:
        return self._items.count(obj)

    def index(self, *args):
        return self._index(*args)

@dataclass
class RecordingSource(ScipyenDataclass):
    adc: int = 0
    dac: int = 0
    syn: SynapticStimulusChannelList    = dataclasses.field(default_factory=SynapticStimulusChannelList)
    auxin: AuxiliaryInputList           = dataclasses.field(default_factory=AuxiliaryInputList)
    auxout: AuxiliaryOutputList         = dataclasses.field(default_factory=AuxiliaryOutputList)
    pathways: SynapticPathwayList       = dataclasses.field(default_factory = SynapticPathwayList)
    electrodeMode: dataclasses.InitVar[ephys.ElectrodeMode | int | str] = ephys.ElectrodeMode.Null

    def __post_init__(self, electrodeMode: ephys.ElectrodeMode | int | str = ephys.ElectrodeMode.Null):  # noqa: RUF033
        if isinstance(electrodeMode, (int, str)):
            if electrodeMode not in ephys.ElectrodeMode:
                raise ValueError(f"Invalid electrode mode {electrodeMode}")

            electrodeMode = ephys.ElectrodeMode.type(electrodeMode)

        if not isinstance(electrodeMode, ephys.ElectrodeMode):
            raise TypeError(f"Invalid electrode mode {electrodeMode}")

        if len(self.pathways) == 0:
            # NOTE: 2026-11-26 08:48:26
            # use the supplied electrodeMode ONLY when constructing new (default) pathways!
            self.pathways.name = self.name
            for ksyn, syn in enumerate(self.syn):
                # synList = SynapticStimulusChannelList(syn, name = syn.name)
                name = f"{syn.name}"
                pathway = SynapticPathway(stimulus = syn,
                                        name = name, adc = self.adc,
                                        dac = self.dac,
                                        electrode = electrodeMode)
                # print(f"\tcreated synaptic pathway {pathway}")
                self.pathways.append(pathway)

        super().__post_init__() # ScipyenDataclass, for events handling

    def __hash__(self) -> int:
        return hash(
                (
                    self.name,
                    self.description,
                    self.adc,
                    self.dac,
                    self.syn,
                    self.auxin,
                    self.auxout,
                    self.pathways,
                    # self.electrodeMode,
                )
            )

    def makeStimulusLayout(self, protocol: ElectrophysiologyProtocol, name: str) -> PathwaysStimulationLayout:
        return PathwaysStimulationLayout(self, protocol, name)

    # def makePathwayTrials(self) -> PathwayTrials:
    #     return PathwayTrials({pathway: neo.Block(name=pathway.name) for pathway in self.pathways})


    def toHDF5(self, group, name, oname, compression, chunks, track_order,
                       entity_cache) -> h5py.Group:
        from iolib import h5io
        # print(f"{self.__class__.__name__}.toHDF5: {self.name}")
        target_name, obj_attrs = h5io.makeObjAttrs(self, oname=oname)
        cached_entity = h5io.getCachedEntity(entity_cache, self)
        if isinstance(cached_entity, h5py.Dataset):
            group[target_name] = cached_entity
            return cached_entity

        attrs = {"name":self.name, "adc":self.adc, "dac":self.dac}

        objattrs = h5io.makeAttrDict(**attrs)
        obj_attrs.update(objattrs)

        if isinstance(name, str) and len(name.strip()):
            target_name = name

        entity = group.create_group(target_name, track_order=track_order)
        entity.attrs.update(obj_attrs)

        h5io.toHDF5(self.syn, entity, name="syn", oname="syn",
                            compression=compression, chunks=chunks,
                            track_order=track_order,
                            entity_cache=entity_cache)

        h5io.toHDF5(self.auxin, entity, name="auxin", oname="auxin",
                            compression=compression, chunks=chunks,
                            track_order=track_order,
                            entity_cache=entity_cache)

        h5io.toHDF5(self.auxout, entity, name="auxout", oname="auxout",
                            compression=compression, chunks=chunks,
                            track_order=track_order,
                            entity_cache=entity_cache)

        h5io.toHDF5(self.pathways, entity, name="pathways", oname="pathways",
                    compression=compression, chunks=chunks, track_order=track_order,
                    entity_cache=entity_cache)

        h5io.storeEntityInCache(entity_cache, self, entity)
        return entity

    @classmethod
    def fromHDF5(cls, entity:h5py.Group, attrs: dict | None = None,
                 cache: dict = {}): # noqa

        from iolib import h5io
        if entity in cache:
            return cache[entity]

        attrs = h5io.attrs2dict(entity.attrs)

        name = attrs["name"]
        adc  = attrs["adc"]
        dac  = attrs["dac"]

        syn = h5io.fromHDF5(entity["syn"], cache=cache)
        auxin = h5io.fromHDF5(entity["auxin"], cache=cache)
        auxout = h5io.fromHDF5(entity["auxout"], cache=cache)
        pathways = h5io.fromHDF5(entity["pathways"], cache=cache)

        return cls(name=name, adc=adc, dac=dac, syn=syn,
                   auxin=auxin, auxout=auxout, pathwys=pathways,
                   electrodeMode = electrodeMode)

    @property
    def clamped(self) -> bool:
        r"""Returns True when a primary DAC is defined.

        A primary DAC is the index or name of the DAC channel used to send command
        waveforms to a clamped cell and is specified by the field 'dac'.

        NOTE: When a 'dac' channel is present (not None) the RecordingSource is considered
        'clamped' even if technically it is not (e.g. when using the amplifier's
        'I=0' mode, available in Axon amplifiers, or voltage follower).

        In field recordings (using voltage follower mode, or 'I=0' mode in Axon
        patch-clamp amplifiers) the primay DAC output ("active DAC") is still
        be present in the protocol, but it is not used.

        Setting 'dac' to None (in the constructor) simply flags up the ABSENCE of
        a clamp signal (and of command waveforms), and the fact that the "active DAC"
        in the protocol is to be ignored in subsequent analysis.
        """
        return isinstance(self.dac, (int, str))

    @property
    def syn_dig(self) -> tuple:
        r"""Tuple of DIG channels used for synaptic stimulation; may be empty.
        These channels emit TTLs to drive devices that elicit synaptic activity,
        such as stimulus isolation boxes, modulators for uncaging lasers, or LEDs
        for optogenetic stimulation.
        """
        if isinstance(self.syn, SynapticStimulusChannel):
            return (self.syn.channel,) if self.syn.dig else ()

        if isinstance(self.syn, typing.Sequence) and all(isinstance(s, SynapticStimulusChannel) for s in self.syn):
            return tuple(s.channel for s in self.syn if s.dig)

        return ()

    @property
    def syn_dac(self) -> tuple:
        r"""Tuple of DAC channels used for synaptic stimulation; may be empty.
        These channels emulate TTLs by emitting analog waveforms as pulses or steps
        in ± 5 V range, to drive devices that elicit synaptic activity
        such as stimulus isolation boxes, modulators for uncaging lasers, or LEDs
        for optogenetic stimulation.
        """
        if isinstance(self.syn, SynapticStimulusChannel):
            return (self.syn.channel, ) if not self.syn.dig else ()

        if isinstance(self.syn, typing.Sequence) and all(isinstance(s, SynapticStimulusChannel) for s in self.syn):
            return tuple(s.channel for s in self.syn if not s.dig)

        return ()

    # FIXME: 2024-10-17 22:35:04
    # this approach is WRONG, because it will create a new Python object
    # (SynapticPathway instance) every time the property getter is called; this
    # creates all sorts of trouble when attempting to use them by reference, down
    # the line (the new objects represent conceptually the same pathway even if
    # they are distinct Python objects!)
#     @property
#     def pathways(self) -> tuple:
#         r"""Factory for SynapticPathway objects based on the specifications in the `syn` field.
#         The SynapticPathway fields `pathwayType`, `schedule` and `measurement`
#         will have their default values.
#
#         Returns a possibly empty tuple of SynapticPathway objects where all their
#         fields are set to default values, except for their 'name', 'stimulus',
#         and 'source'.
#
#         """
#         if isinstance(self.syn, SynapticStimulusChannel):
#             return (SynapticPathway(source = self, stimulus = self.syn,
#                                     name = self.syn.name, adc = self.adc,
#                                     dac = self.dac,
#                                     electrode = self.electrodeMode), )
#
#         if isinstance(self.syn, (tuple, list)):
#             if len(self.syn) == 1:
#                 return tuple(SynapticPathway(source=self, stimulus = self.syn[0],
#                                        name = self.syn[0].name,
#                                        adc = self.adc, dac = self.dac,
#                                        electrode = self.electrodeMode))
#             elif len(self.syn) > 1:
#                 return tuple(SynapticPathway(source=self, stimulus = s,
#                                              name = s.name,
#                                              adc = self.adc, dac = self.dac,
#                                              electrode = self.electrodeMode) for s in self.syn)
#
#         return tuple()

    @property
    def in_daq_cmd(self) -> tuple:
        r"""Tuple of ADCs for recording DAQ-issued command waveforms other than TTLs.
        May be empty.

        These ADCs are specified in the 'auxin' field, and correspond to the auxiliary
        input channels of the DAQ device where a 'copy' of the clamping command
        signal is being fed. The inputs are configured in the recording protocol.

        NOTE: Technically, there should be only one such input, which can be:

        • a feed of the secondary amplifier output channel (when available, e.g.,
            membrane potential in voltage clamp, or membrane current in current clamp)
            into an auxiliary ADC input of the DAQ device, and used as a proxy
            for the clamping command signal itself;

        • a branch off the DAQ command output used for clamping (i.e. sent to the
            amplifier's command input); the branch is fed directly into an
            auxiliary ADC input to record a 'true' copy of the actual clamping
            command signal.

        A record copy of the command waveforms helps to identify, during subsequent
        analysis, the electrical manipulations of a cell — such as a membrane test,
        steps, ramps, pulses, induction of oscillatory phenomena or spikes, in a
        clamped cell, when these manipulations cannot be parsed (or reconstructed)
        from the recording protocol.

        """
        if isinstance(self.auxin, AuxiliaryInput):
            return (self.auxin.adc, ) if self.auxin.cmd is True else ()

        if isinstance(self.auxin, typing.Sequence) and all(isinstance(v, AuxiliaryInput) for v in self.auxin):
            return tuple(a.adc for a in self.auxin if a.cmd is True)

        return ()

    @property
    def in_daq_triggers(self) -> tuple:
        r"""Tuple of ADCs for recording DAQ-generated TTL signals;
        may be empty.

        These ADCs (analog inputs) are specified in the 'auxin' field and correspond
        to the auxiliary input channels of the DAQ device for recording a 'copy'
        of DAQ-issued triggers (other than for synaptic stimulaion purposes).

        These signals are configured in the recording protocol and can be branches
        off DIG (digital) or DAC (analog) outputs of the DAQ device, fed into
        auxiliary analog inputs.

        In the case of DAC outputs, these are the analog output channels where
        TTL-like waveforms are generated as pulses or steps in the range of ± 5 V
        and used in lieu of DIG outputs.

        Such inputs are useful to create a record copy of the TTLs sent out
        during an experiment, when these cannot be parsed from the recording
        protocol.

        """
        if isinstance(self.auxin, AuxiliaryInput):
            return tuple(self.auxin.adc) if self.auxin.cmd is False else ()

        if isinstance(self.auxin, typing.Sequence) and all(isinstance(v, AuxiliaryInput) for v in self.auxin):
            return tuple(a.adc for a in self.auxin if a.cmd is False)

        return ()

    @property
    def other_inputs(self) -> tuple:
        r"""Tuple of ADCs recording input signals not issued by the DAQ device.
        May be empty.

        These ADCs are specified in the 'auxin' field.

        Such inputs record auxiliary data signals other than clamping commands or
        TTLs, e.g. bath temperature, photodetector current, 'external' triggers,
        etc, and are neither generated by the source (cell or field) nor copies
        of command signal waveforms sent to the source in patch-clamp experiments.

        """
        if isinstance(self.auxin, AuxiliaryInput):
            return tuple(self.auxin.adc) if self.auxin.cmd is None else ()

        if isinstance(self.auxin, typing.Sequence) and all(isinstance(v, AuxiliaryInput) for v in self.auxin):
            return tuple(a.adc for a in self.auxin if a.cmd is None)

        return ()

    @property
    def syn_blocks(self) -> tuple:
        r"""Tuple of (name, neo.Block) tuples, one for each SynapticStimulusChannel.
        May be empty.
        """
        if isinstance(self.syn, SynapticStimulusChannel):
            return ((self.syn.name, neo.Block()),)

        if isinstance(self.syn, typing.Sequence) and all(isinstance(s, SynapticStimulusChannel) for s in self.syn):
            return tuple((s.name, neo.Block()) for s in self.syn)

        return ()

    @property
    def syn_blocks_dict(self) -> dict:
        r"""Returns syn_blocks as a dict with syn name ↦ empty neo.Block.
        """
        return dict(self.syn_blocks)

    @property
    def out_dig_triggers(self) -> tuple:
        r"""Tuple of DIG channels used to emit TTL (triggers) to 3ʳᵈ party devices.
        These TTLs are used for purposes other than synaptic stimulation.
        May be empty
        """
        if isinstance(self.auxout, AuxiliaryOutput):
            return (self.auxout.channel, ) if self.auxout.digttl is True else ()

        if isinstance(self.auxout, typing.Sequence) and all(isinstance(v, AuxiliaryOutput) for v in self.auxout):
            return tuple(o.channel for o in self.auxout if o.digttl is True)

        return ()

    @property
    def out_dac_triggers(self) -> tuple:
        r"""Tuple of DAC channels used to emit TTL to 3ʳᵈ party devices.
        These TTLs are emulated (pulses or steps with ± 5 V range) and are used
        for purposes other than synaptic stimulation.
        """
        if isinstance(self.auxout, AuxiliaryOutput):
            return (self.auxout.channel, ) if self.auxout.digttl is False else ()

        if isinstance(self.auxout, typing.Sequence) and all(isinstance(v, AuxiliaryOutput) for v in self.auxout):
            return tuple(o.channel for o in self.auxout if o.digttl is False)

        return ()

    @property
    def pathway_names(self) -> tuple:
        return tuple(p.name for p in self.pathways)

    @property
    def other_outputs(self) -> tuple:
        if isinstance(self.auxout, AuxiliaryOutput):
            return (self.auxout.channel, ) if self.auxout.digttl is None else ()

        if isinstance(self.auxout, typing.Sequence) and all(isinstance(v, AuxiliaryOutput) for v in self.auxout):
            return tuple(o.channel for o in self.auxout if o.digttl is None)

        return ()

    def getPathway(self, name:str):
        result = list(filter(lambda p: p.name == name, self.pathways))

        if len(result) == 1:
            return result[0]

        return result

    def getPathwaysByStimulationType(self, digital: bool | Tribool = Tribool(),  # noqa: B008
                                     asDict: bool = False) -> tuple | dict[str, tuple]:
        r"""Groups the synaptic pathways in this recording source by their means of activation.

        A synaptic pathway is activated by stimulating its synaptic inputs¹ using a
        physical "stimulus": e.g., electric pulse delivered to axons through electrodes,
        light pulses delivered from a light source, mechanical stimulus (piezo device).

        To control, the timing and, sometimes, the duration of the stimulus, the device
        that emits the stimulus is controlled va a TTL² electric signal delivered
        using a DAQ board, in one of two ways:
        • via a digital output channel ("DIG") - the most common way by far
        • as an analog waveform that emulates a TTL, via a digital to analog output
            channel (DAC) - typically used when no digital channels are available
            in the hardware.

        This function simply groups the SynapticPathway objects in the RecordingSource
        'src' according to whether the pathways use a digital (DIGPathways) or
        analog-to-digital channel (DACPathways).

        Parameters:
        -----------
        asDict:bool, optional default is False

        Returns:
        --------
        If `asDict` is False (default) return a pair of tuples, each containing
        a poibly empty sequence of SynapticPathway objects:
            • the first element contain pathways where the stimulus is delivered
                via a DAC using TTL emulation
            • the second element contains pathways where stimulus is delivered
                via a DIG channel

        If `asDict` is True, returns a dict with the keys "DACPathways",
            "DIGPathways" mapped to the sequences described above.

        NOTE: All fields of the SynapticPathway objects returned by this method
        have default values, except for those specified in this source ('name',
        'stimulus', and 'source').

        ¹ Neurotransmitter photo-uncaging is included here as method of activating
        synaptic inputs although technically it only emulates presynaptic neurotransmitter
        release.

        ² transistor-transistor-logic; this is typically a DC voltage pulse of 5 V
        amplitude (of either polarity) which "triggers" circuits in the controlled
        device (stimulus isolator, light shutter, piezo device, etc).  The controlled
        device can usually be configured to "react" to the rising or falling phase
        of the pulse, or to one of the two voltage levels of the pulse.

        See also:
        ---------
        • self.pathways

        """
        # import more_itertools
        pathways = self.pathways
        if len(pathways) == 0:
            if asDict:
                return {"DACStimPathways": (), "DIGStimPathways": ()}

            return (), ()

        if isinstance(digital, bool):
            digital = Tribool(digital)

        elif digital is None:
            digital = Tribool()

        elif not isinstance(digital, Tribool):
            raise TypeError(f"'digital' parameters expected to be a Tribool, a bool, or None; instead got {type(digital).__name__}")


        if digital.value is True:
            dac_stim = ()
            dig_stim = tuple(x for x in pathways if x.stimulus.dig)

        elif digital.value is False:
            dac_stim = tuple(x for x in pathways if not x.stimulus.dig)

            dig_stim = ()

        else:
            dac_stim, dig_stim = tuple(tuple(x) for x in more_itertools.partition(lambda x: x.stimulus.dig, pathways))

        if asDict:
            return {"DACStimPathways": dac_stim, "DIGStimPathways": dig_stim}
        return dac_stim, dig_stim

    def pathwaysInProtocol(self, protocol:ElectrophysiologyProtocol, asDict: bool = False) -> tuple | dict[str, tuple]:
        r"""SynapticPathway objects used in 'protocol'.

        The method identified which SynapticPathway objects defined by this
        RecordingSource are actually used in the specified protocol, by checking
        the usage of the pathway's ADC/DAC/DIG channels in the protocol.

        SynapticPathway objects are grouped by their stimulation
        method (DIG TTL or DAC emulation of TTL) and wrapped in a tuple or dict.

        To obtain a sequence of the SynapticPathway instances use the following
        idiom:

        ``` python

        tuple(unique(itertools.chain.from_iterable(src.pathwaysInProtocol(protocol)), idcheck=False))

        ```

        where 'src' is a RecordingSource object, and 'protocol' is an
        ElectrophysiologyProtocol object.

        See also:
        • self.pathways
        • self.getPathwaysByStimulationType

        """
        dac_stim_pathways, dig_stim_pathways = self.getPathwaysByStimulationType()

        # adc = protocol.getADC(self.adc)
        dac = protocol.getDAC(self.dac)

        activeDAC  = protocol.getDAC()
        # digOutDacs = protocol.digitalOutputDACs

        mainDIGOut = protocol.digitalOutputs(alternate=False)
        altDIGOut  = protocol.digitalOutputs(alternate=True)

        if self.clamped:
            protocol_dac_stim_pathways = tuple(p for p in dac_stim_pathways if len(protocol.getDAC(p.stimulus.channel).emulatesTTL) and protocol.getDAC(p[1].stimulus.channel) not in (dac, activeDAC))
        else:
            protocol_dac_stim_pathways = tuple(p for p in dac_stim_pathways if len(protocol.getDAC(p.stimulus.channel).emulatesTTL))

        protocol_dig_stim_pathways = tuple(p for p in dig_stim_pathways if p.stimulus.channel in mainDIGOut or altDIGOut)

        if asDict:
            return {"DACStimPathways": protocol_dac_stim_pathways, "DIGStimPathways": protocol_dig_stim_pathways}

        return protocol_dac_stim_pathways, protocol_dig_stim_pathways

    def getPathwayActivationbBySweep(self, protocol:ElectrophysiologyProtocol) -> dict:
        r"""Distribution of pathway activation by sweep, in a given protocol.

        Returns:
        --------

        A key ↦ value mapping indicating which synaptic pathways are activated
            during specific sweeps, as configured in the protocol.

        key: int|tuple[int] — sweep index or indices

        value: tuple[SynapticPathway] — the pathways that are activated while
            recording the sweeps with index (indices) in the 'key'; may be empty.

        To obtain a sequence of all pathways used in the protocol one can use the
        following idiom:

        ``` python
        mapping = self.getPathwayActivationbBySweep(protocol)

        pathways = tuple(unique(itertools.chain.from_iterable(mapping.values()), idcheck=False))

        ```
        (NOTE: `idcheck` is set to False in order to force comparing the SynapticPathway
        objects by their properties, rather than their Python ID or memory locations)


        See also:
        ---------
        • self.pathwaysInProtocol

        """
        protocol_dac_stim_pathways, protocol_dig_stim_pathways = self.pathwaysInProtocol(protocol)
        if all(len(x) == 0 for x in (protocol_dac_stim_pathways, protocol_dig_stim_pathways)):
            return {}

        uniquePathways = unique(protocol_dac_stim_pathways + protocol_dig_stim_pathways, idcheck=True)

        return getPathwayBySweepActivation(protocol, uniquePathways)

    def __repr__(self) -> str:
        import dataclasses
        ret = [f"{self.__class__.__name__}("]
        ret += ", ".join([f"{a.name}={getattr(self,a.name).name if a == 'electrodeMode' else getattr(self, a.name)}" for a in dataclasses.fields(self)])
        ret +=[")"]
        if len(self.pathways):
            ret += f" with {len(self.pathways)} synaptic pathways:\n"
            if len(self.pathways) <= 5:
                ret += ", ".join([f"'{p.name}'" for p in self.pathways])
            else:
                ret += ",\n".join([f"'{p.name}'" for p in self.pathways])
        return "".join(ret)

class RecordingSourceList(NeoObjectList):
    allowed_contents = (RecordingSource, )
    def __init__(self, *items, name: str | None = None, parent: object = None):

        self.name = "" if not isinstance(name, str) else name
        self._items = []

        if len(items):
            if len(items) == 1 and isinstance(items[0], typing.Iterable):
                items = list(items[0])

            if any(
                not isinstance(i, self.allowed_contents)
                or not any(type(i).__name__ in n for n in (t.__name__ for t in self.allowed_contents)) # list(map(lambda t: t.__name__, self.allowed_contents)))
                # or not any(type(i).__name__ in n for n in list(map(lambda t: t.__name__, self.allowed_contents)))
                for i in items):
                raise TypeError(f"Can only contain {self.allowed_contents[0].__name__} objects, not {type(item).__name__}")

            self._items = list(items)

        if parent is not None and ScipyenDataclass not in inspect.getmro(type(parent)):
            raise TypeError(f"Parent must be a ScipyenDataclass or None; got {type(parent).__name__} instead")

        self._parent = parent

    @property
    def parent(self) -> ScipyenDataclass | None:
        return self._parent

    @parent.setter
    def parent(self, obj: ScipyenDataclass | None = None):
        if isinstance(obj, ScipyenDataclass):
            self._parent = obj
        else:
            self._parent = None

    def __iter__(self):
        """Implements ``iter(self)``"""
        yield from self._items

    def __delitem__(self, i: int) -> None:
        if len(self._items) == 0:
            return

        if i < len(self._items) and i >= -len(self._items):
            del(self._items[i])
        else:
            raise IndexError(f"Index {i} out of range for {len(self._items)} items")

    def __getitem__(self, i: int | slice| str) -> RecordingSource | None:
        """``x.__getitem__(y)`` implements the indexing statement ``x[y]``"""
        if len(self._items) == 0:
            raise IndexError(f"Index {i} out of range for {len(self._items)} items")

        if isinstance(i, int):
            if i < len(self._items) and i >= -len(self._items):
                return self._items[i]

            else:
                raise IndexError(f"Index {i} out of range for {len(self._items)} items")

        elif isinstance(i, slice):
            return self._items[i]

        elif isinstance(i, str):
            found = [x for x in filter(lambda x: x.name == i, self._items)]

            if len(found) == 0:
                raise IndexError("A pathway named '{i}' does not exist")

            if len(found) == 1:
                return found[0]

            return found

    def __setitem__(self, i: int, value: RecordingSource):
        if not isinstance(value, self.allowed_contents):
            raise TypeError(f"Can only contain {self.allowed_contents[0].__name__} objects, not {type(value).__name__}")

        if not isinstance(i, int):
            raise TypeError("Elements can only be assigned through integer indexing")

        if len(self._items) == 0:
            raise ValueError(f"Index {i} out of range for {len(self._items)} items")

        if i < len(self._items) and i >= -len(self._items):
            self._items[i] = value

        else:
            raise IndexError(f"Index {i} out of range for {len(self._items)} items")

    def __str__(self):
        """Return str(self)"""
        return f"<{self.__class__.__name__}> with {len(self._items)} {self.allowed_contents[0].__name__} objects"

    def __repr__(self):
        header = f"<{self.__class__.__name__}>"
        if isinstance(self.name, str) and len(self.name.strip()):
            header += f" '{self.name}'"

        s = [f"{header} with {len(self._items)} {self.allowed_contents[0].__name__} objects",
            ]

        if len(self._items):
            s[0]+= ":"
            s.extend([f"{ki}: {i}" for ki, i in enumerate(self._items)])
            # s.extend(list(map(lambda p: f"{p[0]}: {p[1]}", enumerate(self._items))))

        return "\n".join(s)

    def __len__(self):
        """Return len(self)"""
        return len(self._items)

    def _add_items(self, other: typing.Self, in_place=False) -> typing.Self:
        self._items = self._items + other._items
        return self

    def __add__(self, other):
        """Return self + other"""
        ret = self.__class__(self._items, parent=self.parent)
        if isinstance(other, self.__class__):
            return ret._add_items(other)

        elif isinstance(other, self.allowed_contents):
            ret._items.append(other)
            return ret

        elif (isinstance(other, typing.Sequence)
              and all(isinstance(o, self.allowed_contents) for o in other)):
            ret._items.extend(list(other))
            return ret

        else:
            return ret

    def __iadd__(self, other):
        """Return self"""
        if isinstance(other, self.__class__):
            return self._add_items(other, in_place=True)

        elif isinstance(other, self.allowed_contents):
            self._items.append(other)
            return self

        elif (isinstance(other, typing.Sequence)
              and all(isinstance(o, self.allowed_contents) for o in other)):
            self._items.extend(list(other))
            return self

        else:
            return self

    def __radd__(self, other):
        """Return other + self"""
        ret = self.__class__(self._items, parent=self.parent)
        if isinstance(other, self.__class__):
            return other._add_items(ret)

        elif isinstance(other, self.allowed_contents):
            ret._items.append(other)
            return ret

        elif (isinstance(other, typing.Sequence)
              and all(isinstance(o, self.allowed_contents) for o in other)):
            ret._items.extend(list(other))
            return ret
        else:
            return ret

    def append(self, obj):
        """
        Appends a RecordingSource

        Parameters
        ----------
        obj: RecordingSource

        """
        # print(f"{self.__class__.__name__}.append({obj})")
        if not isinstance(obj, self.allowed_contents):
            raise TypeError(f"Can only append {self.allowed_contents[0].__name__} objects")
        self._items.append(obj)

    def extend(self, iterable):
        """Extends with additional RecordingSource objects from an iterable

        Parameters
        ----------
        iterable: iterable[RecordingSource]

        """
        if all (isinstance(o, self.allowed_contents) for o in iterable):
            self._items.extend(iterable)
        else:
            raise TypeError(f"Can only append {self.allowed_contents[0].__name__} objects")

    def insert(self, index:int, obj: object):
        if isinstance(obj, self.allowed_contents):
            self._items.insert(index, obj)
        else:
            raise TypeError(f"Can only insert {self.allowed_contents[0].__name__} objects")

    def clear(self):
        self._items.clear()

    def pop(self, index: int = -1, /,) -> object:
        return self._items.pop(index)

    def remove(self, obj:object):
        self._items.remove(obj)

    def reverse(self):
        return self.__class__(reversed(self._items))

    def count(self, obj) -> int:
        return self._items.count(obj)

    def index(self, *args):
        return self._index(*args)

def infer_schedule(*args, name: str | None = None) -> RecordingSchedule:
    r"""WARNING: Based on the naming of the trials (neo.Block objects).

    The names of the blocks must follow the format: aaa_<bbb_>*<xxxx>

    where a, b are any word character (a-zA-Z0-9_) and x is any digit.

    These names must be the values of the `name` attribute of the neo.Block
    objects (and it is useful if these sme  names would also be the symbols bound
    to these objects, in the workspace).

    Usually, this is achieved by applying the naming format AT ACQUISITION (e.g.,
    in Clampex) so that the naming of the stored files is taken up by the neo
    Block(s) created upon reading the files (and also assigned to tyhe workspace
    symbol).

    The `aaa_<bbb_>*<xxxx>` format folows the rule in Clampex (hence operating
    with ABF files) but should be easily implemented in other aquisition software
    such as Signal 5.

    Returns a RecordingSchedule.



    """
    if len(args) == 0:
        return

    if isinstance(args, (tuple, list, collections.deque)) and len(args) == 1:
        args = args[0]

    if not all(isinstance(v, neo.Block) for v in args):
        raise TypeError("Expecting a sequence of neo.Block objects")

    trials_seq , ordered_trials = trials_sequence_info(*args, return_sorted=True)
    # this below: tuple (running index of trial, trial basename, trial suffix index)
    # unique based on trial basename
    episode_names_ndx = unique([(kx, *(strutils.get_int_sfx(x))) for kx, x in enumerate(trials_seq.name)])
    # episode_names_ndx = unique(list(map(lambda x: (x[0], *(strutils.get_int_sfx(x[1]))), enumerate(trials_seq.name))),
    #                        key = lambda v: v[1])

    trials_ndx = [[trials_seq.index[[n[1] in x for x in trials_seq.name]]] for n in episode_names_ndx]
    # trials_ndx = list(map(lambda n: list(trials_seq.index[list(map(lambda x: n[1] in x, trials_seq.name))]), episode_names_ndx))

    episodes = [RecordingEpisode(name = x[0][1], blocks = [ordered_trials[k] for k in x[1]]) for x in zip(episode_names_ndx, trials_ndx)]
    # episodes = list(map(lambda x: RecordingEpisode(name=x[0][1], blocks = [ordered_trials[k] for k in x[1]]),
    #                     zip(episode_names_ndx, trials_ndx)))

    schedule = RecordingSchedule(episodes=episodes)

    return schedule
    # return episodes

def parseEpochs(pathway: SynapticPathway, protocol: pab.ABFProtocol,
                sweep: int = 0) -> dict:
    r"""Suggests roles for the ABF Epochs 'active' on a given pathway during a specified sweep.

    .. |nbsp| unicode:: 0xA0
    :trim:

    Returns:
    ========
    a dict, mapping keys: int ↦ tuple (epoch: ABFEpoch, proposed_role: str)

    """
    # NOTE: 2026-05-04 08:55:37 DO NOT DELETE
    # this function, while at module level, is used by PathwaysStimulationLayout

    # TODO 2026-04-27 21:53:38
    # to return {epoch_number: (epoch, ABFEpochRole)}
    # hoDACActive = protocol.activeDACChannel not in (0,1)
    # isMainDAC = pathway.dac == protocol.activeDAC.physicalIndex

    dac = protocol.getDAC(pathway.dac)

    digTriggerEpochs = []

    suggestFirst = True # normally I'd choose the first suitable epoch, unless
                        # all suitable epochs come AFTER some other perturbance
                        # (e.g., command waveforms or DIG TTL pulses), in which
                        # case the last one should be selected, giving hopefully
                        # enough time for the recording to settle

    if pathway.stimulus.dig:
        digTriggerEpochs = protocol.getTTLEmittingEpochsForDAC(dac,
                                                    pathway.stimulus.channel,
                                                    sweep)

    isMTEpoch = lambda epoch: (epoch.number not in digTriggerEpochs
                               and epoch.firstLevel != 0
                               and epoch.deltaLevel == 0)

    isFlatEpoch = lambda epoch: (epoch.number not in digTriggerEpochs
                                 # and epoch.firstLevel == 0
                                 and protocol.getEpochLevel(epoch, dac, sweep) == 0
                                 and epoch.deltaLevel == 0) # and epoch.deltaDuration == 0

    classifyEpoch = lambda epoch: (pab.ABFEpochRole.MembraneTestRole if isMTEpoch(epoch) else
                                   pab.ABFEpochRole.BaselineRole if isFlatEpoch(epoch) else
                                   pab.ABFEpochRole.StimulusRole if epoch.number in digTriggerEpochs
                                   else pab.ABFEpochRole.UnspecifiedRole)

    # NOTE: 2026-05-01 21:57:34
    # use a list instead of tuple so that Role can be changed in GUI
    epochsDict = {e.number: [e, classifyEpoch(e)] for e in dac.epochs} # dict(map(lambda e: (e.number, [e, classifyEpoch(e)]), dac.epochs))
    # epochsDict = dict(map(lambda e: (e.number, (e, classifyEpoch(e))), dac.epochs))

    flatEpochs = list(filter(isFlatEpoch, dac.epochs))

    if len(flatEpochs) and len(digTriggerEpochs):
        triggerStarts, triggerStops = tuple(zip(*tuple(protocol.getEpochStartStop(e, dac, sweep) for e in digTriggerEpochs)))
        # triggerStarts, triggerStops = tuple(
        #                                     zip(
        #                                         *tuple(
        #                                                 map(
        #                                                     lambda e: protocol.getEpochStartStop(e, dac, sweep),
        #                                                     digTriggerEpochs
        #                                                     )
        #                                             )
        #                                         )
        #                                     )
        firstTriggerStart = min(triggerStarts)

        # by definition, ABF epochs are non-overlapping so I'm OK going by
        # epoch start times only

        # these would be flat epochs PRECEDING the earliest DIG TTL epoch
        maybeSuitable = list(filter(lambda e: protocol.getEpochStart(e, dac, sweep) < firstTriggerStart,
                                    flatEpochs))

        if len(maybeSuitable) == 0:
            # no flat epoch BEFORE the first DIG TTL one
            # => pick up one that comes later enough after the last DIG TTL epoch
            # in order to allow for the recording to settle (if there is any such epoch)
            lastTriggerStop = max(triggerStops)

            # these would be flat epochs SUCCEEDING the latest DIG TTL epoch
            maybeSuitable = list(filter(lambda e: protocol.getEpochStartStop(e, dac, sweep)[1] > lastTriggerStop,
                                        flatEpochs))

            suggestFirst = False # I'd want the very last of the above

        if len(maybeSuitable):
            contig = np.ediff1d([e.number for e in maybeSuitable], to_begin=0)
            # contig = np.ediff1d(list(map(lambda e: e.number, maybeSuitable)),
            #                     to_begin=0)

            ndx = np.where(contig > 1)[0]

            if ndx.size == 0:
                # all are contiguous
                dcEpoch = maybeSuitable[0] if suggestFirst else maybeSuitable[-1]

            else:
                if ndx.size > 1:
                    ndx = int(ndx.min()) - 1 if suggestFirst else int(ndx.max())
                else :
                    ndx = int(ndx[0]) - 1

                dcEpoch = maybeSuitable[ndx]

            for eNumber, (epoch, epochRole) in epochsDict.items():
                if epochRole == pab.ABFEpochRole.BaselineRole and epoch is not dcEpoch:
                    epochsDict[eNumber][1] = pab.ABFEpochRole.UnspecifiedRole

    return epochsDict

def getPathwayStimulationSequence(pathway: SynapticPathway,
                         protocol: pab.ABFProtocol,
                         concatenateEvents: bool = True) -> dict | None:
    r"""Outputs the sequence of synaptic stimuli (digital TTLs) on a synaptic pathway.

    .. |nbsp| unicode:: 0xA0
        :trim:

    Identifies the sweeps where a protocol is configured to trigger synaptic stimuli |nbsp|
    for a given SynapticPathway ('pathway') through TTL pulses or trains via digital |nbsp|
    channels, and the timings of these stimuli, relative to the start of the sweep.

    Parameters:
    -----------
        :pathway: The synaptic pathway stimulated in the protocol

        :protocol: The acquisition protocol used in the trial. Currently, only |nbsp|
            Clampex protocols (core.pyabfbridge.ABFProtocol) are supported.

        :concatenateEvents: When ``True`` (default) and the pathway is stimulated on |nbsp|
            distinct acquisition epochs in the same sweep, the TriggerEvents from these
            epochs will be concatenated.


    Returns:
    --------
        A (possibly empty) mapping of key -> value, where:

        :key: (``int``) is the index of the sweep where the protocol triggers synaptic |nbsp|
            stimuli on the specified pathway.

            Sweeps during which the given pathway is **not** stimulated are excluded.

        :value: ``list`` of ``TriggerEvent`` objects with type ``TriggerEventType.presynaptic`` |nbsp|
            containing the timings of the synaptic stimuli  relative to the start of the sweep.

            For Clampex protocols, where a sweep is divided in a number of "epochs" |nbsp|
            (Scipyen's ``ABFEpoch`` objects) the function will generate a ``presynaptic`` |nbsp|
            ``TriggerEvent`` for each epoch that was configured, in the protocol, to |nbsp|
            emit synaptic stimuli.

            If needed, these ``TriggerEvent`` objects can be concatenated post-hoc |nbsp|
            to create a single ``TriggerEvent`` object of the same ``TriggerEventType``.


    .. note::
        Only stimuli sent via digital channels are supported at the moment.


    """
    # NOTE: 2026-05-04 08:58:36 DO NOT DELETE
    # this function, while at module level, is used by PathwaysStimulationLayout

    assert pathway.adc in (d.physicalIndex for d in protocol.ADCs), f"The pathway's ADC index not {pathway.adc} used in this protocol"
    assert pathway.dac in (d.physicalIndex for d in protocol.DACs), f"The pathway's DAC index not {pathway.dac} used in this protocol"
    # assert pathway.adc in tuple(map(lambda d: d.physicalIndex, protocol.ADCs)), f"The pathway's ADC index not {pathway.adc} used in this protocol"
    # assert pathway.dac in tuple(map(lambda d: d.physicalIndex, protocol.DACs)), f"The pathway's DAC index not {pathway.dac} used in this protocol"
    assert protocol.acquisitionMode == pab.ABFAcquisitionMode.episodic_stimulation, f"Expecting a protocol with episodic stimulation acquisition mode; isntead got ({protocol.acquisitionMode})"

    clampMode = protocol.getClampMode(pathway.adc, pathway.dac)

    # NOTE: 2026-04-21 22:14:31 We need to find out:
    # • which digital stimulus pattern is used (main or alternate)
    # • which epochs emit DIG output that stimulates the pathway

    # digEpochs = protocol.epochsWithDigitalOutput

    triggerLabel = "EPSC" if clampMode == ephys.ClampMode.VoltageClamp else "EPSP" if clampMode == ephys.ClampMode.CurrentClamp else "fEPSP"

    hoDACActive = protocol.activeDACChannel not in (0,1)

    # isMainDAC = pathway.dac == protocol.activeDAC.physicalIndex

    stimulation_sequence = {} # mapping of sweep_index ↦ list of epoch_number(s)

    if pathway.stimulus.dig:
        protocolSEDs = protocol.getActiveDigitalChannels()

        for sed in protocolSEDs:
            sweep = sed["sweep"]
            wantsAltOutput = sweep % 2 > 0
            if protocol.alternateDigitalOutputsEnabled:
                # we want the pattern ACTUALLY being output, NOT the one defined in the DAC tab
                dp_variant = "alternate" if wantsAltOutput else "main"
            else:
                dp_variant = "main"

            for epoch, dp in sed["epochs"].items():
                digDACs = protocol.getDACsForEpoch(epoch)
                if len(digDACs) > 0 and pathway.dac in digDACs and pathway.stimulus.channel in dp[dp_variant]:
                    if hoDACActive:
                        if pathway.dac == 1 and wantsAltOutput:
                            myDac = protocol.getDAC(1)

                        elif pathway.dac == 0 and not wantsAltOutput:
                            myDac = protocol.getDAC(0)

                    else:
                        if pathway.dac == protocol.activeDACChannel:
                            mainDacNdx = digDACs.index(protocol.activeDACChannel)
                            if mainDacNdx > 0:
                                altDacNdx = mainDacNdx - 1
                            else:
                                altDacNdx = mainDacNdx + 1

                            if altDacNdx < len(digDACs):
                                altDac = protocol.getDAC(digDACs[altDacNdx])

                        myDac = altDac if wantsAltOutput else protocol.activeDAC

                    triggers = protocol.getEpochDigitalTriggers(epoch, sweep,
                                                                myDac,
                                                                pathway.stimulus.channel,
                                                                TriggerEventType.presynaptic,
                                                                label=triggerLabel,
                                                                enableEmptyEvent=False)

                    if isinstance(triggers, TriggerEvent):
                        triggers = [triggers]

                    elif not isinstance(triggers, typing.Sequence) or not all(isinstance(t, TriggerEvent) for t in triggers):
                        triggers = []

                    if len(triggers): # skip empty triggers list
                        if concatenateEvents and len(triggers) > 1:
                            t = neoutils.concatenate_events(*triggers)
                            t.labels = triggerLabel

                        if sweep not in stimulation_sequence:
                            stimulation_sequence[sweep] = triggers
                        else:
                            stimulation_sequence[sweep].extend(triggers)

    else:
        # stimuli sent via DAC-emulated TTLs # TODO 2026-04-23 22:47:56
        pass

    return stimulation_sequence

# @timefunc
def twoPathwaysSource(adc: int | str=0, dac: int | None=None,
                      path0stim: int = 0, path1stim : int = 1,
                      name: str | None=None,
                      electrodeMode: ephys.ElectrodeMode = ephys.ElectrodeMode.Null,
                      **kwargs) -> RecordingSource:
    r"""Factory for a RecordingSource in two-pathways synaptic plasticity experiments.

    Synaptic stimulation is carried out via extracellular electrodes using
    simulus devices driven by TTLs via DIG channels.

    By default DIG channel indices are 0 and 1, but they can be specified using
    the 'path0' and 'path1' parameters.

    By default, the 'dac' parameter is None, indicating a recording from an
    𝑢𝑛𝑐𝑙𝑎𝑚𝑝𝑒𝑑 RecordingSource (e.g. a field recording, or recording from an unclamped cell).

    When 'dac' parameter is specified as an int (index) or str (name), the
    source is considered to be recorded in 𝑐𝑙𝑎𝑚𝑝𝑖𝑛𝑔 mode (i.e. voltage- or
    current-clamp), and, by implication, the RecordingSource is a cell or a membrane
    patch.

    Synaptic responses are recorded on ADC 0 by default, but this can be specified
    using the 'adc' parameter as an int (index) or str (name).

    By default the source 'name' field is "cell"¹ but this can be specified using
    the 'name' parameter as a str.

    RecordingSources with more complex configurations (e.g. using photostimulation of
    synaptic activity triggered with DAC-emulated TTLs) should be constructed
    directly (see ephys.RecordingSource documentation for details).

    Named parameters:
    -----------------
    adc, dac, name: See ephys.ephys.RecordingSource constructor for a full description.
        Briefly:
        adc, dac: int, physical indexes of the ADC & DAC used
        name: str, name of the source (e.g. 'cell01')

    NOTE: for convenience, a string may be passed as first parameter (in place of `adc`).
    This will be used as the 'name' of the source, and `adc` will be set to 0 (zero).
    In this case, specifying the `name` parameter again will raise an exception.

    path0, path1 (int) >= 0 indices of DIG channels used to stimulate the pathways.

    Here, the default parameter values associate 'adc' 0 with 'dac' 0 and two
    SynapticStimulusChannel objects, using 'dig' 0 and 'dig' 1, respectively.

    Var-keyword parameters:
    --------------------------
    • `auxin` and `auxout`, and by default are set to 'None'.
    • `path0name` and `path1name`: both strings -- custom names for the two pathways
        ∘ by default, these are set to 'path0' and 'path1', respectively
        ∘ when given, they should be different
    • `path0stimname`, `path1stimname`: both strings -- curtom name for the
        SynapticStimulusChannel obejct associated with each pathway
        ∘ defaults are "path0stim" and "path1stim"

    Returns:
    --------
    An immutable ephys.ephys.RecordingSource object (a NamedTuple).

    One can create a modified version using the '_replace' method:
    (WARNING: Remember to also change the value of the RecordingSource's 'name' field)


    cell  = twoPathwaysSource()
    cell1 = twoPathwaysSource(dac=1, name="cell1")
    cell2 = cell._replace(dac=1,   name="cell1")

    assert cell1 == cell2, "The objects are different"

    ¹ It is illegal to use Python keywords as name here.

    """
    _name = None
    if isinstance(adc, str) and len(adc.strip()):
        _name = adc
        adc = 0

    if name is None:
        if isinstance(_name, str):
            name = _name
        else:
            name = "cell"

    elif isinstance(name, str):
        if isinstance(_name, str):
            raise SyntaxError("'name' was already specified by first parameter")

        if len(name.strip()) == 0:
            name = "cell"

    else:
        raise TypeError(f"'name' expected to be  str or None; instead, got {type(name).__name__}")

    assert path0stim != path1stim, "Pathways must have distinct stimulus channels"

    if isinstance(electrodeMode, (int, str)):
        if electrodeMode not in ephys.ElectrodeMode:
            raise ValueError(f"Invalid electrodeMode {electrodeMode}")

        electrodeMode = ephys.ElectrodeMode.type(electrodeMode)

    if not isinstance(electrodeMode, ephys.ElectrodeMode):
        raise TypeError(f"Invalid electrodeMode {electrodeMode}")

    p0name = kwargs.get("path0name", 'path0')
    p1name = kwargs.get("path1name", 'path1')
    s0name = kwargs.get("path0stimname", f"{p0name}_stimulus")
    s1name = kwargs.get("path1stimname", f"{p1name}_stimulus")

    syn     = SynapticStimulusChannelList(SynapticStimulusChannel(name=s0name, channel=path0stim),
                                          SynapticStimulusChannel(name=s1name, channel=path1stim))
    auxin   = kwargs.pop("auxin", None)
    auxout  = kwargs.pop("auxout", None)

    if auxin is not None:
        if not isinstance(auxin, AuxiliaryInputList):
            raise TypeError(f"'auxin' expected to be an AuxiliaryInputList or None; instead got {type(auxin).__name__}")

    else:
        auxin = AuxiliaryInputList()

    if auxout is not None:
        if not isinstance(auxout, AuxiliaryOutputList):
            raise TypeError(f"'auxout' expected to be an AuxiliaryOutputList or None; instead got {type(auxout).__name__}")
    else:
        auxout = AuxiliaryOutputList()


    ret = RecordingSource(name=name, adc=adc, dac=dac, syn=syn,
                          auxin=auxin, auxout=auxout,
                          electrodeMode=electrodeMode)

    ret.pathways[0].name = p0name
    ret.pathways[1].name = p1name
    return ret

# # # # class PathwayTrials(psygnal.EventedDict): # NOTE: 2026-11-14 23:31:50 use this to EMIT signals when contents change
# class PathwayTrials(dict):
#     r"""Mapping of pathway name: str ↦ electrophysiology data: neo.Block
#     WARNING: To be phased out for deprecation in favour of PathwayTrialsTree
#     """
#     valueChanged: typing.ClassVar[psygnal.Signal] = psygnal.Signal(typing.Self)
#     pathwayChanged: typing.ClassVar[psygnal.Signal] = psygnal.Signal(SynapticPathway)
#
#     def __init__(self, *args, **kwargs):
#         super().__init__(*args, **kwargs)
#
#         if len(self):
#             assert all(isinstance(k, SynapticPathway) for k in self), "PathwayTrials accepts only SynapticPathway objects as keys"
#             assert all(isinstance(v, neo.Block) for v in self.values()), "PathwayTrials accepts only neo.Block objects as values"
#
#         for pathway in self:
#             pathway.pathwayScheduleEpisodeChanged.connect(self.onPathwayScheduleEpisodeChange)
#
#     def __contains__(self, obj: SynapticPathway | str) -> bool:
#         if isinstance(obj, SynapticPathway):
#             return obj in self.keys()
#
#         elif isinstance(obj, str):
#             return obj in (k.name for k in self)
#
#         return False
#
#     def __getitem__(self, key: SynapticPathway | str) -> neo.Block:
#         if isinstance(key, SynapticPathway):
#             # BUG: 2026-11-25 09:25:56 FIXME
#             # if the value of a field in key (a SynapticPathway object) was changed
#             # this will raise KeyError (because membership ultimately relies on
#             # the key's hash value which will be different as a result)
#             #
#             # However, the id of the key SHOULD be the same, therefore:
#             # FIX for BUG: 2026-11-25 09:25:56
#             # 1. check if normal __getitem__ works
#             # if it doesn't then check
#             try:
#                 ret= super().__getitem__(key)
#             except KeyError:
#                 keyId = id(key)
#                 keyIds = [id(k) for k in self]
#                 traceback.print_exc()
#                 print(f"in {self.__class__.__name__}.__getitem__:\n keyId -> {keyId},\n keyIds: {keyIds}")
#
#         elif isinstance(key, str):
#             if key not in (p.name for p in self):
#                 raise KeyError(f"No pathway named {name} found")
#
#             pathway = [p for p in self if p.name == key]
#
#             if len(pathway) > 1:
#                 raise RuntimeError(f"Duplicate pathway name: {name}")
#
#             return super().__getitem__(pathway[0])
#
#         else:
#             raise TypeError(f"Invalid key type {type(key).__name__} when a SynapticPathway or str (SynapticPathway name)was expected")
#
#     def __setitem__(self, key: SynapticPathway, value: neo.Block):
#         # print(f"{self.__class__.__name__}.__setitem__({key}, {value})")
#         if not isinstance(key, SynapticPathway):
#             raise TypeError(f"Invalid key type {type(key).__name__} when a SynapticPathway was expected")
#
#         if not isinstance(value, neo.Block):
#             raise TypeError(f"Invalid value type {type(value).__name__} when a neo.Block was expected")
#
#         super().__setitem__(key, value)
#
#     def __hash__(self):
#         return hash(tuple(self.keys()), tuple(self.values()))
#
#     @property
#     def pathways(self):
#         yield from self
#
#     @property
#     def pathwayNames(self):
#         yield from (p.name for p in self)
#
#     def onPathwayScheduleEpisodeChange(self, pathway, schedule, episode,
#                                        episodeAttr, newVal, oldVal):
#         if pathway not in self:
#             scipywarn(f"{pathway.name} does not exist in this {self.__class__.__name__} object")
#             return
#
#         if len(self[pathway].segments) == 0:
#             scipywarn(f"No segments associated with {pathway.name}")
#             return
#
#         if episode.endFrame < len(self[pathway].segments) and episodeAttr == "name":
#             for segment in self[pathway].segments[episode.beginFrame:episode.endFrame+1]:
#                 if oldVal in segment.name:
#                     segment.name = segment.name.replace(oldVal, newVal)
#
#             # self.valueChanged.emit(self)
#             self.pathwayChanged.emit(pathway)
#


def splitSweeps(block, pathwaySweepIndex, analogSignals, start, signalFilter = None):
    r"""Generator tha deals the trial sweeps (i.e, segments) according to the
    pathway they are meant to belong.
    Each segment retains signal with indexes specified in the
    `analogSignals` parameter.
"""
    # print(f"splitSweeps: signalFilter = {signalFilter}")
    yield from (neoutils.copy_with_data_subset(block, segments=segmentIndex,
        analogsignals=signalIndex, domain_shift=neoutils.getDomainShift(block, domain_start),
        signalFilter=signalFilter).segments for (segmentIndex, signalIndex, domain_start) in zip(pathwaySweepIndex, analogSignals, start))

def splitSweepsInTrials(stimLayout, start, *trials, signalFilter=None):
    r"""Intermediate generator to select the main ADC when dealing segments.

    The 'main' ADC is the one specified in the stimulus layout parameter `stimLayout`
    """
    # print(f"splitSweepsInTrials: signalFilter = {signalFilter}")
    pathwayADCNames = [x.name for x in stimLayout.pathwaysADCs]
    pathwaySweepIndex = [stimLayout.getSweepsForPathway(p) for p in stimLayout.pathways]

    yield from [list(splitSweeps(trial, pathwaySweepIndex, pathwayADCNames, start, signalFilter)) for trial in trials]

def dealSweepsInTrials(stimLayout, start, trials, signalFilter = None):
    # print(f"dealSweepsInTrials: signalFilter = {signalFilter}")
    r"""Intermediate generator for splitting trial segments according to pathway-specific sweeps"""
    yield from tuple(zip(*list(splitSweepsInTrials(stimLayout, start, *trials, signalFilter = signalFilter))))

def dealTrialSweeps(stimLayout, start, trials, eNames, signalFilter = None) -> dict:
    # print(f"dealTrialSweeps: signalFilter = {signalFilter}")
    segmentPools = [list(itertools.chain.from_iterable(x)) for x in dealSweepsInTrials(stimLayout, start, trials, signalFilter)]

    for pool, eName in zip(segmentPools, eNames):
        for kseg, segment in enumerate(pool):
            segment.annotate(recording_episode_name = eName)
            segment.annotate(index_in_episode = kseg)


    return {pathway.name: segmentPool for pathway, segmentPool in zip(stimLayout.pathways, segmentPools)}

def dealTrialsToPathways(pathwayTrials, stimLayout, trials, episodeNames,
                         changeExistingEpisodes: tuple[bool], /,
                         signalFilter: typing.Callable | None = None):
    # print(f"dealTrialsToPathways: signalFilter = {signalFilter}")
    sortedTrials = sorted(trials, key = lambda x: x.rec_datetime)

    episodeNameForPathway = lambda p, name: counter_suffix(name,
                                p.schedule.episodeNames,
                                returns_counter=False)

    if isinstance(episodeNames, str):
        episodeNames = [episodeNames] * len(stimLayout.pathways)

    elif (not isinstance(episodeNames, typing.Sequence)
          or len(episodeNames) != len(changeExistingEpisodes)
          or len(episodeNames) != len(stimLayout.pathways)
          or not all(isinstance(x, str) and len(x.strip()) for x in episodeNames)
          ):
        raise ValueError("When a sequence, `episodeName` must have as many non-empty strings as there are pathway in the stimulation layout `stimLayout`")

    for k in range(len(episodeNames)):
        if not changeExistingEpisodes[k]:
            episodeNames[k] = episodeNameForPathway(stimLayout.pathways[k], episodeNames[k])

    blockStarts = [
        pathway.schedule[0].begin if len(pathway.schedule) else sortedTrials[0].rec_datetime
        for pathway in stimLayout.pathways
        ]


    # populate the pathway blocks (extends their segments with
    # segment data dealt from the trials)
    pathwaySegmentPools = dealTrialSweeps(stimLayout, blockStarts,
                sortedTrials, episodeNames, signalFilter)

    for kp, pathway in enumerate(stimLayout.pathways):
        if pathway not in pathwayTrials or not isinstance(pathwayTrials[pathway], neo.Block):
            pathwayTrials[pathway] = neo.Block(name = pathway.name)

        pathwayEpisodeSegments = pathwaySegmentPools[pathway.name]

        eName = episodeNames[kp]
        eType = RecordingEpisodeType.Monitoring # good default; may have to change manually in UI
        pathSweeps = stimLayout.getSweepsForPathway(pathway)

        for ks, segment in enumerate(pathwayEpisodeSegments):
            # NOTE: 2026-11-07 21:16:01
            # I think it is OK here to pass segments by reference as
            # pathwayBlock is temporary
            segname = f"{segment.annotations['index_in_episode']} in episode {segment.annotations['recording_episode_name']}"
            segment.name = f"Sweep {segname}"
            segment.annotate(recording_episode_type = eType)
            segment.annotate(protocol_sweep = pathSweeps)

        begin = pathwayEpisodeSegments[0].rec_datetime
        end = pathwayEpisodeSegments[-1].rec_datetime

        if changeExistingEpisodes[kp] and eName in pathway.schedule:
            episode = pathway.schedule[eName]
            assert len(episode) == 1, f"Duplicate episodes names found ({eName})"
            episode = episode[0]

            # print(f"\t-> found episode {episode}")

            episodeNdx = pathway.schedule.index(episode)
            nExtraFrames = len(pathwayEpisodeSegments)

            if len(pathwayTrials[pathway].segments) == 0:
                episode.nFrames = nExtraFrames
                pathwayTrials[pathway].segments.extend(pathwayEpisodeSegments)

            else:
                originalEpisodeSegmentsInPathway = pathwayTrials[pathway].segments[episode.beginFrame:episode.beginFrame+episode.nFrames]
                precedingSegments = pathwayTrials[pathway].segments[0:episode.beginFrame]
                succeedingSegments = pathwayTrials[pathway].segments[episode.beginFrame+episode.nFrames:]
                newEpisodeSegmentsInPathway = neoutils.timeSortedSegments(
                    originalEpisodeSegmentsInPathway + pathwayEpisodeSegments
                    )

                for ks, segment in enumerate(newEpisodeSegmentsInPathway):
                    segment.name = f"Sweep {ks} in episode {episode.name}"

                pathwayTrials[pathway].segments = precedingSegments + newEpisodeSegmentsInPathway + succeedingSegments

                episode.nFrames += nExtraFrames

                pathway.schedule[episodeNdx] = episode

                for eNdx in range(episodeNdx+1, len(pathway.schedule)):
                    pathway.schedule[eNdx].beginFrame += nExtraFrames

        else:
            assert eName not in pathway.schedule, f"An episode named {eName} already exists"

            episode = RecordingEpisode(
                    name=eName,
                    begin=begin,
                    end=end,
                    nFrames = len(pathwayEpisodeSegments),
                    protocol = stimLayout.protocol,
                    episodeType = eType,
                    stimLayout = stimLayout,
                    )

            episode.fieldEvents.connect(pathway.schedule.fieldEvent)

            # NOTE: 2026-11-07 22:44:20
            # this should remove the need to call pathway.schedule.sort()
            episodeNdx = pathway.schedule.addEpisode(episode)

            # NOTE: 2026-11-07 22:56:47
            # now, populate pathwayTrials neo.Block with the segments corresponding
            # to the episode
            if len(pathwayTrials[pathway].segments) == 0:
                pathwayTrials[pathway].segments.extend(pathwayEpisodeSegments)

            else:
                if episodeNdx < len(pathway.schedule.episodes)-1:
                    # NOTE: 2026-11-07 23:17:38
                    # episode was INSERTED somewhere inside the schedule,
                    # possibly at the very beginning
                    #
                    pathwayTrials[pathway].segments = pathwayTrials[pathway].segments[0:episode.beginFrame] + pathwayEpisodeSegments + pathwayTrials[pathway].segments[episode.beginFrame:]

                else:
                    # NOTE: 2026-11-07 23:14:22
                    # episode was APPENDED to schedule
                    pathwayTrials[pathway].segments.extend(pathwayEpisodeSegments)
