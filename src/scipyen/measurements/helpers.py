# SPDX-FileCopyrightText: 2026 Cezar M. Tigaret <cezar.tigaret@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-License-Identifier: LGPL-2.1-or-later

r"""Helper functions for the other modules in this package"""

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


# ### BEGIN Deferred accessors
#
def itemGetterDComp(name: str) -> dms.itemGetter: # this is a functor
    assert isinstance(name, str) and len(name.strip()) > 0, "A name must be supplied"
    return dms.itemGetter(name)
#
# ### END   Deferred accessors


ItemGetterDComp: dms.DComp = itemGetterDComp("ResponseLocatorGetter")

