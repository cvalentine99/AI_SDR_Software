#!/usr/bin/env python3
"""
Multi-SDR Spectrum Analyzer
Supports RTL-SDR and USRP (UHD) devices

Usage:
    python main.py

Author: AI SDR Software
"""

import sys
from PyQt5 import QtWidgets
from spectrum_analyzer.gui.main_window import SpectrumAnalyzerGUI


def main():
    """Main entry point"""
    app = QtWidgets.QApplication(sys.argv)

    # Set application metadata
    app.setApplicationName("Multi-SDR Spectrum Analyzer")
    app.setOrganizationName("AI SDR Software")
    app.setApplicationVersion("1.0.0")

    # Create and show main window
    window = SpectrumAnalyzerGUI()
    window.show()

    # Run event loop
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
