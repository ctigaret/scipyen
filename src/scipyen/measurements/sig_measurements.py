# SPDX-FileCopyrightText: 2026 Cezar M. Tigaret <cezar.tigaret@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-License-Identifier: LGPL-2.1-or-later

r"""Measurement functors"""

# ### BEGIN standard library imports
#
from copy import copy, deepcopy # noqa: I001
import functools
import operator as ops
import types
#
# ### END   standard library imports

# ### BEGIN 3rd party packages
#
import quantities as pq
import numpy as np
import neo
#
# ### END   3rd party packages

# ### BEGIN Scipyen modules
#
from core import deferremeasures as dms
from core import signalprocessing as sigp
from ephys import ephys
from gui.cursors import DataCursor
#
# ### END   Scipyen modules

# ### BEGIN Deferred cursor generators
#
def dataCursorGenerator(span: pq.Quantity) -> functools.partial:
    assert span.size==1, "Expecting a scalar Quantity"
    return functools.partial(DataCursor, span=span)

def dataCursorDeferredComputation(fn: functools.partial, name: str = "CursorGen") -> dms.DComp:
    if not isinstance(name, str) or len(name.strip()) == 0:
        name = "CursorGen"
    return dms.DComp(fn, name=name)
#
# ### END   Deferred cursor generators

# ### BEGIN Deferred accessors
#
def deferredItemGetter(name: str) -> dms.itemGetter: # this is a functor
    assert isinstance(name, str) and len(name.strip()) > 0, "A name must be supplied"
    return dms.itemGetter(name)
#
# ### END   Deferred accessors

# ### BEGIN Deferred location adaptors
#
def epochAdaptorDeferredOperation(epoch: neo.Epoch, reference: pq.Quantity, name: str = "EpochAdaptorDOp") -> dms.DOp:
    r"""Return a deferred operator to adapt coordinates of `epoch` to a new reference.

Parameters:
-----------

:epoch: a neo.Epoch

:reference: a scalar Quantity with same units as the domain of `epoch` (i.e. as `epoch.times`)

:name: a non-empty string

"""
    assert isinstance(name, str) and len(name.strip()) > 0, "A name must be supplied"
    return dms.DOp(functools.partial(ephys.adapt_location_to_lower_domain_bounds,
                                     epoch, reference))

def epochAdaptorDeferredCallChain(sigStart: dms.DOp, epochAdaptor: dms.DOp, name: str = "EpochAdaptorCC") -> dms.DCC:
    return dms.DCC((sigStart, epochAdaptor), name=name)

def epochEndAdaptorDeferredCallChain(epochAdaptor: dms.DCC, deltaT: pq.Quantity, name:str = "EpochEndAdaptorDC") -> dms.DCC:
    return dms.DCC(epochAdaptor, dms.DOp(ops.attrgetter, ("times",)), dms.DOp(ops.add, deltaT), name=name)
#
# ### END   Deferred location adaptors

# ### BEGIN SOS_based signal processing filters
#
def deferredSOSFilter(sos_kernel: np.ndarray, name: str) -> dms.DSM:
    # e.g., SigDehumDM in script_synaptic_responses
    assert isinstance(name, str) and len(name.strip()) > 0, "A name must be supplied"
    return dms.DSM(ephys.signal_reduce, None, name=name,
                   posargs = (functools.partial(sigp.sosfilter, kernel=sos_kernel)))

def deferredSignalFiltering(sosFilter: dms.DSM = dms.itself, name:str="") -> dms.DComp:
    r"""sosFilter may be replaced with `dms.itself` for a no-op"""
    return dms.DComp(sosFilter, name=name)

#
# ### END   SOS_based signal processing filters

# ### BEGIN operators and measures - applicable to any signal
#
def signalTStartDeferredOperator(name: str = "SignalTStartDeferredOperator") -> dms.DOp:
    return dms.DOp(ops.attrgetter, ("t_start, "), name=name)

# pre-maid (static)
SignalTStartDeferredOperator: dms.DOp = dms.DOp(ops.attrgetter, ("t_start, "), name="SignalTStartDeferredOperator")

def signalTStartDeferredMeasure(defOp: dms.DOp, name: str = "SignalTStartDeferredMeasure") -> dms.DSM:
    return dms.DSM(defOp, None, name=name)

# pre-maid (static)
SignalTStartDeferredMeasure: dms.DSM = dms.DSM(SignalTStartDeferredOperator, None, name="SignalTStartDeferredMeasure")

def signalAverageMeasure(locatorAdaptor: dms.CC, name: str = "DC") -> dms.DSM:
    """Locator-based signal averaging.

Parameters:
-----------
locatorAdaptor: a deferred call chain to adapt a location to the actual signal domain
    e.g. the result from epochAdaptorDeferredCallChain(…) can be passed here
"""

    ret = dms.DSM(ephys.signal_average, locatorAdaptor, name=name)
    ret.do(ops.methodcaller, "flatten").do(ops.getitem, 0)
    return ret

def capacitanceTransientPeakLocation(transientLocatorFn: types.FunctionType | functools.partial,
                                     epochAdaptor: dms.DCC, name: str = "CapacitanceTransPeakLocationDM") -> dms.DSM:
    return dms.DSM(transientLocatorFn, epochAdaptor, name=name).do(ops.methodcaller, ("flatten")).do(ops.itemgetter, (0,))


def capacitancetransientLocationDataCursorGenerator(peakLocation: dms.DSM, cursorGenerator: functools.partial,
                                                    cursorName: str,
                                                    name: str = "CapTransLocDataCursorGeneratorDComp") -> dms.DComp:
    return dms.DComp(peakLocation, name=name).do(cursorGenerator, cursorName)

def capacitanceTransientMeasure(transientValueFn: types.FunctionType, | functools.partial,
                                epochAdaptor: dms.DCC,
                                deferredDCMeasure: dms.DSM, name = "CapTransValueDM"
                                ) -> dms.DSM:
    return dms.DSM(transientValueFn, epochAdaptor, name=name
                   ).do(ops.getitem, 0
                        ).do(ops.sub, (deferredDCMeasure, ("<0>"))
                             ).do(ops.methodcaller, "flatten"
                                  ).do(ops.getitem, 0)

def deferredRsMeasure(capTransientValueDM: dms.DSM, testCmd: pq.Quantity, name: str = "RsDM") -> dms.DSM:
    ret = deepcopy(capTransientValueDM).do(ops.pow, -1
                                            ).do(ops.mul, testCmd
                                                 ).do(ops.methodcaller, "rescale", ps.megaohm
                                                      ).do(np.abs)
    ret.name = name
    return ret
#
# ### END   operators and computations - applicable to any signal
