#!/usr/bin/env python3
"""
Abstract base class for SDR hardware backends.
All SDR implementations must inherit from SDRBackend.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional, List, Tuple
import numpy as np
from PyQt5 import QtCore


@dataclass
class SDRCapabilities:
    """SDR device capabilities"""
    name: str
    min_freq: float          # Hz
    max_freq: float          # Hz
    min_sample_rate: float   # Hz
    max_sample_rate: float   # Hz
    max_bandwidth: float     # Hz
    gain_range: Tuple[float, float]  # (min, max) in dB
    has_gpsdo: bool = False
    dual_channel: bool = False
    bit_depth: int = 8


class SDRBackend(QtCore.QObject, ABC):
    """
    Abstract base class for all SDR backends.

    Signals:
        data_ready: Emitted when IQ samples are ready (iq_data, center_freq, timestamp)
        error_occurred: Emitted when an error occurs (error_message)
        status_update: Emitted for status messages (message)
    """

    # Qt Signals for thread-safe communication
    data_ready = QtCore.pyqtSignal(np.ndarray, float, float)  # (iq_data, center_freq, timestamp)
    error_occurred = QtCore.pyqtSignal(str)
    status_update = QtCore.pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self._device = None
        self._running = False
        self._center_freq = 100e6
        self._sample_rate = 2.4e6
        self._gain = 20

    @abstractmethod
    def get_capabilities(self) -> SDRCapabilities:
        """Return the capabilities of this SDR device"""
        pass

    @abstractmethod
    def initialize(self) -> bool:
        """
        Initialize the SDR device.

        Returns:
            True if initialization successful, False otherwise
        """
        pass

    @abstractmethod
    def close(self):
        """Close and cleanup the SDR device"""
        pass

    @abstractmethod
    def set_frequency(self, freq: float) -> bool:
        """
        Tune to specified frequency.

        Args:
            freq: Center frequency in Hz

        Returns:
            True if successful
        """
        pass

    @abstractmethod
    def set_sample_rate(self, rate: float) -> bool:
        """
        Set sample rate.

        Args:
            rate: Sample rate in Hz

        Returns:
            True if successful
        """
        pass

    @abstractmethod
    def set_gain(self, gain: float) -> bool:
        """
        Set RF gain.

        Args:
            gain: Gain in dB

        Returns:
            True if successful
        """
        pass

    @abstractmethod
    def capture_samples(self, num_samples: int) -> Optional[np.ndarray]:
        """
        Capture IQ samples.

        Args:
            num_samples: Number of complex samples to capture

        Returns:
            Complex numpy array of IQ samples, or None on error
        """
        pass

    def start_sweep(self, start_freq: float, stop_freq: float,
                    step_size: float, fft_size: int = 2048,
                    dwell_time: float = 0.1):
        """
        Start frequency sweeping.

        Args:
            start_freq: Start frequency in Hz
            stop_freq: Stop frequency in Hz
            step_size: Frequency step size in Hz
            fft_size: Number of samples per step
            dwell_time: Time to dwell at each frequency in seconds
        """
        self._running = True
        current_freq = start_freq

        while self._running:
            if current_freq > stop_freq:
                current_freq = start_freq

            # Tune to frequency
            if not self.set_frequency(current_freq):
                self.error_occurred.emit(f"Failed to tune to {current_freq/1e6:.2f} MHz")
                continue

            # Wait for tuner to settle
            QtCore.QThread.msleep(int(dwell_time * 1000))

            # Capture samples
            iq_data = self.capture_samples(fft_size)

            if iq_data is not None and len(iq_data) >= fft_size:
                import time
                self.data_ready.emit(iq_data[:fft_size], current_freq, time.time())

            current_freq += step_size

    def stop_sweep(self):
        """Stop frequency sweeping"""
        self._running = False

    @property
    def is_running(self) -> bool:
        """Check if device is currently sweeping"""
        return self._running

    @property
    def device(self):
        """Get the underlying device object"""
        return self._device
