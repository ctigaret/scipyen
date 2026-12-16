# SPDX-FileCopyrightText: 2026 Cezar M. Tigaret <cezar.tigaret@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-License-Identifier: LGPL-2.1-or-later

r"""Signal processing with deferred code"""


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


# ### BEGIN SOS_based signal processing filters
#
def sosFilterDM(sos_kernel: np.ndarray, name: str="SOSFilterDM") -> dms.DSM:
    # in script_synaptic_responses ->
    #   SigDehumDM
    assert isinstance(name, str) and len(name.strip()) > 0, "A name must be supplied"
    return dms.DSM(ephys.signal_reduce, None, name=name,
                   posargs = (
                                functools.partial(
                                                    sigp.sosfilter,
                                                    kernel=sos_kernel
                                                  ),
                              )
                   )

def signalFilterDComp(sosFilter: dms.DSM = dms.itself, name:str="SOSFilter") -> dms.DComp:
    r"""sosFilter may be replaced with `dms.itself` for a no-op i.e. bypassing filter.
Employ this strategy when using this DComp in a deferred processsing cascade
"""
    assert isinstance(name, str) and len(name.strip()) > 0, "A name must be supplied"
    return dms.DComp(sosFilter, name=name)

#
# ### END   SOS_based signal processing filters

