"""
Spectrum Analyzer - Multi-SDR Support
Supports RTL-SDR and USRP B210
"""

__version__ = "1.0.0"
__author__ = "AI SDR Software"

from .hardware.base import SDRBackend, SDRCapabilities
from .hardware.rtlsdr_backend import RTLSDRBackend
from .hardware.uhd_backend import UHDBackend

__all__ = [
    'SDRBackend',
    'SDRCapabilities',
    'RTLSDRBackend',
    'UHDBackend'
]
