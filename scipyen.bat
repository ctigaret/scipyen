@echo off
set QT_API=pyside6
set PYQTGRAPH_QT_LIB=PySide6
set FORCE_QT_API=1

call python -Xfrozen_modules=off src\scipyen\scipyen.py
