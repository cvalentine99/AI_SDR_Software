#!/usr/bin/env python3
"""
Main GUI window for spectrum analyzer
"""

import sys
import time
import csv
import collections
from typing import Optional
import numpy as np
from PyQt5 import QtWidgets, QtCore, QtGui
import pyqtgraph as pg

from ..hardware.base import SDRBackend
from ..hardware.rtlsdr_backend import RTLSDRBackend
from ..hardware.uhd_backend import UHDBackend
from ..processing.spectrum import SpectrumProcessor
from ..processing.detector import PeakDetector
from ..processing.classifier import BandClassifier


class SpectrumAnalyzerGUI(QtWidgets.QMainWindow):
    """Main application window"""

    def __init__(self):
        super().__init__()

        # Backend and processing
        self.backend: Optional[SDRBackend] = None
        self.spectrum_processor = SpectrumProcessor(fft_size=2048)
        self.peak_detector = PeakDetector(prominence=10.0, min_snr=6.0)
        self.band_classifier = BandClassifier()

        # Sweep parameters
        self.start_freq = 88e6
        self.stop_freq = 108e6
        self.step_size = 2.4e6
        self.fft_size = 2048
        self.dwell_time = 0.1

        # Waterfall data
        self.waterfall_data = collections.deque(maxlen=400)

        # CSV logging
        self.csv_file = None
        self.csv_writer = None
        self.csv_enabled = False

        # Worker thread
        self.worker_thread = None

        # Initialize UI
        self.init_ui()

        # Set window properties
        self.setWindowTitle("Multi-SDR Spectrum Analyzer")
        self.resize(1400, 900)

    def init_ui(self):
        """Initialize user interface"""
        central = QtWidgets.QWidget()
        self.setCentralWidget(central)

        main_layout = QtWidgets.QVBoxLayout(central)

        # Menu bar
        self.create_menu_bar()

        # Hardware selection and status
        hw_layout = self.create_hardware_controls()
        main_layout.addLayout(hw_layout)

        # Sweep controls
        sweep_layout = self.create_sweep_controls()
        main_layout.addLayout(sweep_layout)

        # Spectrum display
        self.spectrum_plot = pg.PlotWidget(title="Spectrum")
        self.spectrum_plot.setLabel('left', 'Power', units='dB')
        self.spectrum_plot.setLabel('bottom', 'Frequency', units='Hz')
        self.spectrum_plot.showGrid(x=True, y=True)
        self.spectrum_curve = self.spectrum_plot.plot(pen=pg.mkPen('y', width=1))
        main_layout.addWidget(self.spectrum_plot, 2)

        # Waterfall display
        self.waterfall_view = pg.ImageView()
        self.waterfall_view.ui.roiBtn.hide()
        self.waterfall_view.ui.menuBtn.hide()
        self.waterfall_view.setColorMap(pg.colormap.get('viridis'))
        main_layout.addWidget(self.waterfall_view, 3)

        # Detection log
        self.log_text = QtWidgets.QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setMaximumHeight(150)
        main_layout.addWidget(self.log_text, 1)

        # Status bar
        self.status_label = QtWidgets.QLabel("Not connected")
        self.statusBar().addPermanentWidget(self.status_label)

    def create_menu_bar(self):
        """Create menu bar"""
        menubar = self.menuBar()

        # File menu
        file_menu = menubar.addMenu('File')

        export_action = QtWidgets.QAction('Export Waterfall...', self)
        export_action.triggered.connect(self.export_waterfall)
        file_menu.addAction(export_action)

        file_menu.addSeparator()

        exit_action = QtWidgets.QAction('Exit', self)
        exit_action.setShortcut('Ctrl+Q')
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        # Settings menu
        settings_menu = menubar.addMenu('Settings')

        bands_action = QtWidgets.QAction('Edit Bands...', self)
        bands_action.triggered.connect(self.edit_bands)
        settings_menu.addAction(bands_action)

    def create_hardware_controls(self) -> QtWidgets.QHBoxLayout:
        """Create hardware selection controls"""
        layout = QtWidgets.QHBoxLayout()

        # Hardware type selection
        layout.addWidget(QtWidgets.QLabel("SDR Hardware:"))

        self.hw_combo = QtWidgets.QComboBox()
        self.hw_combo.addItems(["RTL-SDR", "USRP (UHD)"])
        layout.addWidget(self.hw_combo)

        self.connect_btn = QtWidgets.QPushButton("Connect")
        self.connect_btn.clicked.connect(self.toggle_connection)
        layout.addWidget(self.connect_btn)

        layout.addSpacing(20)

        # Gain control
        layout.addWidget(QtWidgets.QLabel("Gain (dB):"))
        self.gain_spin = QtWidgets.QSpinBox()
        self.gain_spin.setRange(0, 76)
        self.gain_spin.setValue(40)
        self.gain_spin.valueChanged.connect(self.on_gain_changed)
        layout.addWidget(self.gain_spin)

        layout.addStretch()

        return layout

    def create_sweep_controls(self) -> QtWidgets.QHBoxLayout:
        """Create sweep parameter controls"""
        layout = QtWidgets.QHBoxLayout()

        # Band preset selector
        layout.addWidget(QtWidgets.QLabel("Band:"))
        self.band_combo = QtWidgets.QComboBox()
        self.band_combo.addItem("Custom")
        for band_name in sorted(self.band_classifier.get_all_bands().keys()):
            self.band_combo.addItem(band_name)
        self.band_combo.currentTextChanged.connect(self.on_band_selected)
        layout.addWidget(self.band_combo)

        layout.addSpacing(10)

        # Start frequency
        layout.addWidget(QtWidgets.QLabel("Start (MHz):"))
        self.start_freq_spin = QtWidgets.QDoubleSpinBox()
        self.start_freq_spin.setRange(0.1, 6000)
        self.start_freq_spin.setValue(88)
        self.start_freq_spin.setDecimals(3)
        layout.addWidget(self.start_freq_spin)

        # Stop frequency
        layout.addWidget(QtWidgets.QLabel("Stop (MHz):"))
        self.stop_freq_spin = QtWidgets.QDoubleSpinBox()
        self.stop_freq_spin.setRange(0.1, 6000)
        self.stop_freq_spin.setValue(108)
        self.stop_freq_spin.setDecimals(3)
        layout.addWidget(self.stop_freq_spin)

        layout.addSpacing(20)

        # CSV logging
        self.csv_checkbox = QtWidgets.QCheckBox("Log to CSV")
        self.csv_checkbox.stateChanged.connect(self.on_csv_toggled)
        layout.addWidget(self.csv_checkbox)

        layout.addSpacing(20)

        # Start/Stop button
        self.sweep_btn = QtWidgets.QPushButton("Start Sweep")
        self.sweep_btn.clicked.connect(self.toggle_sweep)
        self.sweep_btn.setEnabled(False)
        layout.addWidget(self.sweep_btn)

        layout.addStretch()

        return layout

    def toggle_connection(self):
        """Connect or disconnect from SDR"""
        if self.backend and self.backend.device:
            # Disconnect
            self.disconnect_sdr()
        else:
            # Connect
            self.connect_sdr()

    def connect_sdr(self):
        """Connect to selected SDR hardware"""
        hw_type = self.hw_combo.currentText()

        try:
            if hw_type == "RTL-SDR":
                self.backend = RTLSDRBackend()
            elif hw_type == "USRP (UHD)":
                self.backend = UHDBackend()
            else:
                QtWidgets.QMessageBox.critical(self, "Error", "Unknown hardware type")
                return

            # Connect signals
            self.backend.data_ready.connect(self.on_data_ready)
            self.backend.error_occurred.connect(self.on_error)
            self.backend.status_update.connect(self.on_status)

            # Initialize hardware
            if self.backend.initialize():
                # Set initial gain
                self.backend.set_gain(self.gain_spin.value())

                # Update UI
                self.connect_btn.setText("Disconnect")
                self.sweep_btn.setEnabled(True)
                self.hw_combo.setEnabled(False)

                caps = self.backend.get_capabilities()
                self.status_label.setText(f"Connected: {caps.name}")

                # Update gain range
                self.gain_spin.setRange(int(caps.gain_range[0]), int(caps.gain_range[1]))

            else:
                self.backend = None
                QtWidgets.QMessageBox.critical(self, "Error", "Failed to initialize SDR")

        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "Error", f"Connection failed: {e}")
            self.backend = None

    def disconnect_sdr(self):
        """Disconnect from SDR"""
        if self.backend:
            if self.backend.is_running:
                self.stop_sweep()

            self.backend.close()
            self.backend = None

        self.connect_btn.setText("Connect")
        self.sweep_btn.setEnabled(False)
        self.hw_combo.setEnabled(True)
        self.status_label.setText("Not connected")

    def toggle_sweep(self):
        """Start or stop sweep"""
        if self.backend and self.backend.is_running:
            self.stop_sweep()
        else:
            self.start_sweep()

    def start_sweep(self):
        """Start frequency sweep"""
        if not self.backend:
            return

        # Get parameters
        self.start_freq = self.start_freq_spin.value() * 1e6
        self.stop_freq = self.stop_freq_spin.value() * 1e6

        # Determine step size based on hardware capabilities
        caps = self.backend.get_capabilities()
        self.step_size = caps.max_bandwidth

        # Create worker thread
        self.worker_thread = QtCore.QThread()
        self.backend.moveToThread(self.worker_thread)

        # Start sweep in thread
        self.worker_thread.started.connect(
            lambda: self.backend.start_sweep(
                self.start_freq,
                self.stop_freq,
                self.step_size,
                self.fft_size,
                self.dwell_time
            )
        )

        self.worker_thread.start()

        # Update UI
        self.sweep_btn.setText("Stop Sweep")
        self.start_freq_spin.setEnabled(False)
        self.stop_freq_spin.setEnabled(False)
        self.band_combo.setEnabled(False)

    def stop_sweep(self):
        """Stop frequency sweep"""
        if self.backend:
            self.backend.stop_sweep()

        if self.worker_thread:
            self.worker_thread.quit()
            self.worker_thread.wait()
            self.worker_thread = None

        # Update UI
        self.sweep_btn.setText("Start Sweep")
        self.start_freq_spin.setEnabled(True)
        self.stop_freq_spin.setEnabled(True)
        self.band_combo.setEnabled(True)

    @QtCore.pyqtSlot(np.ndarray, float, float)
    def on_data_ready(self, iq_data: np.ndarray, center_freq: float, timestamp: float):
        """Handle new IQ data from backend"""
        # Get sample rate from backend
        sample_rate = self.backend._sample_rate if self.backend else 2.4e6

        # Compute spectrum
        freqs, power_db = self.spectrum_processor.compute_spectrum(
            iq_data, center_freq, sample_rate
        )

        # Update spectrum plot
        self.spectrum_curve.setData(freqs, power_db)

        # Update waterfall
        self.waterfall_data.append(power_db)
        if len(self.waterfall_data) > 0:
            waterfall_array = np.array(self.waterfall_data)
            self.waterfall_view.setImage(waterfall_array, autoLevels=False,
                                        levels=(-80, -20))

        # Detect peaks
        peaks = self.peak_detector.find_peaks(freqs, power_db)

        # Log detections
        for peak in peaks[:10]:  # Top 10 peaks
            band = self.band_classifier.classify(peak.frequency)
            if band != "Unknown":
                log_entry = (f"{time.strftime('%H:%M:%S')} - "
                           f"{peak.frequency/1e6:.3f} MHz - "
                           f"{peak.power:.1f} dB - "
                           f"{band} (SNR: {peak.snr:.1f} dB)")

                self.log_text.append(log_entry)

                # CSV logging
                if self.csv_enabled and self.csv_writer:
                    self.csv_writer.writerow([
                        time.strftime("%Y-%m-%d %H:%M:%S"),
                        peak.frequency / 1e6,
                        peak.power,
                        peak.snr,
                        band
                    ])
                    self.csv_file.flush()

    @QtCore.pyqtSlot(str)
    def on_error(self, message: str):
        """Handle error from backend"""
        self.log_text.append(f"ERROR: {message}")

    @QtCore.pyqtSlot(str)
    def on_status(self, message: str):
        """Handle status update from backend"""
        self.status_label.setText(message)

    def on_gain_changed(self, value: int):
        """Handle gain change"""
        if self.backend:
            self.backend.set_gain(value)

    def on_band_selected(self, band_name: str):
        """Handle band preset selection"""
        if band_name == "Custom":
            return

        band_range = self.band_classifier.get_band_range(band_name)
        if band_range:
            self.start_freq_spin.setValue(band_range[0] / 1e6)
            self.stop_freq_spin.setValue(band_range[1] / 1e6)

    def on_csv_toggled(self, state: int):
        """Toggle CSV logging"""
        if state == QtCore.Qt.Checked:
            filename = f"detections_{time.strftime('%Y%m%d_%H%M%S')}.csv"
            self.csv_file = open(filename, 'w', newline='')
            self.csv_writer = csv.writer(self.csv_file)
            self.csv_writer.writerow(["Timestamp", "Frequency_MHz", "Power_dB", "SNR_dB", "Band"])
            self.csv_enabled = True
            self.log_text.append(f"CSV logging started: {filename}")
        else:
            if self.csv_file:
                self.csv_file.close()
                self.csv_file = None
                self.csv_writer = None
            self.csv_enabled = False
            self.log_text.append("CSV logging stopped")

    def export_waterfall(self):
        """Export waterfall as image"""
        filename, _ = QtWidgets.QFileDialog.getSaveFileName(
            self, "Export Waterfall", "", "PNG Image (*.png);;All Files (*)"
        )
        if filename:
            exporter = pg.exporters.ImageExporter(self.waterfall_view.getView())
            exporter.export(filename)

    def edit_bands(self):
        """Open band editor dialog"""
        QtWidgets.QMessageBox.information(
            self, "Band Editor", "Band editor not yet implemented"
        )

    def closeEvent(self, event):
        """Handle window close"""
        if self.backend and self.backend.is_running:
            self.stop_sweep()

        if self.backend:
            self.disconnect_sdr()

        if self.csv_file:
            self.csv_file.close()

        event.accept()
