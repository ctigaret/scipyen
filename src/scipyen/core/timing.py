
from contextlib import (
    contextmanager,
    ContextDecorator,
)
from functools import wraps
import time
from qtpy import QtCore

class Timer(object):
    r"""Recipe 13.13 "Making a Stopwatch Timer" in Python Cookbook 3rd Ed. 2013"""

    def __init__(self, func=time.perf_counter):
        self.elapsed = 0.0
        self._func = func
        self._start = None

    def start(self):
        if self._start is not None:
            raise RuntimeError("Already started")

        self._start = self._func()

    def stop(self):
        if self._start is None:
            raise RuntimeError("Not started")

        end = self._func()

        self.elapsed += end - self._start
        self._start = None

    def reset(self):
        self.elapsed = 0.0

    @property
    def running(self):
        return self._start is not None

    def __enter__(self, *args):
        # for use as context manager
        self.start()
        return self

    def __exit__(self):
        # for use as context manager
        self.stop()

def timefunc(func):
    r"""Decorator for timing function execution
    Recipe 14.13 "Profiling and Timing Your Programs"
    From Python Cookbook 3rd Ed. 2013
    """

    @wraps(func)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        r = func(*args, **kwargs)
        end = time.perf_counter()
        print(f"{func.__module__}.{func.__name__} : {end-start} s") #.format(func.__module__, func.__name__, end - start))
        return r

    return wrapper

def timemethod(func):
    r"""Decorator for timing function execution
    Recipe 14.13 "Profiling and Timing Your Programs"
    From Python Cookbook 3rd Ed. 2013
    """

    @wraps(func)
    def wrapper(self, *args, **kwargs):
        start = time.perf_counter()
        r = func(self, *args, **kwargs)
        end = time.perf_counter()
        selfName = ""
        if isinstance(self, QtCore.QObject) and hasattr(self, "objectName"):
            selfName = f"<{self.objectName()}>"
        print(f"{self.__class__.__module__}.{self.__class__.__name__}{selfName}.{func.__name__} : {end-start} s") #.format(func.__module__, func.__name__, end - start))
        return r

    return wrapper

def processtimefunc(func):
    r"""Recipe 14.13 "Profiling and Timing Your Programs"
    From Python Cookbook 3rd Ed. 2013
    """

    @wraps(func)
    def wrapper(*args, **kwargs):
        start = time.process_time()
        r = func(*args, **kwargs)
        end = time.process_time()
        print("{}.{} : {} s".format(func.__module__, func.__name__, end - start))
        return r

    return wrapper


@contextmanager
def timeblock(label, verbose: bool = True):
    r"""Recipe 14.13 "Profiling and Timing Your Programs"
    From Python Cookbook 3rd Ed. 2013
    """
    if verbose:
        start = time.perf_counter()
        try:
            yield
        finally:
            end = time.perf_counter()
            print("{} : {}".format(label, end - start))
    else:
        yield


@contextmanager
def processtimeblock(label):
    r"""Recipe 14.13 "Profiling and Timing Your Programs"
    From Python Cookbook 3rd Ed. 2013
    """
    start = time.process_time()
    try:
        yield
    finally:
        end = time.process_time()
        print("{} : {}".format(label, end - start))
