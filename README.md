# Olympus TG-5 Camera Tool

Python application for communicating with Olympus TG-5 camera and updating A-GPS data.

## Background

The original Olympus OI.Track and OI.Share Android apps worked with the TG-5 camera, but the A-GPS server (`agps.ibonthenet.com`) is no longer available. This tool provides an alternative solution using publicly available MediaTek A-GPS data.

## Features

- Camera connection testing (WiFi and USB Storage)
- Camera information retrieval
- A-GPS data update from alternative sources
- **Two update methods:**
  - **USB Storage** (recommended, tested and working!)
  - WiFi (original OI.Track method)
- UTC time synchronization
- Compatible with Olympus TG-5's GPS assist system
- **Confirmed:** GPS lock time improved from 30-60s to 5-15s
- **Live view streaming** - Real-time video preview from camera

## Network Setup

The camera operates as a WiFi Access Point at `192.168.0.10`. Since you need internet access to download A-GPS data:

**Option 1: Two WiFi Adapters**
- WiFi adapter 1: Connect to internet
- WiFi adapter 2: Connect to camera AP

**Option 2: USB Tethering**
- Connect phone via USB for internet
- Use WiFi to connect to camera

**Option 3: Sequential Operation**
1. Download A-GPS data while connected to internet
2. Disconnect from internet
3. Connect to camera WiFi
4. Run update (uses cached data)

## Installation

Install dependencies:

```bash
pip install -r requirements.txt
```

Make scripts executable:

```bash
chmod +x olympus_tg5_tool.py agps_downloader.py olympus_liveview.py test_agps_server.py
```

## Usage

### Method 1: USB Storage (Recommended - TESTED & WORKING!)

**Advantages:**
- Simple: Just plug in USB cable
- Fast: Direct filesystem access
- Reliable: No network configuration needed
- **Needs confirmation**

```bash
# Test USB connection
./olympus_tg5_tool.py usb-test

# Update A-GPS via USB
./olympus_tg5_tool.py agps-update-usb
```

**Requirements:**
- USB cable
- Camera set to **Storage** mode (Setup > USB > Storage)

**How it works on Linux:**
- Camera mounts as `/media/$USER/TG5/`
- Tool copies `AGPSDATA.BIN` to root directory
- Camera reads file on next GPS use

### Method 2: WiFi (Original Method)

**Test Camera Connection**

```bash
./olympus_tg5_tool.py test
```

**Get Camera Information**

```bash
./olympus_tg5_tool.py info
```

**Update A-GPS Data**

```bash
./olympus_tg5_tool.py agps-update
```

Options:
- `--source mtk` - Use MediaTek 7-day EPO data (default)
- `--source mtk_30d` - Use MediaTek 30-day EPO data
- `--force` - Force re-download of A-GPS data
- `--expiration-days 7` - Set expiration days (default: 7)
- `--list-sources` - List available A-GPS data sources

**Get A-GPS Status**

```bash
./olympus_tg5_tool.py agps-info
```

### Live View Streaming (WiFi)

Display real-time video preview from camera:

```bash
./olympus_liveview.py
```

**Requirements:**
- Camera connected via WiFi
- Camera must be in recording mode (script switches automatically)
- OpenCV and numpy installed (`pip install opencv-python numpy`)
- Flask required for the optional web server mode (`pip install flask`)

**How it works:**
1. Switches camera to recording mode
2. Starts RTP/UDP stream on port 5555
3. Receives Motion JPEG frames
4. Displays live view in OpenCV window

**Controls:**
- Press `q` to quit and stop streaming

**Options:**
```bash
./olympus_liveview.py --camera-ip 192.168.0.10 --port 5555
./olympus_liveview.py --no-display  # Headless mode (no OpenCV GUI available)
./olympus_liveview.py --quality high  # lvqty=0800x0600 (default)
./olympus_liveview.py --quality medium  # lvqty=0640x0480
./olympus_liveview.py --quality low  # lvqty=0320x0240
./olympus_liveview.py --mode recview --recview-interval 0.5  # Poll high-res JPEGs
./olympus_liveview.py --mode web --web-host 0.0.0.0 --web-port 8080  # Flask MJPEG server
```
If OpenCV is built without GUI/backends (common on servers), the script automatically falls back to headless mode and logs frame reception; use `--no-display` to skip the GUI initialization attempts.
When running on Wayland you may see Qt plugin warnings from OpenCV; the script defaults `QT_QPA_PLATFORM=xcb` so the window appears via XWayland—override that env var before launching if you prefer a different Qt backend.
Use `--lvqty` to pass a custom resolution string (e.g., `--lvqty 0640x0480`) if your camera advertises additional live view sizes; the script simply forwards that value to `switch_cammode.cgi?mode=rec&lvqty=...`.
- `--mode rtp` (default) uses the RTP/UDP stream for real-time preview (fast but limited resolution on TG-5).
- `--mode recview` repeatedly fetches `exec_takemisc.cgi?com=getrecview` JPEGs for higher quality at a lower frame rate; adjust `--recview-interval` to trade cadence vs. bandwidth.
- `--mode web` launches a Flask server that serves the live MJPEG stream at `/stream.mjpg` (and a simple HTML page at `/`) so any browser on your LAN can watch without OpenCV GUIs. The page exposes zoom buttons (Wide / Stop / Tele), a one-tap shutter button, click-to-focus (tap anywhere on the image to send `assignafframe`), plus grouped mode toggles (iAUTO/P/A/S/M/MOV, microscope shortcuts such as Bug/FocusBKT/Macro Zoom, common SCN presets, underwater/fish, etc.) that proxy `exec_takemisc.cgi?com=ctrlzoom&move=...`, `set_camprop.cgi?propname=takemode`, and other `set_camprop.cgi?propname=...` calls to the camera. Some presets rely on inferred sub-mode identifiers (e.g., `supermacrosub=depthcombine`); if a button fails, edit `PHOTO_MODE_GROUPS` in `olympus_liveview.py` to match your camera's command list.

## How It Works

### Camera Communication (OPC Protocol)

The camera uses HTTP-based API at `http://192.168.0.10`:

**A-GPS Endpoints:**
- `GET /get_agpsinfo.cgi` - Query A-GPS status
- `POST /send_agpsassistdata.cgi` - Upload A-GPS binary data
- `GET /set_utctimediff.cgi?utctime=...&diff=...` - Sync UTC time
- `GET /update_agpsassistdata.cgi?expiration-date=YYYYMMDD` - Set expiration

**Other Endpoints:**
- `GET /get_caminfo.cgi` - Camera information
- `GET /check_gpsrecording.cgi` - Check if GPS is recording
- `GET /switch_cammode.cgi` - Switch camera mode
- `GET /exec_pwoff.cgi` - Power off camera

### A-GPS Data Sources

Since the original Olympus server is down, we use MediaTek's public EPO (Extended Prediction Orbit) data:

- **MTK EPO (7-day)**: `https://wepodownload.mediatek.com/EPO_GR_3_1.DAT`
- **MTK EPO (30-day)**: `https://wepodownload.mediatek.com/EPO_GPS_3_1.DAT`

The TG-5 uses MediaTek GPS chips (chip IDs: `00020000`, `00030000`), so this data should be compatible.

### Update Process

1. Download A-GPS data from MediaTek servers (requires internet)
2. Connect to camera WiFi AP
3. Check camera is not recording GPS
4. Upload binary A-GPS data
5. Synchronize UTC time
6. Set expiration date

## Module Overview

- `olympus_camera.py` - WiFi/HTTP camera communication (OPC protocol)
- `olympus_usb_storage.py` - USB Storage mode handler (WORKING!)
- `olympus_liveview.py` - Live view streaming with RTP/UDP receiver
- `agps_downloader.py` - A-GPS data downloader with caching
- `olympus_tg5_tool.py` - Main CLI application
- `test_agps_server.py` - Test original server status

## Troubleshooting

**Cannot connect to camera:**
- Ensure camera is powered on
- Enable WiFi on camera (check camera menu)
- Connect computer to camera's WiFi network
- Verify camera IP: `ping 192.168.0.10`

**A-GPS download fails:**
- Check internet connection
- MediaTek servers may be temporarily down
- Try again later or use cached data

**Update fails during upload:**
- Ensure GPS recording is stopped on camera
- Check WiFi connection stability
- Try again

## Camera WiFi Setup

1. Turn on camera
2. Navigate to: Setup Menu > Wi-Fi Settings
3. Enable Wi-Fi
4. Camera creates AP (usually named "OLYMPUS-TG5-...")
5. Connect computer to camera's WiFi network
6. Run tool

## Testing Status

### Completed ✓
- [x] **USB Storage method** - WORKING on TG-5!
- [x] A-GPS data download (48,384 bytes from MediaTek)
- [x] Camera connection via USB Storage
- [x] A-GPS upload successful (AGPSDATA.BIN → camera root)
- [x] **GPS improvement VERIFIED:**
  - Before: 30-60 seconds
  - After: 5-15 seconds
  - **Result: 4-6x faster GPS lock!**
- [x] MediaTek EPO format **CONFIRMED COMPATIBLE**
- [x] Camera filesystem explored and documented

### Not Working
- ~~MTP/PTP method~~ - Camera uses read-only gphoto2 protocol (removed from tool)

### Not Yet Tested
- WiFi method (camera WiFi not enabled during testing)
- Time synchronization via WiFi API
- A-GPS expiration updates via WiFi API

## Known Limitations

### USB Storage Method
- Requires camera in **Storage mode** (not MTP/Auto)
- Must physically connect USB cable
- Internet needed to download A-GPS data first

### WiFi Method
- Requires dual WiFi adapters or sequential operation
- Camera must be within WiFi range
- Cannot update while GPS recording active
- Camera WiFi drains battery

## Future Enhancements

Potential features to add:
- Image download functionality
- GPS log retrieval
- Live view streaming
- Firmware update checking
- Camera settings backup/restore

## References

- Original apps: OI.Track and OI.Share (decompiled for protocol analysis)
- Original A-GPS server: `https://agps.ibonthenet.com` (offline)
- Alternative data: MediaTek EPO servers
