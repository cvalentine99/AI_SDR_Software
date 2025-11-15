#!/usr/bin/env python3
"""
Frequency band classification
"""

from typing import Optional, Dict, Tuple, List
import yaml
import os


class BandClassifier:
    """Classifies frequencies into known bands"""

    def __init__(self, bands_file: Optional[str] = None):
        """
        Initialize band classifier.

        Args:
            bands_file: Path to YAML file with band definitions
        """
        self.bands = {}

        if bands_file and os.path.exists(bands_file):
            self.load_bands_from_file(bands_file)
        else:
            self.load_default_bands()

    def load_default_bands(self):
        """Load default frequency band definitions"""
        self.bands = {
            "AM Broadcast": (530e3, 1700e3),
            "Shortwave": (3e6, 30e6),
            "FM Broadcast": (88e6, 108e6),
            "Air Band": (108e6, 137e6),
            "VHF Marine": (156e6, 162e6),
            "Weather Radio": (162.4e6, 162.55e6),
            "FRS/GMRS": (462e6, 467e6),
            "PMR446": (446e6, 446.2e6),
            "GSM 850 Uplink": (824e6, 849e6),
            "GSM 850 Downlink": (869e6, 894e6),
            "GSM 900 Uplink": (880e6, 915e6),
            "GSM 900 Downlink": (925e6, 960e6),
            "ADS-B": (1087e6, 1093e6),
            "GPS L1": (1574e6, 1576e6),
            "GPS L2": (1227e6, 1228e6),
            "GLONASS L1": (1598e6, 1606e6),
            "Iridium": (1616e6, 1626.5e6),
            "GSM 1800 Uplink": (1710e6, 1785e6),
            "GSM 1800 Downlink": (1805e6, 1880e6),
            "3G UMTS Uplink": (1920e6, 1980e6),
            "3G UMTS Downlink": (2110e6, 2170e6),
            "4G LTE Band 700": (699e6, 803e6),
            "4G LTE Band 1900": (1850e6, 1995e6),
            "4G LTE Band 2100": (2110e6, 2200e6),
            "Wi-Fi 2.4 GHz": (2400e6, 2485e6),
            "Bluetooth": (2400e6, 2485e6),
            "ISM 2.4 GHz": (2400e6, 2500e6),
            "5G NR n78": (3300e6, 3800e6),
            "Wi-Fi 5 GHz": (5150e6, 5875e6),
            "5G NR n77": (3300e6, 4200e6),
            "5G NR n79": (4400e6, 5000e6),
        }

    def load_bands_from_file(self, filepath: str):
        """
        Load band definitions from YAML file.

        Expected format:
        bands:
          "Band Name":
            min: 88000000
            max: 108000000
        """
        try:
            with open(filepath, 'r') as f:
                data = yaml.safe_load(f)
                if 'bands' in data:
                    self.bands = {}
                    for name, info in data['bands'].items():
                        self.bands[name] = (info['min'], info['max'])
        except Exception as e:
            print(f"Error loading bands file: {e}")
            self.load_default_bands()

    def classify(self, frequency: float) -> str:
        """
        Classify a frequency.

        Args:
            frequency: Frequency in Hz

        Returns:
            Band name or "Unknown"
        """
        for band_name, (min_freq, max_freq) in self.bands.items():
            if min_freq <= frequency <= max_freq:
                return band_name
        return "Unknown"

    def classify_multiple(self, frequencies: List[float]) -> List[str]:
        """
        Classify multiple frequencies.

        Args:
            frequencies: List of frequencies in Hz

        Returns:
            List of band names
        """
        return [self.classify(f) for f in frequencies]

    def get_band_range(self, band_name: str) -> Optional[Tuple[float, float]]:
        """
        Get frequency range for a band.

        Args:
            band_name: Name of the band

        Returns:
            Tuple of (min_freq, max_freq) or None if not found
        """
        return self.bands.get(band_name)

    def get_all_bands(self) -> Dict[str, Tuple[float, float]]:
        """Get all band definitions"""
        return self.bands.copy()

    def get_bands_in_range(self, min_freq: float, max_freq: float) -> List[str]:
        """
        Get all bands that overlap with a frequency range.

        Args:
            min_freq: Minimum frequency in Hz
            max_freq: Maximum frequency in Hz

        Returns:
            List of band names
        """
        overlapping = []
        for band_name, (band_min, band_max) in self.bands.items():
            # Check for overlap
            if not (band_max < min_freq or band_min > max_freq):
                overlapping.append(band_name)
        return overlapping

    def save_bands_to_file(self, filepath: str):
        """
        Save current band definitions to YAML file.

        Args:
            filepath: Path to save YAML file
        """
        data = {
            'bands': {
                name: {'min': int(min_f), 'max': int(max_f)}
                for name, (min_f, max_f) in self.bands.items()
            }
        }

        with open(filepath, 'w') as f:
            yaml.dump(data, f, default_flow_style=False)
