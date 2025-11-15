#!/usr/bin/env python3
"""
UHD backend implementation for Ettus USRP devices.

Supports USRP B200, B210, N200, N210, X300, etc.
Optimized for B210 with GPSDO support.
"""

import numpy as np
from typing import Optional
from .base import SDRBackend, SDRCapabilities


class UHDBackend(SDRBackend):
    """USRP/UHD implementation"""

    def __init__(self, device_addr: str = "", channel: int = 0):
        super().__init__()
        self.device_addr = device_addr  # Empty string = auto-detect
        self.channel = channel
        self._device = None
        self._streamer = None
        self._has_gpsdo = False

    def get_capabilities(self) -> SDRCapabilities:
        """USRP B210 capabilities (adjusts based on actual device)"""
        return SDRCapabilities(
            name="USRP B210",
            min_freq=70e6,           # 70 MHz (50 MHz with modifications)
            max_freq=6e9,            # 6 GHz
            min_sample_rate=200e3,   # 200 kHz
            max_sample_rate=61.44e6, # 61.44 MHz (can go to 56 MHz sustainably)
            max_bandwidth=56e6,      # 56 MHz usable bandwidth
            gain_range=(0, 76),      # RX gain range
            has_gpsdo=self._has_gpsdo,
            dual_channel=True,       # B210 has 2 RX channels
            bit_depth=12
        )

    def initialize(self) -> bool:
        """Initialize USRP device"""
        try:
            import uhd

            # Create USRP object
            self._device = uhd.usrp.MultiUSRP(self.device_addr)

            # Get device info
            device_info = self._device.get_mboard_name()
            self.status_update.emit(f"USRP initialized: {device_info}")

            # Check for GPSDO
            try:
                sensors = self._device.get_mboard_sensor_names(0)
                self._has_gpsdo = 'gps_locked' in sensors

                if self._has_gpsdo:
                    # Use GPSDO as clock/time reference
                    self._device.set_clock_source("gpsdo")
                    self._device.set_time_source("gpsdo")
                    self.status_update.emit("GPSDO detected and configured")

                    # Check GPS lock status
                    gps_locked = self._device.get_mboard_sensor("gps_locked", 0)
                    if gps_locked.to_bool():
                        self.status_update.emit("GPS locked ✓")
                    else:
                        self.status_update.emit("GPS not locked (acquiring...)")
            except:
                self._has_gpsdo = False
                self.status_update.emit("No GPSDO detected, using internal clock")

            # Set default parameters
            self._device.set_rx_rate(2.4e6, self.channel)
            self._device.set_rx_gain(40, self.channel)
            self._device.set_rx_antenna("RX2", self.channel)
            self._device.set_rx_bandwidth(2.4e6, self.channel)

            # Create RX streamer
            stream_args = uhd.usrp.StreamArgs("fc32", "sc16")
            stream_args.channels = [self.channel]
            self._streamer = self._device.get_rx_stream(stream_args)

            return True

        except ImportError:
            self.error_occurred.emit(
                "UHD library not installed. Install with: pip install uhd\n"
                "Or via system package manager: sudo apt-get install python3-uhd"
            )
            return False
        except Exception as e:
            self.error_occurred.emit(f"Failed to initialize USRP: {e}")
            return False

    def close(self):
        """Close USRP device"""
        if self._device:
            try:
                self.status_update.emit("USRP closed")
            except Exception as e:
                self.error_occurred.emit(f"Error closing USRP: {e}")
            finally:
                self._device = None
                self._streamer = None

    def set_frequency(self, freq: float) -> bool:
        """Set center frequency with tune request"""
        if not self._device:
            return False

        try:
            import uhd

            caps = self.get_capabilities()
            if freq < caps.min_freq or freq > caps.max_freq:
                self.error_occurred.emit(
                    f"Frequency {freq/1e6:.2f} MHz out of range "
                    f"({caps.min_freq/1e6:.0f}-{caps.max_freq/1e6:.0f} MHz)"
                )
                return False

            # Use tune request for optimal LO/DSP settings
            tune_req = uhd.types.TuneRequest(freq)
            tune_result = self._device.set_rx_freq(tune_req, self.channel)

            self._center_freq = tune_result.actual_rf_freq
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

            actual_rate = self._device.set_rx_rate(rate, self.channel)
            self._sample_rate = actual_rate

            # Update bandwidth to match
            self._device.set_rx_bandwidth(actual_rate, self.channel)

            if abs(actual_rate - rate) > 1:
                self.status_update.emit(
                    f"Requested {rate/1e6:.2f} MHz, got {actual_rate/1e6:.2f} MHz"
                )

            return True

        except Exception as e:
            self.error_occurred.emit(f"Failed to set sample rate: {e}")
            return False

    def set_gain(self, gain: float) -> bool:
        """Set RX gain"""
        if not self._device:
            return False

        try:
            caps = self.get_capabilities()
            gain = max(caps.gain_range[0], min(gain, caps.gain_range[1]))

            self._device.set_rx_gain(gain, self.channel)
            self._gain = gain

            actual_gain = self._device.get_rx_gain(self.channel)
            self.status_update.emit(f"USRP gain: {actual_gain:.1f} dB")

            return True

        except Exception as e:
            self.error_occurred.emit(f"Failed to set gain: {e}")
            return False

    def capture_samples(self, num_samples: int) -> Optional[np.ndarray]:
        """Capture IQ samples from USRP"""
        if not self._device or not self._streamer:
            return None

        try:
            import uhd

            # Allocate buffer
            recv_buffer = np.zeros(num_samples, dtype=np.complex64)
            metadata = uhd.types.RXMetadata()

            # Issue stream command
            stream_cmd = uhd.types.StreamCMD(uhd.types.StreamMode.num_done)
            stream_cmd.num_samps = num_samples
            stream_cmd.stream_now = True
            self._streamer.issue_stream_cmd(stream_cmd)

            # Receive samples
            samples_received = 0
            timeout = 1.0  # 1 second timeout

            while samples_received < num_samples:
                samps = self._streamer.recv(recv_buffer[samples_received:], metadata, timeout)

                if metadata.error_code != uhd.types.RXMetadataErrorCode.none:
                    if metadata.error_code == uhd.types.RXMetadataErrorCode.timeout:
                        self.error_occurred.emit("RX timeout - check device connection")
                    else:
                        self.error_occurred.emit(f"RX error: {metadata.strerror()}")
                    return None

                samples_received += samps

            return recv_buffer

        except Exception as e:
            self.error_occurred.emit(f"Failed to capture samples: {e}")
            return None

    def get_gps_info(self) -> Optional[dict]:
        """Get GPS information if GPSDO is available"""
        if not self._has_gpsdo or not self._device:
            return None

        try:
            gps_info = {}
            gps_info['locked'] = self._device.get_mboard_sensor("gps_locked", 0).to_bool()

            if gps_info['locked']:
                gps_info['time'] = self._device.get_mboard_sensor("gps_time", 0).value
                gps_info['gpgga'] = self._device.get_mboard_sensor("gps_gpgga", 0).value
                gps_info['gprmc'] = self._device.get_mboard_sensor("gps_gprmc", 0).value

            return gps_info

        except Exception as e:
            self.error_occurred.emit(f"Failed to get GPS info: {e}")
            return None

    def get_device_info(self) -> str:
        """Get device information string"""
        if not self._device:
            return "USRP not initialized"

        try:
            mboard = self._device.get_mboard_name()
            serial = self._device.get_mboard_serial(0)
            return f"{mboard} (Serial: {serial})"
        except:
            return "USRP"
