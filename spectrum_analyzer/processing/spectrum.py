#!/usr/bin/env python3
"""
FFT and spectrum processing
"""

import numpy as np
from typing import Tuple, Optional


class SpectrumProcessor:
    """Handles FFT computation and spectrum analysis"""

    def __init__(self, fft_size: int = 2048, window_type: str = 'hann'):
        """
        Initialize spectrum processor.

        Args:
            fft_size: FFT size (power of 2)
            window_type: Window function ('hann', 'hamming', 'blackman', 'flat_top')
        """
        self.fft_size = fft_size
        self.window_type = window_type
        self._window = self._create_window(window_type, fft_size)

    def _create_window(self, window_type: str, size: int) -> np.ndarray:
        """Create window function"""
        if window_type == 'hann':
            return np.hanning(size)
        elif window_type == 'hamming':
            return np.hamming(size)
        elif window_type == 'blackman':
            return np.blackman(size)
        elif window_type == 'flat_top':
            return self._flat_top_window(size)
        else:
            return np.ones(size)  # Rectangular window

    def _flat_top_window(self, size: int) -> np.ndarray:
        """
        Flat-top window for accurate amplitude measurement.
        Good for measuring signal strength.
        """
        a0, a1, a2, a3, a4 = 0.21557895, 0.41663158, 0.277263158, 0.083578947, 0.006947368
        n = np.arange(size)
        w = (a0 - a1 * np.cos(2 * np.pi * n / size) +
             a2 * np.cos(4 * np.pi * n / size) -
             a3 * np.cos(6 * np.pi * n / size) +
             a4 * np.cos(8 * np.pi * n / size))
        return w

    def compute_spectrum(self, iq_samples: np.ndarray,
                        center_freq: float,
                        sample_rate: float) -> Tuple[np.ndarray, np.ndarray]:
        """
        Compute power spectrum from IQ samples.

        Args:
            iq_samples: Complex IQ samples
            center_freq: Center frequency in Hz
            sample_rate: Sample rate in Hz

        Returns:
            Tuple of (frequencies, power_db)
        """
        # Ensure we have enough samples
        if len(iq_samples) < self.fft_size:
            # Zero-pad if needed
            padded = np.zeros(self.fft_size, dtype=np.complex64)
            padded[:len(iq_samples)] = iq_samples
            iq_samples = padded
        else:
            # Take first fft_size samples
            iq_samples = iq_samples[:self.fft_size]

        # Apply window
        windowed = iq_samples * self._window

        # Compute FFT
        fft_result = np.fft.fftshift(np.fft.fft(windowed, n=self.fft_size))

        # Convert to power in dB
        power_linear = np.abs(fft_result) ** 2
        power_db = 10 * np.log10(power_linear + 1e-20)  # Avoid log(0)

        # Generate frequency axis
        freqs = np.fft.fftshift(np.fft.fftfreq(self.fft_size, 1.0 / sample_rate)) + center_freq

        return freqs, power_db

    def compute_spectrum_average(self, iq_samples: np.ndarray,
                                center_freq: float,
                                sample_rate: float,
                                num_averages: int = 10) -> Tuple[np.ndarray, np.ndarray]:
        """
        Compute averaged spectrum for noise reduction.

        Args:
            iq_samples: Complex IQ samples (should be at least fft_size * num_averages)
            center_freq: Center frequency in Hz
            sample_rate: Sample rate in Hz
            num_averages: Number of FFTs to average

        Returns:
            Tuple of (frequencies, averaged_power_db)
        """
        samples_per_fft = self.fft_size
        total_needed = samples_per_fft * num_averages

        if len(iq_samples) < total_needed:
            # Reduce number of averages if not enough samples
            num_averages = max(1, len(iq_samples) // samples_per_fft)

        power_sum = np.zeros(self.fft_size)

        for i in range(num_averages):
            start_idx = i * samples_per_fft
            end_idx = start_idx + samples_per_fft
            segment = iq_samples[start_idx:end_idx]

            # Apply window and FFT
            windowed = segment * self._window
            fft_result = np.fft.fftshift(np.fft.fft(windowed, n=self.fft_size))
            power_linear = np.abs(fft_result) ** 2

            power_sum += power_linear

        # Average and convert to dB
        power_avg = power_sum / num_averages
        power_db = 10 * np.log10(power_avg + 1e-20)

        # Generate frequency axis
        freqs = np.fft.fftshift(np.fft.fftfreq(self.fft_size, 1.0 / sample_rate)) + center_freq

        return freqs, power_db

    def estimate_noise_floor(self, power_db: np.ndarray) -> float:
        """
        Estimate noise floor using median.

        Args:
            power_db: Power spectrum in dB

        Returns:
            Estimated noise floor in dB
        """
        return float(np.median(power_db))

    def calculate_snr(self, power_db: np.ndarray, signal_idx: int) -> float:
        """
        Calculate SNR for a signal.

        Args:
            power_db: Power spectrum in dB
            signal_idx: Index of signal peak

        Returns:
            SNR in dB
        """
        noise_floor = self.estimate_noise_floor(power_db)
        signal_power = power_db[signal_idx]
        return signal_power - noise_floor
