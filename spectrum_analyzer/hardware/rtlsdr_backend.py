#!/usr/bin/env python3
"""
RTL-SDR backend implementation using pyrtlsdr library.

Supports RTL2832U-based USB dongles (RTL-SDR, NooElec, etc.)
"""

import numpy as np
from typing import Optional
from .base import SDRBackend, SDRCapabilities


class RTLSDRBackend(SDRBackend):
    """RTL-SDR implementation"""

    def __init__(self, device_index: int = 0):
        super().__init__()
        self.device_index = device_index
        self._device = None

    def get_capabilities(self) -> SDRCapabilities:
        """RTL-SDR capabilities"""
        return SDRCapabilities(
            name="RTL-SDR",
            min_freq=24e6,           # 24 MHz
            max_freq=1766e6,         # 1.766 GHz
            min_sample_rate=225e3,   # 225 kHz
            max_sample_rate=2.4e6,   # 2.4 MHz (stable rate)
            max_bandwidth=2.4e6,     # 2.4 MHz
            gain_range=(0, 49.6),    # Depends on tuner, typical R820T
            has_gpsdo=False,
            dual_channel=False,
            bit_depth=8
        )

    def initialize(self) -> bool:
        """Initialize RTL-SDR device"""
        try:
            from rtlsdr import RtlSdr

            self._device = RtlSdr(device_index=self.device_index)

            # Set default parameters
            self._device.sample_rate = 2.4e6  # Hz
            self._device.center_freq = 100e6   # Hz
            self._device.gain = 'auto'         # Start with auto gain

            self.status_update.emit(f"RTL-SDR initialized: {self._device.get_device_serial_addresses()[self.device_index]}")
            return True

        except ImportError:
            self.error_occurred.emit("pyrtlsdr library not installed. Install with: pip install pyrtlsdr")
            return False
        except Exception as e:
            self.error_occurred.emit(f"Failed to initialize RTL-SDR: {e}")
            return False

    def close(self):
        """Close RTL-SDR device"""
        if self._device:
            try:
                self._device.close()
                self.status_update.emit("RTL-SDR closed")
            except Exception as e:
                self.error_occurred.emit(f"Error closing RTL-SDR: {e}")
            finally:
                self._device = None

    def set_frequency(self, freq: float) -> bool:
        """Set center frequency"""
        if not self._device:
            return False

        try:
            caps = self.get_capabilities()
            if freq < caps.min_freq or freq > caps.max_freq:
                self.error_occurred.emit(
                    f"Frequency {freq/1e6:.2f} MHz out of range "
                    f"({caps.min_freq/1e6:.0f}-{caps.max_freq/1e6:.0f} MHz)"
                )
                return False

            self._device.center_freq = freq
            self._center_freq = freq
            return True

        except Exception as e:
            self.error_occurred.emit(f"Failed to set frequency: {e}")
            return False

    def set_sample_rate(self, rate: float) -> bool:
        """Set sample rate"""
        if not self._device:
            return False

        try:
            caps = self.get_capabilities()
            if rate < caps.min_sample_rate or rate > caps.max_sample_rate:
                self.error_occurred.emit(
                    f"Sample rate {rate/1e6:.2f} MHz out of range "
                    f"({caps.min_sample_rate/1e6:.3f}-{caps.max_sample_rate/1e6:.1f} MHz)"
                )
                return False

            self._device.sample_rate = rate
            self._sample_rate = rate
            return True

        except Exception as e:
            self.error_occurred.emit(f"Failed to set sample rate: {e}")
            return False

    def set_gain(self, gain: float) -> bool:
        """Set RF gain"""
        if not self._device:
            return False

        try:
            if gain < 0:
                # Auto gain
                self._device.gain = 'auto'
                self.status_update.emit("RTL-SDR gain: auto")
            else:
                caps = self.get_capabilities()
                gain = max(caps.gain_range[0], min(gain, caps.gain_range[1]))
                self._device.gain = gain
                self._gain = gain
                self.status_update.emit(f"RTL-SDR gain: {gain:.1f} dB")

            return True

        except Exception as e:
            self.error_occurred.emit(f"Failed to set gain: {e}")
            return False

    def capture_samples(self, num_samples: int) -> Optional[np.ndarray]:
        """Capture IQ samples from RTL-SDR"""
        if not self._device:
            return None

        try:
            # RTL-SDR returns complex samples directly
            samples = self._device.read_samples(num_samples)
            return samples

        except Exception as e:
            self.error_occurred.emit(f"Failed to capture samples: {e}")
            return None

    def get_device_info(self) -> str:
        """Get device information string"""
        if not self._device:
            return "RTL-SDR not initialized"

        try:
            serial = self._device.get_device_serial_addresses()[self.device_index]
            return f"RTL-SDR (Serial: {serial})"
        except:
            return f"RTL-SDR (Index: {self.device_index})"
