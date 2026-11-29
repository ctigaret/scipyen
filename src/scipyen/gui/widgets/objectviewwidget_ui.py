# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'objectviewwidget.ui'
##
## Created by: Qt User Interface Compiler version 6.12.0
##
## WARNING! All changes made in this file will be lost when recompiling UI file!
################################################################################

from PySide6.QtCore import (QCoreApplication, QDate, QDateTime, QLocale,
    QMetaObject, QObject, QPoint, QRect,
    QSize, QTime, QUrl, Qt)
from PySide6.QtGui import (QBrush, QColor, QConicalGradient, QCursor,
    QFont, QFontDatabase, QGradient, QIcon,
    QImage, QKeySequence, QLinearGradient, QPainter,
    QPalette, QPixmap, QRadialGradient, QTransform)
from PySide6.QtWidgets import (QApplication, QHBoxLayout, QHeaderView, QSizePolicy,
    QSpacerItem, QToolButton, QVBoxLayout, QWidget)

from gui.widgets.objectview import ObjectView

class Ui_ObjectViewWidget(object):
    def setupUi(self, ObjectViewWidget):
        if not ObjectViewWidget.objectName():
            ObjectViewWidget.setObjectName(u"ObjectViewWidget")
        ObjectViewWidget.resize(674, 371)
        self.verticalLayout = QVBoxLayout(ObjectViewWidget)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.horizontalLayout = QHBoxLayout()
        self.horizontalLayout.setObjectName(u"horizontalLayout")
        self.refreshToolButton = QToolButton(ObjectViewWidget)
        self.refreshToolButton.setObjectName(u"refreshToolButton")
        icon = QIcon(QIcon.fromTheme(u"view-refresh"))
        self.refreshToolButton.setIcon(icon)
        self.refreshToolButton.setAutoRaise(True)

        self.horizontalLayout.addWidget(self.refreshToolButton)

        self.collapseAllToolButton = QToolButton(ObjectViewWidget)
        self.collapseAllToolButton.setObjectName(u"collapseAllToolButton")
        icon1 = QIcon(QIcon.fromTheme(u"collapse-all"))
        self.collapseAllToolButton.setIcon(icon1)
        self.collapseAllToolButton.setAutoRaise(True)

        self.horizontalLayout.addWidget(self.collapseAllToolButton)

        self.expandAllToolButton = QToolButton(ObjectViewWidget)
        self.expandAllToolButton.setObjectName(u"expandAllToolButton")
        icon2 = QIcon(QIcon.fromTheme(u"expand-all"))
        self.expandAllToolButton.setIcon(icon2)
        self.expandAllToolButton.setAutoRaise(True)

        self.horizontalLayout.addWidget(self.expandAllToolButton)

        self.resizeColumnsToolButton = QToolButton(ObjectViewWidget)
        self.resizeColumnsToolButton.setObjectName(u"resizeColumnsToolButton")
        icon3 = QIcon(QIcon.fromTheme(u"resizecol"))
        self.resizeColumnsToolButton.setIcon(icon3)

        self.horizontalLayout.addWidget(self.resizeColumnsToolButton)

        self.inlineTablesToolButton = QToolButton(ObjectViewWidget)
        self.inlineTablesToolButton.setObjectName(u"inlineTablesToolButton")
        icon4 = QIcon(QIcon.fromTheme(u"table"))
        self.inlineTablesToolButton.setIcon(icon4)
        self.inlineTablesToolButton.setCheckable(True)
        self.inlineTablesToolButton.setAutoRaise(True)

        self.horizontalLayout.addWidget(self.inlineTablesToolButton)

        self.introspectToolButton = QToolButton(ObjectViewWidget)
        self.introspectToolButton.setObjectName(u"introspectToolButton")
        icon5 = QIcon(QIcon.fromTheme(u"view-list-details"))
        self.introspectToolButton.setIcon(icon5)
        self.introspectToolButton.setCheckable(True)
        self.introspectToolButton.setAutoRaise(True)

        self.horizontalLayout.addWidget(self.introspectToolButton)

        self.valuesOnlyToolButton = QToolButton(ObjectViewWidget)
        self.valuesOnlyToolButton.setObjectName(u"valuesOnlyToolButton")
        icon6 = QIcon(QIcon.fromTheme(u"object"))
        self.valuesOnlyToolButton.setIcon(icon6)
        self.valuesOnlyToolButton.setCheckable(True)
        self.valuesOnlyToolButton.setAutoRaise(True)

        self.horizontalLayout.addWidget(self.valuesOnlyToolButton)

        self.showCallablesToolButton = QToolButton(ObjectViewWidget)
        self.showCallablesToolButton.setObjectName(u"showCallablesToolButton")
        icon7 = QIcon(QIcon.fromTheme(u"code-function"))
        self.showCallablesToolButton.setIcon(icon7)
        self.showCallablesToolButton.setCheckable(True)
        self.showCallablesToolButton.setAutoRaise(True)

        self.horizontalLayout.addWidget(self.showCallablesToolButton)

        self.showPrivateToolButton = QToolButton(ObjectViewWidget)
        self.showPrivateToolButton.setObjectName(u"showPrivateToolButton")
        icon8 = QIcon(QIcon.fromTheme(u"view-private"))
        self.showPrivateToolButton.setIcon(icon8)
        self.showPrivateToolButton.setCheckable(True)
        self.showPrivateToolButton.setAutoRaise(True)

        self.horizontalLayout.addWidget(self.showPrivateToolButton)

        self.goFirstToolButton = QToolButton(ObjectViewWidget)
        self.goFirstToolButton.setObjectName(u"goFirstToolButton")
        icon9 = QIcon(QIcon.fromTheme(u"go-first-symbolic"))
        self.goFirstToolButton.setIcon(icon9)
        self.goFirstToolButton.setAutoRaise(True)

        self.horizontalLayout.addWidget(self.goFirstToolButton)

        self.goBackToolButton = QToolButton(ObjectViewWidget)
        self.goBackToolButton.setObjectName(u"goBackToolButton")
        icon10 = QIcon(QIcon.fromTheme(u"go-previous-symbolic"))
        self.goBackToolButton.setIcon(icon10)
        self.goBackToolButton.setAutoRaise(True)

        self.horizontalLayout.addWidget(self.goBackToolButton)

        self.goNextToolButton = QToolButton(ObjectViewWidget)
        self.goNextToolButton.setObjectName(u"goNextToolButton")
        icon11 = QIcon(QIcon.fromTheme(u"go-next-symbolic"))
        self.goNextToolButton.setIcon(icon11)
        self.goNextToolButton.setAutoRaise(True)

        self.horizontalLayout.addWidget(self.goNextToolButton)

        self.horizontalSpacer = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout.addItem(self.horizontalSpacer)

        self.setEditableToolButton = QToolButton(ObjectViewWidget)
        self.setEditableToolButton.setObjectName(u"setEditableToolButton")
        icon12 = QIcon(QIcon.fromTheme(u"object-locked"))
        self.setEditableToolButton.setIcon(icon12)
        self.setEditableToolButton.setCheckable(True)
        self.setEditableToolButton.setAutoRaise(True)

        self.horizontalLayout.addWidget(self.setEditableToolButton)


        self.verticalLayout.addLayout(self.horizontalLayout)

        self.objectView = ObjectView(ObjectViewWidget)
        self.objectView.setObjectName(u"objectView")

        self.verticalLayout.addWidget(self.objectView)


        self.retranslateUi(ObjectViewWidget)

        QMetaObject.connectSlotsByName(ObjectViewWidget)
    # setupUi

    def retranslateUi(self, ObjectViewWidget):
        ObjectViewWidget.setWindowTitle(QCoreApplication.translate("ObjectViewWidget", u"Form", None))
#if QT_CONFIG(tooltip)
        self.refreshToolButton.setToolTip(QCoreApplication.translate("ObjectViewWidget", u"Refresh", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(statustip)
        self.refreshToolButton.setStatusTip(QCoreApplication.translate("ObjectViewWidget", u"Refresh", None))
#endif // QT_CONFIG(statustip)
#if QT_CONFIG(whatsthis)
        self.refreshToolButton.setWhatsThis(QCoreApplication.translate("ObjectViewWidget", u"Refresh", None))
#endif // QT_CONFIG(whatsthis)
        self.refreshToolButton.setText(QCoreApplication.translate("ObjectViewWidget", u"Refresh", None))
#if QT_CONFIG(tooltip)
        self.collapseAllToolButton.setToolTip(QCoreApplication.translate("ObjectViewWidget", u"Collapse all branches", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(statustip)
        self.collapseAllToolButton.setStatusTip(QCoreApplication.translate("ObjectViewWidget", u"Collapse all branches", None))
#endif // QT_CONFIG(statustip)
#if QT_CONFIG(whatsthis)
        self.collapseAllToolButton.setWhatsThis(QCoreApplication.translate("ObjectViewWidget", u"Collapse all branches", None))
#endif // QT_CONFIG(whatsthis)
        self.collapseAllToolButton.setText(QCoreApplication.translate("ObjectViewWidget", u"Collapse All", None))
#if QT_CONFIG(tooltip)
        self.expandAllToolButton.setToolTip(QCoreApplication.translate("ObjectViewWidget", u"Expand all branches (one level)", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(statustip)
        self.expandAllToolButton.setStatusTip(QCoreApplication.translate("ObjectViewWidget", u"Expand all branches (one level)", None))
#endif // QT_CONFIG(statustip)
#if QT_CONFIG(whatsthis)
        self.expandAllToolButton.setWhatsThis(QCoreApplication.translate("ObjectViewWidget", u"Expand all branches (one level)", None))
#endif // QT_CONFIG(whatsthis)
        self.expandAllToolButton.setText(QCoreApplication.translate("ObjectViewWidget", u"Expand All", None))
#if QT_CONFIG(tooltip)
        self.resizeColumnsToolButton.setToolTip(QCoreApplication.translate("ObjectViewWidget", u"Fit Columns Size to Contents", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(statustip)
        self.resizeColumnsToolButton.setStatusTip(QCoreApplication.translate("ObjectViewWidget", u"Fit Columns Size to Contents", None))
#endif // QT_CONFIG(statustip)
#if QT_CONFIG(whatsthis)
        self.resizeColumnsToolButton.setWhatsThis(QCoreApplication.translate("ObjectViewWidget", u"Fit Columns Size to Contents", None))
#endif // QT_CONFIG(whatsthis)
        self.resizeColumnsToolButton.setText(QCoreApplication.translate("ObjectViewWidget", u"Resize Columns", None))
#if QT_CONFIG(tooltip)
        self.inlineTablesToolButton.setToolTip(QCoreApplication.translate("ObjectViewWidget", u"Use inline tables for tabular data", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(statustip)
        self.inlineTablesToolButton.setStatusTip(QCoreApplication.translate("ObjectViewWidget", u"Use inline tables for tabular data", None))
#endif // QT_CONFIG(statustip)
#if QT_CONFIG(whatsthis)
        self.inlineTablesToolButton.setWhatsThis(QCoreApplication.translate("ObjectViewWidget", u"Use inline tables for tabular data", None))
#endif // QT_CONFIG(whatsthis)
        self.inlineTablesToolButton.setText(QCoreApplication.translate("ObjectViewWidget", u"Inline Tables", None))
#if QT_CONFIG(tooltip)
        self.introspectToolButton.setToolTip(QCoreApplication.translate("ObjectViewWidget", u"Show object members", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(statustip)
        self.introspectToolButton.setStatusTip(QCoreApplication.translate("ObjectViewWidget", u"Show object members", None))
#endif // QT_CONFIG(statustip)
#if QT_CONFIG(whatsthis)
        self.introspectToolButton.setWhatsThis(QCoreApplication.translate("ObjectViewWidget", u"Show object members", None))
#endif // QT_CONFIG(whatsthis)
        self.introspectToolButton.setText(QCoreApplication.translate("ObjectViewWidget", u"Introspect", None))
#if QT_CONFIG(tooltip)
        self.valuesOnlyToolButton.setToolTip(QCoreApplication.translate("ObjectViewWidget", u"Show value members only (hide type members)", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(statustip)
        self.valuesOnlyToolButton.setStatusTip(QCoreApplication.translate("ObjectViewWidget", u"Show value members only (hide type members)", None))
#endif // QT_CONFIG(statustip)
#if QT_CONFIG(whatsthis)
        self.valuesOnlyToolButton.setWhatsThis(QCoreApplication.translate("ObjectViewWidget", u"Show value members only (hide type members)", None))
#endif // QT_CONFIG(whatsthis)
        self.valuesOnlyToolButton.setText(QCoreApplication.translate("ObjectViewWidget", u"Values only", None))
#if QT_CONFIG(tooltip)
        self.showCallablesToolButton.setToolTip(QCoreApplication.translate("ObjectViewWidget", u"Show Function and Method Members", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(statustip)
        self.showCallablesToolButton.setStatusTip(QCoreApplication.translate("ObjectViewWidget", u"Show Function and Method Members", None))
#endif // QT_CONFIG(statustip)
#if QT_CONFIG(whatsthis)
        self.showCallablesToolButton.setWhatsThis(QCoreApplication.translate("ObjectViewWidget", u"Show Function and Method Members", None))
#endif // QT_CONFIG(whatsthis)
        self.showCallablesToolButton.setText(QCoreApplication.translate("ObjectViewWidget", u"Callables", None))
        self.showPrivateToolButton.setText(QCoreApplication.translate("ObjectViewWidget", u"Private", None))
        self.goFirstToolButton.setText(QCoreApplication.translate("ObjectViewWidget", u"First view", None))
        self.goBackToolButton.setText(QCoreApplication.translate("ObjectViewWidget", u"Previous", None))
        self.goNextToolButton.setText(QCoreApplication.translate("ObjectViewWidget", u"Next view", None))
#if QT_CONFIG(tooltip)
        self.setEditableToolButton.setToolTip(QCoreApplication.translate("ObjectViewWidget", u"Allow/Prevent Editing", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(statustip)
        self.setEditableToolButton.setStatusTip(QCoreApplication.translate("ObjectViewWidget", u"Allow/Prevent Editing", None))
#endif // QT_CONFIG(statustip)
#if QT_CONFIG(whatsthis)
        self.setEditableToolButton.setWhatsThis(QCoreApplication.translate("ObjectViewWidget", u"Allow/Prevent Editing", None))
#endif // QT_CONFIG(whatsthis)
        self.setEditableToolButton.setText(QCoreApplication.translate("ObjectViewWidget", u"Edit", None))
    # retranslateUi

