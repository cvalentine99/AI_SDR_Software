# Multi-SDR Spectrum Analyzer

A professional-grade spectrum analyzer application supporting multiple SDR hardware backends with a unified interface.

## Features

- **Multi-Hardware Support**
  - RTL-SDR (RTL2832U-based dongles)
  - Ettus USRP B200/B210/N200/N210/X300 series
  - Easy to extend for additional hardware

- **Advanced Processing**
  - Real-time FFT processing
  - Automatic peak detection
  - Frequency band classification
  - SNR calculation
  - Configurable windowing (Hann, Hamming, Blackman, Flat-top)

- **Visualization**
  - Real-time spectrum display
  - Waterfall display with customizable colormaps
  - Automatic detection logging
  - CSV export for data analysis

- **User-Friendly**
  - Band presets (FM, Wi-Fi, Cellular, GPS, etc.)
  - Auto-tuning capabilities
  - GPSDO support (USRP B210 with GPSDO)
  - Configurable sweep parameters

## Hardware Requirements

### RTL-SDR
- **Frequency Range**: 24 MHz - 1.766 GHz
- **Bandwidth**: 2.4 MHz
- **Cost**: ~$25-30
- **Best For**: Learning, FM/Air Band/ADS-B monitoring

### USRP B210
- **Frequency Range**: 70 MHz - 6 GHz
- **Bandwidth**: 56 MHz
- **Cost**: ~$1000
- **Best For**: Professional use, wideband monitoring, GPS applications

## Installation

### System Dependencies

#### Ubuntu/Debian
```bash
# For RTL-SDR support
sudo apt-get install rtl-sdr librtlsdr-dev

# For USRP support
sudo apt-get install uhd-host libuhd-dev python3-uhd

# Download UHD FPGA images (required for USRP)
sudo uhd_images_downloader
```

#### Fedora/RHEL
```bash
# For RTL-SDR
sudo dnf install rtl-sdr rtl-sdr-devel

# For USRP
sudo dnf install uhd uhd-devel python3-uhd
sudo uhd_images_downloader
```

### Python Dependencies

```bash
# Create virtual environment (recommended)
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

## Usage

### Basic Usage

```bash
python main.py
```

### Quick Start Guide

1. **Connect Hardware**
   - Plug in your RTL-SDR or USRP device
   - Verify detection:
     ```bash
     # RTL-SDR
     rtl_test

     # USRP
     uhd_usrp_probe
     ```

2. **Launch Application**
   ```bash
   python main.py
   ```

3. **Configure Hardware**
   - Select your SDR type from dropdown (RTL-SDR or USRP)
   - Click "Connect"
   - Adjust gain (typically 40-50 dB for RTL-SDR, 40-60 dB for USRP)

4. **Set Sweep Parameters**
   - Choose a band preset (e.g., "FM Broadcast")
   - Or set custom Start/Stop frequencies in MHz
   - Enable "Log to CSV" if you want to save detections

5. **Start Sweep**
   - Click "Start Sweep"
   - Watch the spectrum and waterfall displays
   - Detected signals appear in the log window

### Band Presets

The application includes presets for common bands:
- **FM Broadcast**: 88-108 MHz
- **Air Band**: 108-137 MHz
- **ADS-B**: 1087-1093 MHz (Aircraft tracking)
- **GPS L1**: 1574-1576 MHz
- **Wi-Fi 2.4 GHz**: 2400-2485 MHz
- **Wi-Fi 5 GHz**: 5150-5875 MHz
- And many more (see `bands.yaml`)

## Configuration

Edit `config.yaml` to customize:

```yaml
# Default hardware
default_backend: "UHD"  # or "RTL-SDR"

# Processing parameters
processing:
  window_type: "hann"
  peak_prominence: 10.0  # dB
  min_snr: 6.0          # dB

# Display settings
display:
  waterfall_colormap: "viridis"
  spectrum_line_color: "yellow"
```

Edit `bands.yaml` to add custom frequency bands:

```yaml
bands:
  "My Custom Band":
    min: 100000000  # 100 MHz
    max: 200000000  # 200 MHz
    description: "My description"
```

## Architecture

```
spectrum_analyzer/
├── hardware/           # Hardware abstraction layer
│   ├── base.py        # Abstract base class
│   ├── rtlsdr_backend.py
│   └── uhd_backend.py
├── processing/        # Signal processing
│   ├── spectrum.py    # FFT processing
│   ├── detector.py    # Peak detection
│   └── classifier.py  # Band classification
└── gui/              # User interface
    └── main_window.py
```

## Performance Tips

### RTL-SDR
- Use 2.4 MHz sample rate for stability
- Set gain to 40-50 dB for most applications
- Use "auto" gain for variable signal strengths
- Sweep time: ~300 steps for 24-1766 MHz

### USRP B210
- Can use up to 56 MHz bandwidth
- Use GPSDO for timing-critical applications
- Set gain to 40-60 dB depending on environment
- Sweep time: ~107 steps for 70 MHz-6 GHz (2.8x faster than RTL-SDR)

## CSV Output Format

```csv
Timestamp,Frequency_MHz,Power_dB,SNR_dB,Band
2025-11-15 12:34:56,98.5,−45.2,35.8,FM Broadcast
2025-11-15 12:34:57,1090.0,−38.1,42.5,ADS-B
```

## Troubleshooting

### RTL-SDR Not Detected
```bash
# Check if device is recognized
lsusb | grep Realtek

# Test device
rtl_test

# Check permissions (add user to plugdev group)
sudo usermod -a -G plugdev $USER
# Then logout and login
```

### USRP Not Detected
```bash
# Probe for USRP
uhd_usrp_probe

# Check USB connection (B210 requires USB 3.0 for best performance)
lsusb -t

# Update FPGA/firmware
sudo uhd_images_downloader
```

### Import Error: "No module named 'uhd'"
```bash
# Use system UHD package instead
sudo apt-get install python3-uhd

# Or ensure UHD is installed before pip install
pip install uhd
```

## Known Limitations

- RTL-SDR has gap from DC to 24 MHz (no HF reception without upconverter)
- RTL-SDR has gap from ~1100-1250 MHz on some devices
- USRP B210 requires USB 3.0 for 56 MHz bandwidth
- Sweeping is sequential (not true real-time across entire range)

## Legacy Files (Old Implementation)

The following files are from the previous GnuRadio-based implementation and are kept for reference:
- `before_band_jump.py`
- `final_version.py`
- `gnuradio_spec*.py`
- `gnuradio_lscpe_waterfall_without skipping_5g_wifi.py`

**Note**: These files have known bugs and are not recommended for use. Use the new `main.py` instead.

## Version History

### v1.0.0 (2025-11-15)
- Complete rewrite with hardware abstraction layer
- RTL-SDR support via pyrtlsdr
- USRP B210 support via UHD
- Real-time spectrum and waterfall
- Automatic peak detection and classification
- CSV logging
- Configurable via YAML files