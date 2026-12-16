# SPDX-FileCopyrightText: 2026 Cezar M. Tigaret <cezar.tigaret@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-License-Identifier: LGPL-2.1-or-later

r"""Measurement functors"""

# ### BEGIN standard library imports
#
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

from measurements.helpers import itemGetterDComp, ItemGetterDComp
from measurements.sig_locators import dataCursorGeneratorFn, dataCursorDComp
#
# ### END   Scipyen modules

# ### BEGIN function choosers
#
def extremumFn(inward: bool) -> types.FunctionType:
    return ephys.signal_min if inward else ephys.signal_max

#
# ### END   function choosers



# ### BEGIN operators and measures - applicable to any signal
#
def signalStartDOp(name: str = "SignalStartDeferredOperator") -> dms.DOp:
    return dms.DOp(ops.attrgetter, ("t_start, "), name=name)


def signalStartDM(defOp: dms.DOp, name: str = "SignalStartDeferredMeasure") -> dms.DSM:
    return dms.DSM(defOp, None, name=name)

# pre-maid (static)
def signalAverageDM(locatorAdaptor: dms.DCC, name: str = "DC") -> dms.DSM:
    """Locator-based signal averaging.

Parameters:
-----------
locatorAdaptor: a deferred call chain to adapt a location to the actual signal domain
    e.g. the result from epochAdaptorDCC(…) can be passed here
"""

    ret = dms.DSM(ephys.signal_average, locatorAdaptor, name=name)
    ret.do(ops.methodcaller, "flatten").do(ops.getitem, 0)
    return ret

def capacitiveTransientPeakLocationDM(transientLocatorFn: types.FunctionType | functools.partial,
                                     epochAdaptor: dms.DCC, name: str = "CapacitanceTransPeakLocationDM") -> dms.DSM:
    return dms.DSM(transientLocatorFn, epochAdaptor, name=name).do(ops.methodcaller, ("flatten")).do(ops.itemgetter, (0,))


def capacitiveTransientLocationDataCursorGeneratorDComp(peakLocation: dms.DSM, cursorGenerator: functools.partial,
                                                    cursorName: str,
                                                    name: str = "CapTransLocDataCursorGeneratorDComp") -> dms.DComp:
    return dms.DComp(peakLocation, name=name).do(cursorGenerator, cursorName)

def capacitiveTransientDM(transientValueFn: types.FunctionType | functools.partial,
                                epochAdaptor: dms.DCC,
                                deferredDCMeasure: dms.DSM, name = "CapTransValueDM"
                                ) -> dms.DSM:
    return dms.DSM(transientValueFn, epochAdaptor, name=name
                   ).do(ops.getitem, 0
                        ).do(ops.sub, (deferredDCMeasure, ("<0>"))
                             ).do(ops.methodcaller, "flatten"
                                  ).do(ops.getitem, 0)

def rsDM(capTransientValueDM: dms.DSM, testCmd: pq.Quantity, name: str = "RsDM") -> dms.DSM:
    ret = deepcopy(capTransientValueDM).do(ops.pow, -1
                                            ).do(ops.mul, testCmd
                                                 ).do(ops.methodcaller, "rescale", pq.megaohm
                                                      ).do(np.abs)
    ret.name = name
    return ret

def capacitiveDecaySliceDM(transientLocatorFn: types.FunctionType | functools.partial,
                         epochStartAdaptor: dms.DCC, epochEndAdaptor: dms.DCC,
                         name="CapDecaySliceDM") -> dms.DSM:
    return dms.DSM(ephys.signal_slice, ([capacitiveTransientPeakLocationDM(transientLocatorFn, epochStartAdaptor),
                                         epochEndAdaptor]),
                    name=name)

def membraneTestCapativeDecayFitDOp(decayFitModel, fitTable, adjustFitTable:bool,
                                    name:str = "MTDecayFitDOp") -> dms.DOp:
    return dms.DOp(functools.partial, (ephys.signal_fit, None, decayFitModel, fitTable),
                   kwargs={"adjustFitTable": adjustFitTable},
                   name=name)

def membraneTestCapacitiveDecayFitDCC(transientLocatorFn: types.FunctionType | functools.partial,
                                      epochStartAdaptor: dms.DCC, epochEndAdaptor: dms.DCC,
                                      decayFitModel, fitTable, adjustFitTable: bool,
                                      name:str = "MTDecayFitCC") -> dms.DCC:
    return dms.DCC(capacitiveDecaySliceDM(transientLocatorFn, epochStartAdaptor, epochEndAdaptor),
                   membraneTestCapativeDecayFitDOp(decayFitModel, fitTable, adjustFitTable),
                   name=name)

def membraneTestCapacitiveDecayFitDM(transientLocatorFn: types.FunctionType | functools.partial,
                                      epochStartAdaptor: dms.DCC, epochEndAdaptor: dms.DCC,
                                      decayFitModel, fitTable, adjustFitTable: bool,
                                      name:str = "MTDecayFitCC") -> dms.DSM:
    """Wraps the result of membraneTestCapacitiveDecayFitDCC into a DSM"""


def membraneTestSteadyStateDM(transientLocatorFn: types.FunctionType | functools.partial,
                              epochStartAdaptor: dms.DCC, epochEndAdaptor: dms.DCC,
                              decayFitModel, fitTable, adjustFitTable:bool,
                              name: str = "MTDecayFit") -> dms.DSM:
    return dms.DSM(membraneTestCapacitiveDecayFitDCC(transientLocatorFn, epochStartAdaptor, epochEndAdaptor,
                                                     decayFitModel, fitTable, adjustFitTable),
                    None, name=name
                    ).do(
                        (ops.getitem, 0),
                        (ops.getitem, -1)
                        )

def rInDM(transientLocatorFn: types.FunctionType | functools.partial,
                              epochStartAdaptor: dms.DCC, epochEndAdaptor: dms.DCC,
                              testCmd, decayFitModel, fitTable, adjustFitTable:bool,
                              name: str = "RInDM") -> dms.DSM:

    # in script_synaptic_responses ->
    #   DCMeasureDM with DCEPochAdaptorCC as
    dcMeasureDM = signalAverageDM(epochStartAdaptor)
    return membraneTestSteadyStateDM(transientLocatorFn, epochStartAdaptor, epochEndAdaptor,
                                     decayFitModel, fitTable, adjustFitTable,
                                     name=name
                                     ).do(
                                         ops.sub,
                                         (dcMeasureDM, ("<0>"))
                                         ).do(
                                                (ops.methodcaller, "flatten"),
                                                (ops.itemgetter, 0),
                                                (ops.pow, -1),
                                                (ops.mul, testCmd),
                                                (ops.methodcaller, ("rescale", pq.megaohm)),
                                                (np.abs,),
                                         )

#
# ### END   operators and computations - applicable to any signal

# ### BEGIN pre-maid (static)
#

#
# ### END   pre-maid (static)

