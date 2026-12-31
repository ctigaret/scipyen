# $Id: measurements_gui.py $
# SPDX-FileCopyrightText: 2026 Cezar M. Tigaret <cezar.tigaret@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-License-Identifier: LGPL-2.1-or-later

r"""GUI for measurement functors

BasicSignalMeasurement:
----------------------
Return scalar quantity or sequence of scalar quantity (depending on the values
 of `channel` and `outer` function parameters)

They are DeferredSignalMeasure objects that use module-level,
`@signalmeasurement`-decorated functions (the `@signalmeasurement` decorator
is defined in measurement_utils module).

Currently, the only `@signalmeasurement`-decorated functions are defined in the
ephys.ephys module.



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

* location specifier:

    * from signal viewer (SV) -> pass a SV and check for
        *) signal cursors (in SV - mostly vertical as they are defined within the signal domain
            crosshair can be used for the X coordinate onnly
        *) epochs (in SV data)
        *) events (in SV data)

    * from ephys protocol (currently, ABFProtocol only)
        requires a SV to plot the data (signal | segment | block)
        the protocol supplies:
       *) protocol epoch(s)
       *) trigger events (parsed from protocol)

    * from locator: use LocatorWidget -
        template similar to this one but using Location Processor Functions
         - details below (to be written)

    * manual: enter location manually, as Quantity(ies) in domain units:
        * single location
        * pair of locations ->
            * measurememnt across a "slice" interval
            * independent measurements at two domain coordinates
        * sequence of locations:
            * 𝑵 even-number of elements:
                * 𝑵-1 measurements over 𝑵-1 intervals
                * 𝑵 independent single-coordinate measurements

* location modifier: dynamic (checkbox)
    flags that the location must be adapted to the actual domain boundaries
    of the signal when the measurement is executed.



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
from core import qtutils
from core import signalprocessing as sigp
from ephys import (ephys, ephys_protocol, ephys_pathways, ephys_mappings)
from gui.cursors import DataCursor
from gui.signalviewer import SignalViewer

from measurements.helpers import itemGetterDComp, ItemGetterDComp
from measurements.sig_locators import dataCursorGeneratorFn, dataCursorDComp
from measurements import measurement_utils as msu

from measurements.BasicSignalMeasurementWidget_ui import Ui_BasicSignalMeasurementWidget

class BasicSignalMeasurement(QtWidgets.QWidget, Ui_BasicSignalMeasurementWidget):
    # TODO: 2026-12-30 01:04:43
    # if location source is:    -> populate locationTypeComboBox as follows:
    #
    # protocol                      Epoch (protocol epoch -> neo.Epoch)
    #                               TriggerEvent (DIG patterns to neo.TriggerEvent)
    #
    #                               ->-> indicate these as overlays in viewer if ∃ viewer
    #
    # viewer                        Epoch (in data) -> check they ∃
    #                               TriggerEvent (in data) -> check they ∃
    #                               Signalcursor (in data) -> check they ∃
    #
    # manual                        domain coordinate(s)
    #                               ->-> indicate these as overlays in viewer if ∃ viewer:
    #                                       SignalCursor (if one coordinate)
    #                                       Tag overlay or vertical cursors (if odd number of coordinates)
    #                                       Epoch or Tag overlay (if even number of coordinates)
    #
    # locator                       supply a deferred locator functor (e.g. peak/trough finder, feature finder)
    #

    # ### BEGIN design
    #
    # manual location page -> decide to use either:
    #   1. TableEditorWidget
    #       requires location specs as tabular data (array/matrix etc) which may
    #       not always be the case
    #
    #       doable is presenting a list of quantity arrays, BUT in this case the
    #       the item delegate opens a tableeditor widget; to avoid this, I must
    #       code a flag to force the use of array editor widget instead of table editor widget
    #
    #   2. OR design a custom ListWidget
    #       use small_widgets.ArrayEditorWidget as item delegate for each item
    #       context menu to allow addition, removal, sorting
    #       ALTERNATIVELY this can be a TableEditorWidget with a single column
    #       using ArrayEditorWidget as item delegate
    #
    #       this is a more long-term project which woudl involve a custom ListItemModel
    #       which I may revisit in the new year (useful for other things like as well)
    #
    #    Option (1) looks more doable right now
    #
    # location from layout page -> might need self.signalViewer to visualize the locations on data
    #
    #
    # ### END   design

    def __init__(self, parent: QtWidgets.QWidget | None = None, /,
                 signalViewer = None,
                 protocol = None,
                 locator = None
                 ):
        super().__init__(parent=parent)

        self.signalMeasurementFunctions = {
            func.title: func for func in ephys.__dict__.values() if msu.isSignalMeasurement(func)
            }

        self.signalMeasurementFunctionFunctions = {
            k: v for k,v in self.signalMeasurementFunctions.items() if prog.needs_function_parameter(v)
            }

        self.plainSignalMeasurementFunctions = {
            k: v for k,v in self.signalMeasurementFunctions.items() if not prog.needs_function_parameter(v)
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

        if isinstance(signalViewer, SignalViewer) and qtutils.isQObjectAlive(signalViewer):
            self._signalviewer_ = signalViewer
        else:
            self._signalViewer_ = None

        if isinstance(protocol, ephys_protocol.ElectrophysiologyProtocol):
            self._protocol_ = protocol
        else:
            self._protocol_ = None

        self._locator_ = locator

        self._locationSource_ = "manual"

        self._signalMeasurementFcn_ = None

        self._measureName_ = None

        self._deferredMeasure_ = None

        self._configureUI_()

    def _configureUI_(self):
        super().setupUi(self)
        self.measurementFunctionComboBox.addItems(list(self.plainSignalMeasurementFunctions))
        self.measurementFunctionComboBox.currentTextChanged.connect(self._slot_measurementFunctionChanged)

        self.measureNameLineEdit.undoAvailable=True
        self.measureNameLineEdit.redoAvailable=True
        self.measureNameLineEdit.sig_textChanged.connect(self._slot_measureNameChanged)

        self.locationSourceRadioButtonsGroup = QtWidgets.QButtonGroup(self)
        self.locationFromStimLayoutRadioButton.setEnabled(self._protocol_ is not None)
        self.locationFromSignalViewerRadioButton.setEnabled(self._signalViewer_ is not None)

        # self.locationFromStimLayoutRadioButton.toggled.connect(self._slot_locationFromProtocolCheckStateChanged)
        # self.locationFromSignalViewerRadioButton.toggled.connect(self._slot_locationFromSignalViewerCheckStateChanged)
        # self.locationFromLocatorRadioButton.toggled.connect(self._slot_locationFromLocator)

        for k, rb in enumerate(
            (
                self.locationManualRadioButton,
                self.locationFromStimLayoutRadioButton,
                self.locationFromSignalViewerRadioButton,
                self.locationFromLocatorRadioButton,
            )
            ):
            self.locationSourceRadioButtonsGroup.addButton(rb, k)

        self.locationSourceRadioButtonsGroup.setExclusive(True)
        self.locationSourceRadioButtonsGroup.buttonToggled.connect(self._slot_locationSourceChanged)

    def _makeDeferredMeasure_(self):
        if not isinstance(self._signalMeasurementFcn_, prog.CALLABLE_TYPES):
            selFcnName = self.measurementFunctionComboBox.currentText()
            if selFcnName in self.plainSignalMeasurementFunctions:
                self._signalMeasurementFcn_ = self.plainSignalMeasurementFunctions[selFcnName]
            else:
                return

        if not isinstance(self._measureName_, str) or len(self._measureName_.strip()) == 0:
            name = self.measurementFunctionComboBox.currentText()


    @Slot(QtWidgets.QAbstractButton, bool)
    def _slot_locationSourceChanged(self, button, state):
        if state is True:
            if button is self.locationFromStimLayoutRadioButton:
                self.locationSource = "layout"
            elif button is self.locationFromSignalViewerRadioButton:
                self.locationSource = "viewer"
            elif button is self.locationFromLocatorRadioButton:
                self.locationSource = "locator"
            else:
                self.locationSource = "manual"

    @Slot(str)
    def _slot_measurementFunctionChanged(self, name: str):
        if name in self.plainSignalMeasurementFunctions:
            self._signalMeasurementFcn_ = self.plainSignalMeasurementFunctions[name]

            with qtutils.SignalBlocker(self.measureNameLineEdit):
                if not isinstance(self._measureName_, str) or len(self._measureName_.strip()) == 0:
                    self.measureNameLineEdit.setText(name)
                    self._measureName_ = name

        else:
            self._signalMeasurementFcn_ = None

    @Slot(str)
    def _slot_measureNameChanged(self, name:str):
        self.measureName = name

    @property
    def measureName(self):
        return self._measureName_

    @measureName.setter
    def measureName(self, name:str):
        if not isinstance(name, str) or len(name.strip()) == 0:
            self._measureName_ = None
        else:
            self._measureName_ = name

    @property
    def protocol(self):
        return self._protocol_

    @protocol.setter
    def protocol(self, value):
        if isinstance(value, ephys_protocol.ElectrophysiologyProtocol):
            self._protocol_ = value
        else:
            self._protocol_ = None

        self.locationFromStimLayoutRadioButton.setEnabled(self._protocol_ is not None)

    @property
    def signalViewer(self):
        return self._signalViewer_

    @signalViewer.setter
    def signalViewer(self, value):
        if isinstance(value, SignalViewer):
            self._signalViewer_ = value
        else:
            self._signalViewer_ = None

        self.locationFromSignalViewerRadioButton.setEnabled(self._signalViewer_ is not None)

    @property
    def locator(self):
        return self._locator_

    @locator.setter
    def locator(self, value):
        self._locator_ = value

    @property
    def locationSource(self):
        return self._locationSource_

    @locationSource.setter
    def locationSource(self, value:str):
        if not isinstance(value, str) or len(value.strip()) == 0:
            return

        if value.lower() in ("manual", "layout", "viewer", "locator"):
            self._locationSource_ = value.lower()

            # select UI page to define the location

            if self._locationSource_ == "manual":
                ndx = self.locationSpecStackWidget.indexOf(self.manualLocationPage)
            elif self._locationSource_ == "layout":
                ndx = self.locationSpecStackWidget.indexOf(self.locationFromLayoutPage)
            elif self._locationSource_ == "viewer":
                ndx = self.locationSpecStackWidget.indexOf(self.locationFromSignalViewerPage)
            elif self._locationSource_ == "locator":
                ndx = self.locationSpecStackWidget.indexOf(self.locationFromLocatorPage)
            else:
                return

            self.locationSpecStackWidget.setCurrentIndex(ndx)

            # TODO: 2026-12-30 10:17:23
            # repopulate the location type combo box

    @property
    def locationSourceObject(self):
        if self.locationSource == "layout":
            return self.protocol
        elif self.locationSource == "viewer":
            return self.signalViewer
        elif self.locationSource == "locator":
            return self.locator

