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
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QGridLayout,
    QGroupBox, QHBoxLayout, QLabel, QRadioButton,
    QSizePolicy, QSpacerItem, QVBoxLayout, QWidget)

from gui.widgets.small_widgets import LineEdit

class Ui_BasicSignalMeasurementWidget(object):
    def setupUi(self, BasicSignalMeasurementWidget):
        if not BasicSignalMeasurementWidget.objectName():
            BasicSignalMeasurementWidget.setObjectName(u"BasicSignalMeasurementWidget")
        BasicSignalMeasurementWidget.resize(400, 300)
        self.gridLayout_2 = QGridLayout(BasicSignalMeasurementWidget)
        self.gridLayout_2.setObjectName(u"gridLayout_2")
        self.verticalLayout_4 = QVBoxLayout()
        self.verticalLayout_4.setObjectName(u"verticalLayout_4")
        self.label = QLabel(BasicSignalMeasurementWidget)
        self.label.setObjectName(u"label")

        self.verticalLayout_4.addWidget(self.label)

        self.basicMeasureComboBox = QComboBox(BasicSignalMeasurementWidget)
        self.basicMeasureComboBox.setObjectName(u"basicMeasureComboBox")
        sizePolicy = QSizePolicy(QSizePolicy.Policy.MinimumExpanding, QSizePolicy.Policy.Fixed)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.basicMeasureComboBox.sizePolicy().hasHeightForWidth())
        self.basicMeasureComboBox.setSizePolicy(sizePolicy)

        self.verticalLayout_4.addWidget(self.basicMeasureComboBox)


        self.gridLayout_2.addLayout(self.verticalLayout_4, 0, 0, 1, 1)

        self.verticalLayout_5 = QVBoxLayout()
        self.verticalLayout_5.setObjectName(u"verticalLayout_5")
        self.label_2 = QLabel(BasicSignalMeasurementWidget)
        self.label_2.setObjectName(u"label_2")

        self.verticalLayout_5.addWidget(self.label_2)

        self.measureName = LineEdit(BasicSignalMeasurementWidget)
        self.measureName.setObjectName(u"measureName")
        sizePolicy.setHeightForWidth(self.measureName.sizePolicy().hasHeightForWidth())
        self.measureName.setSizePolicy(sizePolicy)

        self.verticalLayout_5.addWidget(self.measureName)


        self.gridLayout_2.addLayout(self.verticalLayout_5, 0, 1, 1, 1)

        self.groupBox = QGroupBox(BasicSignalMeasurementWidget)
        self.groupBox.setObjectName(u"groupBox")
        self.gridLayout = QGridLayout(self.groupBox)
        self.gridLayout.setObjectName(u"gridLayout")
        self.verticalLayout_2 = QVBoxLayout()
        self.verticalLayout_2.setObjectName(u"verticalLayout_2")
        self.verticalLayout = QVBoxLayout()
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.locationFromSignalViewerRadioButton = QRadioButton(self.groupBox)
        self.locationFromSignalViewerRadioButton.setObjectName(u"locationFromSignalViewerRadioButton")

        self.verticalLayout.addWidget(self.locationFromSignalViewerRadioButton)

        self.locationFromProtocolRadioButton = QRadioButton(self.groupBox)
        self.locationFromProtocolRadioButton.setObjectName(u"locationFromProtocolRadioButton")

        self.verticalLayout.addWidget(self.locationFromProtocolRadioButton)

        self.locationFromLocatorRadioButton = QRadioButton(self.groupBox)
        self.locationFromLocatorRadioButton.setObjectName(u"locationFromLocatorRadioButton")

        self.verticalLayout.addWidget(self.locationFromLocatorRadioButton)


        self.verticalLayout_2.addLayout(self.verticalLayout)

        self.dynamicLocationCheckBox = QCheckBox(self.groupBox)
        self.dynamicLocationCheckBox.setObjectName(u"dynamicLocationCheckBox")

        self.verticalLayout_2.addWidget(self.dynamicLocationCheckBox)


        self.gridLayout.addLayout(self.verticalLayout_2, 0, 0, 1, 1)

        self.verticalLayout_3 = QVBoxLayout()
        self.verticalLayout_3.setObjectName(u"verticalLayout_3")
        self.horizontalLayout = QHBoxLayout()
        self.horizontalLayout.setObjectName(u"horizontalLayout")
        self.label_3 = QLabel(self.groupBox)
        self.label_3.setObjectName(u"label_3")

        self.horizontalLayout.addWidget(self.label_3)

        self.locationTypeComboBox = QComboBox(self.groupBox)
        self.locationTypeComboBox.setObjectName(u"locationTypeComboBox")
        sizePolicy.setHeightForWidth(self.locationTypeComboBox.sizePolicy().hasHeightForWidth())
        self.locationTypeComboBox.setSizePolicy(sizePolicy)

        self.horizontalLayout.addWidget(self.locationTypeComboBox)


        self.verticalLayout_3.addLayout(self.horizontalLayout)

        self.verticalSpacer = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.verticalLayout_3.addItem(self.verticalSpacer)


        self.gridLayout.addLayout(self.verticalLayout_3, 0, 1, 1, 1)


        self.gridLayout_2.addWidget(self.groupBox, 1, 0, 1, 2)


        self.retranslateUi(BasicSignalMeasurementWidget)

        QMetaObject.connectSlotsByName(BasicSignalMeasurementWidget)
    # setupUi

    def retranslateUi(self, BasicSignalMeasurementWidget):
        BasicSignalMeasurementWidget.setWindowTitle(QCoreApplication.translate("BasicSignalMeasurementWidget", u"Form", None))
        self.label.setText(QCoreApplication.translate("BasicSignalMeasurementWidget", u"Measure", None))
        self.label_2.setText(QCoreApplication.translate("BasicSignalMeasurementWidget", u"Name", None))
        self.groupBox.setTitle(QCoreApplication.translate("BasicSignalMeasurementWidget", u"Location", None))
        self.locationFromSignalViewerRadioButton.setText(QCoreApplication.translate("BasicSignalMeasurementWidget", u"From Signal Viewer", None))
        self.locationFromProtocolRadioButton.setText(QCoreApplication.translate("BasicSignalMeasurementWidget", u"From Protocol", None))
        self.locationFromLocatorRadioButton.setText(QCoreApplication.translate("BasicSignalMeasurementWidget", u"From Locator", None))
        self.dynamicLocationCheckBox.setText(QCoreApplication.translate("BasicSignalMeasurementWidget", u"Dynamic", None))
        self.label_3.setText(QCoreApplication.translate("BasicSignalMeasurementWidget", u"Type", None))
    # retranslateUi

