#!/usr/bin/env python3
"""
Peak detection for signal identification
"""

import numpy as np
from scipy.signal import find_peaks
from typing import List, Tuple
from dataclasses import dataclass


@dataclass
class Peak:
    """Detected peak information"""
    frequency: float      # Hz
    power: float          # dB
    bandwidth: float      # Hz (estimated)
    snr: float           # dB
    index: int           # Array index


class PeakDetector:
    """Detects peaks (signals) in spectrum"""

    def __init__(self, prominence: float = 10.0, min_snr: float = 6.0):
        """
        Initialize peak detector.

        Args:
            prominence: Minimum peak prominence in dB
            min_snr: Minimum SNR in dB for detection
        """
        self.prominence = prominence
        self.min_snr = min_snr

    def find_peaks(self, freqs: np.ndarray, power_db: np.ndarray) -> List[Peak]:
        """
        Find peaks in spectrum.

        Args:
            freqs: Frequency array
            power_db: Power spectrum in dB

        Returns:
            List of Peak objects
        """
        # Estimate noise floor
        noise_floor = np.median(power_db)

        # Find peaks using scipy
        peak_indices, properties = find_peaks(
            power_db,
            prominence=self.prominence,
            height=noise_floor + self.min_snr
        )

        peaks = []
        for idx in peak_indices:
            freq = freqs[idx]
            power = power_db[idx]
            snr = power - noise_floor

            # Estimate bandwidth using -3dB points
            bandwidth = self._estimate_bandwidth(power_db, idx, power - 3.0)

            # Calculate actual bandwidth in Hz
            freq_step = freqs[1] - freqs[0] if len(freqs) > 1 else 1.0
            bandwidth_hz = bandwidth * freq_step

            peak = Peak(
                frequency=freq,
                power=power,
                bandwidth=bandwidth_hz,
                snr=snr,
                index=idx
            )
            peaks.append(peak)

        # Sort by power (strongest first)
        peaks.sort(key=lambda p: p.power, reverse=True)

        return peaks

    def _estimate_bandwidth(self, power_db: np.ndarray, peak_idx: int, threshold: float) -> float:
        """
        Estimate bandwidth in bins using -3dB method.

        Args:
            power_db: Power spectrum
            peak_idx: Index of peak
            threshold: Power threshold (typically peak - 3dB)

        Returns:
            Bandwidth in bins
        """
        # Find left edge
        left_idx = peak_idx
        while left_idx > 0 and power_db[left_idx] > threshold:
            left_idx -= 1

        # Find right edge
        right_idx = peak_idx
        while right_idx < len(power_db) - 1 and power_db[right_idx] > threshold:
            right_idx += 1

        return float(right_idx - left_idx)

    def filter_close_peaks(self, peaks: List[Peak], min_spacing_hz: float = 100e3) -> List[Peak]:
        """
        Filter out peaks that are too close together (keep strongest).

        Args:
            peaks: List of peaks
            min_spacing_hz: Minimum spacing between peaks in Hz

        Returns:
            Filtered list of peaks
        """
        if len(peaks) <= 1:
            return peaks

        # Sort by power (strongest first)
        sorted_peaks = sorted(peaks, key=lambda p: p.power, reverse=True)

        filtered = []
        for peak in sorted_peaks:
            # Check if this peak is far enough from already selected peaks
            too_close = False
            for selected in filtered:
                if abs(peak.frequency - selected.frequency) < min_spacing_hz:
                    too_close = True
                    break

            if not too_close:
                filtered.append(peak)

        # Sort by frequency
        filtered.sort(key=lambda p: p.frequency)

        return filtered
