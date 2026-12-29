# $Id: measurements_gui.py $
# SPDX-FileCopyrightText: 2026 Cezar M. Tigaret <cezar.tigaret@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-License-Identifier: LGPL-2.1-or-later

r"""GUI for measurement functors

BasicSignalMeasurement:
----------------------
Return scalar quantity or sequence of scalar quantity (depending on the values of `channel` and `outer` function parameters)

* ephys.signal_reduce -> requires a function parameter
* ephys.signal_max
* ephys.signal_min
* ephys.signal_maxmin
* ephys.signal_minmax
* ephys.signal_average
* ephys.signal_chord_slope
* ephys.signal_chord_slope2

SignalProcessors:
-----------------
Return a signal or a compund object

* ephys.signal_slice
* ephys.signal_fit

DomainMeasurements:
-------------------
* return sample index(es)

    * ephys.signal_argmax
    * ephys.signal_argmin
    * ephys.signal_argmaxmin
    * ephys.signal_argminmax | as above but in reverse order

* return sample domain value(s) (quantity(ies))
    * ephys.signal_domain_max
    * ephys.signal_domain_min
    * ephys.signal_domain_maxmin
    * ephys.signal_domain_minmax

LocationProcessors:
-------------------

* signal mid-point value -> interpolated signal value

* signal domain extremum -> location of signal extremum, in the signal's domain (i.e. instead of index of the signal extremum!)


CompoundSignalMeasurement:
--------------------------

VoltageClampMembraneTest:
.........................

* mebrane test location adaptor (given an Epoch, Interval, or a pair of cursors)

* capacitive transient locator (peak or trough depending on the sign of the test) - needs:

    * signal domain extremum

    * membrane test location adaptor

* capacitive transient value - needs:

    * membrane test location adaptor

    * signal extremum for value at transient

    * signal average for signal baseline

    * value of test command

    * calculate difference between transient extremum and signal baseline,

    * apply Ohm's law on the result and test command value

* capacitive decay slice -> retrieve the signal region corresponding to the decay phase of the capacitive trasient - needs:

    * capacitive transient locator

    * mebrane test location adaptor

* membrane test decay fit - calls signal fit with a single or double exponential decay - needs:

    * signal fit

    * decay model

    * fit parameters

    * table for the adjustment of fit parameters

* membrane test steady-state value (I∞)- needs:

    * capacitive transient locator

    * capacitive decay slice

    * membrane test decay fit -> obtain the fitted curve

    * deferred operator to get the last sample of the fitted curve

* input resistance (Rin) - needs:

    * membrane test steady-state value

    * signal average -> to calculate signal baseline (DC)

    * test command value (potential)

    * subtract the first two then apply Ohm's law using the result and the test command value

* series (access) resistance (Rs) - needs:

    * signal extremum -> value at capacitive transient (peak or trough depending on the sign of the test command)


CurrentClampMembraneTest:
.........................

* mebrane test location adaptor (given an Epoch, Interval, or a pair of cursors)

* capacitive charging slice -> retrieve the signal region corresponding to the capacitive charging phase of the test - needs:

    * mebrane test location adaptor

* membrane test fit - calls signal fit with a single or double exponential rise (or decay, depending on the sign of the test) - needs:

    * signal fit

    * rise model

    * fit parameters

    * table for the adjustment of fit parameters

* membrane test steady-state value (V∞)- needs:

    * capacitive charging slice

    * membrane test fit

    * deferred operator to get the last sample of the fitted curve

* input resistance (Rin) - needs:

    * membrane test steady-state value

    * signal average -> to calculate signal baseline (DC)

    * test command value (injected current)

    * subtract the first two then apply Ohm's law using the result and the test command value


EvokedEventMeasurementVoltageClamp:
...................................

* amplitude

* multi-pulse (typically, paired pulse)


EvokedEventMeasurementCurrentClamp:
...................................

* evoked subthreshold event (EPSP/IPSP)

   * amplitude

   * rising slope (can be either upstroke or downstroke, depending whether the event is outward or inward)

* evoked action potential



* compound event (any combination of evoked subthreshold and / or action potential) - e.g. for STDP

EvokedEventMeasurementFieldRecording:
.....................................

    * rising slope

    * fiber volley

    * pop spike


Widget template description

I. SimpleSignalMeasurement -> generate a simple DeferredSignalMeasure
--------------------------

* combobox to select among signal measurement functions (currently def'ed in ephys module)

* name field to save this measurement


"""

# ### BEGIN standard library imports
#
import os
from copy import copy, deepcopy # noqa: I001,F401
import functools
import operator as ops
import types
#
# ### END   standard library imports

# ### BEGIN PyQt6/PySide6
#
import qtpy
from qtpy import (QtCore, QtGui, QtWidgets, QtXml, QtSvg, QtNetwork, ) # noqa
from qtpy.QtCore import (Signal, Slot, Property,) # noqa
__has_PySide6__ = False
__has_PyQt6__ =False
if os.environ["QT_API"] == "pyside6":
    __has_PySide6__ = True
    import PySide6 # noqa: I001
    from PySide6 import Shiboken # noqa
    # from PySide6.QtCore import (Signal, Slot, Property,)
    from PySide6.QtUiTools import loadUiType # -- A-HA!
    QAction = QtGui.QAction
    QActionGroup = QtGui.QActionGroup
    QShortcut = QtGui.QShortcut
else:
    if os.environ["QT_API"] == "pyqt6":
        __has_PyQt6__ = True
    from qtpy.uic import loadUiType
    QAction = QtWidgets.QAction
    QActionGroup = QtWidgets.QActionGroup
    QShortcut = QtWidgets.QShortcut

__has_qtdbus__ = False
try:
    from qtpy import QtDBus
    __has_qtdbus__ = True
except: # noqa
    __has_qtdbus__ = False

#
# ### END   PyQt6/PySide6

# ### BEGIN 3rd party packages
#
import quantities as pq  # noqa: I001
import numpy as np
import neo
#
# ### END   3rd party packages

# ### BEGIN Scipyen modules
#
from core import deferredmeasures as dms
from core import models
from core import prog
from core import signalprocessing as sigp
from ephys import ephys
from gui.cursors import DataCursor

from measurements.helpers import itemGetterDComp, ItemGetterDComp
from measurements.sig_locators import dataCursorGeneratorFn, dataCursorDComp
from measurements import measurement_utils as msu

from measurements.BasicSignalMeasurementWidget_ui import Ui_BasicSignalMeasurementWidget

class BasicSignalMeasurement(QtWidgets.QWidget, Ui_BasicSignalMeasurementWidget):
    def __init__(self, parent: QtWidgets.QWidget | None = None, /,
                 signalViewer = None,
                 ):
        super().__init__(parent=parent)

        self.signalMeasurementFunctions = {
            func.title: func for func in ephys.__dict__.values() if msu.isSignalMeasurement(func)
            }

        self.signalMeasurementFunctionFunctions = {
            k: v for k,v in self.signalMeasurementFunctions.items() if prog.needs_function_parameter(v)
            }

        # self.signalProcessorFunctions = {
        #     func.title: func for func in ephys.__dict__.values() if msu.isSignalProcessor(func)
        #     }
        #
        # self.domainMeasurementFunctions = {
        #     func.title: func for func in ephys.__dict__.values() if msu.isDomainMeasurement(func)
        #     }
        #
        # self.locationProcessorFunctions = {
        #     func.title: func for func in ephys.__dict__.values() if msu.isLocationProcessor(func)
        #     }
        #
        # self.modelFunctions = {
        #     func.title: func for func in models.__dict__.values() if models.isModelFunction(func)
        #     }

    def _configureUI_(self):
        super().setupUi(self)




