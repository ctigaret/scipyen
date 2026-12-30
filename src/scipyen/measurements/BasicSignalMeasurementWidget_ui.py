# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'BasicSignalMeasurementWidget.ui'
##
## Created by: Qt User Interface Compiler version 6.12.1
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
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QFormLayout,
    QGridLayout, QGroupBox, QHBoxLayout, QLabel,
    QRadioButton, QSizePolicy, QSpacerItem, QVBoxLayout,
    QWidget)

from gui.widgets.small_widgets import LineEdit

class Ui_BasicSignalMeasurementWidget(object):
    def setupUi(self, BasicSignalMeasurementWidget):
        if not BasicSignalMeasurementWidget.objectName():
            BasicSignalMeasurementWidget.setObjectName(u"BasicSignalMeasurementWidget")
        BasicSignalMeasurementWidget.resize(400, 300)
        self.gridLayout = QGridLayout(BasicSignalMeasurementWidget)
        self.gridLayout.setObjectName(u"gridLayout")
        self.formLayout = QFormLayout()
        self.formLayout.setObjectName(u"formLayout")
        self.label = QLabel(BasicSignalMeasurementWidget)
        self.label.setObjectName(u"label")

        self.formLayout.setWidget(0, QFormLayout.ItemRole.LabelRole, self.label)

        self.measurementFunctionComboBox = QComboBox(BasicSignalMeasurementWidget)
        self.measurementFunctionComboBox.setObjectName(u"measurementFunctionComboBox")
        sizePolicy = QSizePolicy(QSizePolicy.Policy.MinimumExpanding, QSizePolicy.Policy.Fixed)
        sizePolicy.setHorizontalStretch(1)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.measurementFunctionComboBox.sizePolicy().hasHeightForWidth())
        self.measurementFunctionComboBox.setSizePolicy(sizePolicy)

        self.formLayout.setWidget(0, QFormLayout.ItemRole.FieldRole, self.measurementFunctionComboBox)

        self.label_2 = QLabel(BasicSignalMeasurementWidget)
        self.label_2.setObjectName(u"label_2")

        self.formLayout.setWidget(1, QFormLayout.ItemRole.LabelRole, self.label_2)

        self.measureName = LineEdit(BasicSignalMeasurementWidget)
        self.measureName.setObjectName(u"measureName")
        sizePolicy1 = QSizePolicy(QSizePolicy.Policy.MinimumExpanding, QSizePolicy.Policy.Fixed)
        sizePolicy1.setHorizontalStretch(0)
        sizePolicy1.setVerticalStretch(0)
        sizePolicy1.setHeightForWidth(self.measureName.sizePolicy().hasHeightForWidth())
        self.measureName.setSizePolicy(sizePolicy1)

        self.formLayout.setWidget(1, QFormLayout.ItemRole.FieldRole, self.measureName)


        self.gridLayout.addLayout(self.formLayout, 0, 0, 1, 1)

        self.groupBox = QGroupBox(BasicSignalMeasurementWidget)
        self.groupBox.setObjectName(u"groupBox")
        self.verticalLayout = QVBoxLayout(self.groupBox)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.horizontalLayout_2 = QHBoxLayout()
        self.horizontalLayout_2.setObjectName(u"horizontalLayout_2")
        self.locationManualRadioButton = QRadioButton(self.groupBox)
        self.locationManualRadioButton.setObjectName(u"locationManualRadioButton")

        self.horizontalLayout_2.addWidget(self.locationManualRadioButton)

        self.locationFromProtocolRadioButton = QRadioButton(self.groupBox)
        self.locationFromProtocolRadioButton.setObjectName(u"locationFromProtocolRadioButton")

        self.horizontalLayout_2.addWidget(self.locationFromProtocolRadioButton)

        self.locationFromSignalViewerRadioButton = QRadioButton(self.groupBox)
        self.locationFromSignalViewerRadioButton.setObjectName(u"locationFromSignalViewerRadioButton")

        self.horizontalLayout_2.addWidget(self.locationFromSignalViewerRadioButton)

        self.locationFromLocatorRadioButton = QRadioButton(self.groupBox)
        self.locationFromLocatorRadioButton.setObjectName(u"locationFromLocatorRadioButton")

        self.horizontalLayout_2.addWidget(self.locationFromLocatorRadioButton)


        self.verticalLayout.addLayout(self.horizontalLayout_2)

        self.verticalLayout_3 = QVBoxLayout()
        self.verticalLayout_3.setObjectName(u"verticalLayout_3")
        self.horizontalLayout = QHBoxLayout()
        self.horizontalLayout.setObjectName(u"horizontalLayout")
        self.label_3 = QLabel(self.groupBox)
        self.label_3.setObjectName(u"label_3")

        self.horizontalLayout.addWidget(self.label_3)

        self.locationTypeComboBox = QComboBox(self.groupBox)
        self.locationTypeComboBox.setObjectName(u"locationTypeComboBox")
        sizePolicy1.setHeightForWidth(self.locationTypeComboBox.sizePolicy().hasHeightForWidth())
        self.locationTypeComboBox.setSizePolicy(sizePolicy1)

        self.horizontalLayout.addWidget(self.locationTypeComboBox)


        self.verticalLayout_3.addLayout(self.horizontalLayout)

        self.verticalSpacer = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.verticalLayout_3.addItem(self.verticalSpacer)


        self.verticalLayout.addLayout(self.verticalLayout_3)

        self.dynamicLocationCheckBox = QCheckBox(self.groupBox)
        self.dynamicLocationCheckBox.setObjectName(u"dynamicLocationCheckBox")

        self.verticalLayout.addWidget(self.dynamicLocationCheckBox)


        self.gridLayout.addWidget(self.groupBox, 1, 0, 1, 1)

        QWidget.setTabOrder(self.measurementFunctionComboBox, self.measureName)
        QWidget.setTabOrder(self.measureName, self.locationManualRadioButton)
        QWidget.setTabOrder(self.locationManualRadioButton, self.locationFromProtocolRadioButton)
        QWidget.setTabOrder(self.locationFromProtocolRadioButton, self.locationFromSignalViewerRadioButton)
        QWidget.setTabOrder(self.locationFromSignalViewerRadioButton, self.locationFromLocatorRadioButton)
        QWidget.setTabOrder(self.locationFromLocatorRadioButton, self.locationTypeComboBox)
        QWidget.setTabOrder(self.locationTypeComboBox, self.dynamicLocationCheckBox)

        self.retranslateUi(BasicSignalMeasurementWidget)

        QMetaObject.connectSlotsByName(BasicSignalMeasurementWidget)
    # setupUi

    def retranslateUi(self, BasicSignalMeasurementWidget):
        BasicSignalMeasurementWidget.setWindowTitle(QCoreApplication.translate("BasicSignalMeasurementWidget", u"Form", None))
        self.label.setText(QCoreApplication.translate("BasicSignalMeasurementWidget", u"Measurement", None))
        self.label_2.setText(QCoreApplication.translate("BasicSignalMeasurementWidget", u"Name", None))
        self.groupBox.setTitle(QCoreApplication.translate("BasicSignalMeasurementWidget", u"Location", None))
        self.locationManualRadioButton.setText(QCoreApplication.translate("BasicSignalMeasurementWidget", u"Manual", None))
        self.locationFromProtocolRadioButton.setText(QCoreApplication.translate("BasicSignalMeasurementWidget", u"Protocol", None))
        self.locationFromSignalViewerRadioButton.setText(QCoreApplication.translate("BasicSignalMeasurementWidget", u"Signal Viewer", None))
        self.locationFromLocatorRadioButton.setText(QCoreApplication.translate("BasicSignalMeasurementWidget", u"Locator", None))
        self.label_3.setText(QCoreApplication.translate("BasicSignalMeasurementWidget", u"Type", None))
        self.dynamicLocationCheckBox.setText(QCoreApplication.translate("BasicSignalMeasurementWidget", u"Dynamic", None))
    # retranslateUi

