# SPDX-FileCopyrightText: 2026 Cezar M. Tigaret <cezar.tigaret@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-License-Identifier: LGPL-2.1-or-later

r"""Deferred operations and adaptor for signal locators"""

from copy import copy, deepcopy # noqa: I001,F401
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
from core import deferredmeasures as dms
from core import signalprocessing as sigp
from ephys import ephys
from gui.cursors import DataCursor


def extremumLocatorFn(inward:bool) -> types.FunctionType:
    return ephys.signal_domain_min if inward else ephys.signal_domain_max

# ### BEGIN Deferred cursor generators
#
def dataCursorGeneratorFn(span: pq.Quantity) -> functools.partial:
    assert span.size==1, "Expecting a scalar Quantity"
    return functools.partial(DataCursor, span=span)

def dataCursorDComp(span: pq.Quantity, name: str = "CursorGen") -> dms.DComp:
    assert isinstance(name, str) and len(name.strip()), "'name' must be supplied"

    return dms.DComp(dataCursorGeneratorFn(span), name=name)
#
# ### END   Deferred cursor generators

# ### BEGIN Deferred epoch adaptors
#
def epochAdaptorDOp(epoch: neo.Epoch, reference: pq.Quantity, name: str = "EpochAdaptorDOp") -> dms.DOp:
    r"""Returns a deferred operator to adapt coordinates of `epoch` to a new reference.

Parameters:
-----------

:epoch: a neo.Epoch

:reference: a scalar Quantity with same units as the domain of `epoch` (i.e. as `epoch.times`)

:name: a non-empty string

"""
    # in script_synaptic_responses.generateMeasurements ->
    #   DCEpochAdaptorDOp with dc_epoch and protocolSweepStart parsed from protocol
    #   MTEpochAdaptorDOp
    #   StimEpochAdaptorDOp
    #   SynResponseReferenceEpochAdaptorDOp
    assert isinstance(name, str) and len(name.strip()) > 0, "A name must be supplied"
    return dms.DOp(
                    functools.partial,
                    (
                        ephys.adapt_location_to_lower_domain_bounds,
                        epoch,
                        reference
                    ),
                    name=name
                    )

def epochAdaptorDCC(sigStart: dms.DOp, epochAdaptor: dms.DOp, name: str = "EpochAdaptorCC") -> dms.DCC:
    """Returns a deferred call chain to an Epoch start adaptor deferred operator"""
    # in script_synaptic_responses.generateMeasurements ->
    #   DCEpochAdaptorCC with sigStart = SigTStartDOp and epochAdaptor = DCEpochAdaptorDOp
    assert isinstance(name, str) and len(name.strip()) > 0, "A name must be supplied"
    return dms.DCC(
                    (
                        sigStart, # -> SigTStartDOp
                        epochAdaptor # -> DCEpochAdaptorDOp
                    ), name=name
                  )

def epochEndAdaptorDCC(epochAdaptor: dms.DCC, deltaT: pq.Quantity, name:str = "EpochEndAdaptorCC") -> dms.DCC:
    assert isinstance(name, str) and len(name.strip()) > 0, "A name must be supplied"
    return dms.DCC(epochAdaptor, dms.DOp(ops.attrgetter, ("times",)),
                   dms.DOp(ops.add, deltaT), name=name)
#
# ### END   Deferred epoch adaptors


# in script_synaptic_responses:
#   SigTStartDOp
SignalStartDOp: dms.DOp = dms.DOp(ops.attrgetter, ("t_start, "), name="SignalStartDeferredOperator")

# in script_synaptic_responses:
#   SigTStartDM
SignalStartDM: dms.DSM = dms.DSM(SignalStartDOp, None, name="SignalStartDeferredMeasure")
