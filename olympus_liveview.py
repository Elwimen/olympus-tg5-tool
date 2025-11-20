#!/usr/bin/env python3
"""
Olympus TG-5 Live View Streaming

Receives and displays live view stream from Olympus TG-5 camera.
The camera streams Motion JPEG over RTP/UDP protocol.
"""

import os
import socket
import struct
import threading
import time
from dataclasses import dataclass
from typing import Optional
import numpy as np

# Force a sane default Qt backend when OpenCV is built with Qt HighGUI plugins
os.environ.setdefault("QT_QPA_PLATFORM", "xcb")
import cv2


@dataclass
class RTPHeader:
    """RTP packet header"""
    version: int
    padding: bool
    extension: bool
    csrc_count: int
    marker: bool
    payload_type: int
    sequence: int
    timestamp: int
    ssrc: int
    battery_level: Optional[int] = None


class RTPReceiver:
    """
    RTP stream receiver for camera live view

    The TG-5 streams Motion JPEG over RTP/UDP.
    Each JPEG frame is sent in multiple RTP packets.
    """

    def __init__(self, port: int = 5555, buffer_size: int = 65536):
        self.port = port
        self.buffer_size = buffer_size
        self.socket: Optional[socket.socket] = None
        self.running = False
        self.frame_buffer = bytearray()
        self.latest_frame: Optional[bytes] = None
        self.latest_battery: Optional[int] = None
        self.frame_lock = threading.Lock()

    def parse_rtp_header(self, data: bytes) -> tuple[RTPHeader, bytes]:
        """Parse RTP header from packet"""
        if len(data) < 12:
            raise ValueError("Packet too short for RTP header")

        byte0, byte1 = struct.unpack('!BB', data[0:2])

        version = (byte0 >> 6) & 0x03
        padding = bool((byte0 >> 5) & 0x01)
        extension = bool((byte0 >> 4) & 0x01)
        csrc_count = byte0 & 0x0F

        marker = bool((byte1 >> 7) & 0x01)
        payload_type = byte1 & 0x7F

        sequence, timestamp, ssrc = struct.unpack('!HII', data[2:12])

        header_size = 12 + (csrc_count * 4)
        cursor = header_size
        battery_level = None

        if extension:
            if len(data) < cursor + 4:
                raise ValueError("Packet too short for RTP extension header")
            ext_type, ext_length = struct.unpack('!HH', data[cursor:cursor + 4])
            cursor += 4
            ext_bytes = ext_length * 4
            if len(data) < cursor + ext_bytes:
                raise ValueError("Packet too short for RTP extension payload")

            # Parse extension data
            if ext_type == 1 and ext_bytes >= 228:
                # Type 1 is a packed metadata block (228 bytes)
                # TG-5 uses this format to pack all metadata in one extension
                # Battery level is at offset 51 (byte 3 of the word at offset 48)
                if cursor + 51 <= len(data):
                    battery_level = data[cursor + 51]
                    if battery_level > 100:
                        battery_level = None
            elif ext_type == 7 and ext_bytes >= 4:
                # Standalone battery extension (alternative format)
                battery_level = struct.unpack('<I', data[cursor:cursor + 4])[0]

            cursor += ext_bytes

        # Update header with battery info
        header = RTPHeader(
            version=version,
            padding=padding,
            extension=extension,
            csrc_count=csrc_count,
            marker=marker,
            payload_type=payload_type,
            sequence=sequence,
            timestamp=timestamp,
            ssrc=ssrc,
            battery_level=battery_level
        )

        payload = data[cursor:]

        if padding:
            pad_len = data[-1]
            if pad_len > len(payload):
                raise ValueError("Invalid RTP padding length")
            payload = payload[:-pad_len]

        return header, payload

    def start(self):
        """Start receiving RTP stream"""
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.socket.bind(('0.0.0.0', self.port))
        self.socket.settimeout(1.0)
        self.running = True

        print(f"RTP receiver listening on UDP port {self.port}")

    def stop(self):
        """Stop receiving stream"""
        self.running = False
        if self.socket:
            self.socket.close()
            self.socket = None

    def receive_packets(self):
        """Receive and process RTP packets"""
        while self.running:
            try:
                data, addr = self.socket.recvfrom(self.buffer_size)

                try:
                    header, payload = self.parse_rtp_header(data)

                    # Update battery level if present
                    if header.battery_level is not None:
                        with self.frame_lock:
                            self.latest_battery = header.battery_level

                    # Accumulate JPEG data
                    self.frame_buffer.extend(payload)

                    # Marker bit indicates end of frame
                    if header.marker:
                        with self.frame_lock:
                            self.latest_frame = bytes(self.frame_buffer)
                        self.frame_buffer.clear()

                except ValueError as e:
                    print(f"RTP parse error: {e}")

            except socket.timeout:
                continue
            except Exception as e:
                if self.running:
                    print(f"Receive error: {e}")

    def get_frame(self, clear: bool = True) -> Optional[bytes]:
        """Get latest received frame"""
        with self.frame_lock:
            frame = self.latest_frame
            if clear:
                self.latest_frame = None
        return frame

    def get_battery_level(self) -> Optional[int]:
        """Get latest battery level"""
        with self.frame_lock:
            return self.latest_battery


QUALITY_PRESETS = {
    "low": "0320x0240",
    "medium": "0640x0480",
    "high": "0800x0600",
}

PHOTO_MODE_GROUPS = [
    {
        "title": "Exposure",
        "modes": [
            {"slug": "auto", "label": "iAUTO", "takemode": "iAuto"},
            {"slug": "p", "label": "P", "takemode": "P"},
            {"slug": "a", "label": "A", "takemode": "A"},
            {"slug": "s", "label": "S", "takemode": "S"},
            {"slug": "m", "label": "M", "takemode": "M"},
            {"slug": "movie", "label": "MOV", "takemode": "movie"},
        ],
    },
    {
        "title": "Microscope / Macro",
        "modes": [
            {"slug": "macro-microscope", "label": "Microscope", "takemode": "supermacro", "camprops": {"supermacrosub": "microscope"}},
            {"slug": "macro-bug", "label": "Bug (Depth)", "takemode": "supermacro", "camprops": {"supermacrosub": "depthcombine"}},
            {"slug": "macro-focusbkt", "label": "Focus BKT", "takemode": "supermacro", "camprops": {"supermacrosub": "focusbracket"}},
            {"slug": "macro-zoom", "label": "Macro Zoom", "takemode": "supermacro", "camprops": {"supermacrosub": "macrozoom"}},
        ],
    },
    {
        "title": "Scene",
        "modes": [
            {"slug": "scene-generic", "label": "SCN (General)", "takemode": "Scene"},
            {"slug": "scene-portrait", "label": "Portrait", "takemode": "Scene", "camprops": {"SceneSub": "Portrait"}},
            {"slug": "scene-landscape", "label": "Landscape", "takemode": "Scene", "camprops": {"SceneSub": "Landscape"}},
            {"slug": "scene-night", "label": "Night Live", "takemode": "Scene", "camprops": {"SceneSub": "NightLiveComposit"}},
            {"slug": "scene-hdr", "label": "HDR", "takemode": "Scene", "camprops": {"SceneSub": "HDR"}},
        ],
    },
    {
        "title": "Underwater",
        "modes": [
            {"slug": "uw-standard", "label": "Underwater", "takemode": "Underwater"},
            {"slug": "uw-microscope", "label": "Underwater Microscope", "takemode": "Underwater", "camprops": {"SceneSub": "UnderwaterMicroscope"}},
            {"slug": "uw-fish", "label": "Fish", "takemode": "Fish"},
        ],
    },
]

PHOTO_MODE_LOOKUP = {
    mode["slug"]: mode
    for group in PHOTO_MODE_GROUPS
    for mode in group["modes"]
}


class OlympusLiveView:
    """
    Olympus TG-5 Live View Manager

    Handles starting/stopping live view and displaying frames
    """

    def __init__(
        self,
        camera_ip: str = "192.168.0.10",
        port: int = 5555,
        display: bool = True,
        lvqty: Optional[str] = None,
        mode: str = "rtp",
        recview_interval: float = 0.3,
        web_host: str = "127.0.0.1",
        web_port: int = 5000,
    ):
        self.camera_ip = camera_ip
        self.base_url = f"http://{camera_ip}"
        self.port = port
        self.receiver = RTPReceiver(port)
        self.running = False
        self.display = display
        self.window_initialized = False
        self.window_name = 'Olympus TG-5 Live View'
        self._last_headless_log = 0.0
        self._headless_log_interval = 2.0
        self.lvqty = lvqty
        self._last_resolution: Optional[tuple[int, int]] = None
        self._last_resolution_ts = 0.0
        self.mode = mode
        self.recview_interval = recview_interval
        self.web_host = web_host
        self.web_port = web_port

    def _send_command(self, endpoint: str, verbose: bool = False) -> bool:
        """Send command to camera"""
        import requests

        url = f"{self.base_url}/{endpoint}"
        try:
            response = requests.get(url, timeout=5)
            if verbose or response.status_code != 200:
                print(f"Command: {endpoint} -> HTTP {response.status_code}")
                if response.text and len(response.text) < 500:
                    print(f"Response: {response.text}")
            return response.status_code == 200
        except Exception as e:
            print(f"Command error ({endpoint}): {e}")
            return False

    def switch_to_rec_mode(self) -> bool:
        """Switch camera to recording mode"""
        if self.lvqty:
            print(f"Switching camera to recording mode (lvqty={self.lvqty})...")
            endpoint = f"switch_cammode.cgi?mode=rec&lvqty={self.lvqty}"
        else:
            print("Switching camera to recording mode...")
            endpoint = "switch_cammode.cgi?mode=rec"
        return self._send_command(endpoint)

    def set_photo_mode(self, mode: str) -> bool:
        """Set camera take mode via set_camprop"""
        return self._set_camprop("takemode", mode)

    def _set_camprop(self, propname: str, value: str) -> bool:
        """Set camera property via set_camprop CGI"""
        import requests

        url = f"{self.base_url}/set_camprop.cgi?com=set&propname={propname}"
        payload = f'<?xml version="1.0"?><set><value>{value}</value></set>'
        headers = {'Content-Type': 'application/xml'}
        try:
            response = requests.post(url, data=payload.encode('utf-8'), headers=headers, timeout=5)
            return response.status_code == 200
        except Exception as exc:
            print(f"camprop error ({propname}): {exc}")
            return False

    def apply_mode_slug(self, slug: str) -> tuple[bool, str]:
        """Apply takemode preset identified by slug"""
        config = PHOTO_MODE_LOOKUP.get(slug)
        if not config:
            return False, "Unknown mode"

        label = config.get("label", slug)
        takemode = config.get("takemode")
        if takemode:
            if not self.set_photo_mode(takemode):
                return False, f"Failed to set mode {label}"

        for prop, value in config.get("camprops", {}).items():
            if not self._set_camprop(prop, value):
                return False, f"Failed to set {prop} for {label}"

        return True, f"Mode set to {label}"

    def _format_focus_point(self, x_ratio: float, y_ratio: float) -> Optional[str]:
        """Convert normalized click coordinates to camera AF point format"""
        try:
            x_ratio = min(max(x_ratio, 0.0), 1.0)
            y_ratio = min(max(y_ratio, 0.0), 1.0)
        except TypeError:
            return None
        x_val = int(round(x_ratio * 1023))
        y_val = int(round(y_ratio * 1023))
        return f"{x_val:04d}x{y_val:04d}"

    def _trigger_shutter(self) -> bool:
        """Fire shutter during live view using takemotion endpoint"""
        # During recording/live view mode, use takemotion instead of exec_shutter
        if not self._send_command("exec_takemotion.cgi?com=starttake", verbose=True):
            return False

        return True

    def start_liveview(self) -> bool:
        """Start live view streaming from camera"""
        print(f"Starting live view on port {self.port}...")
        endpoint = f"exec_takemisc.cgi?com=startliveview&port={self.port}"
        return self._send_command(endpoint)

    def stop_liveview(self) -> bool:
        """Stop live view streaming"""
        print("Stopping live view...")
        return self._send_command("exec_takemisc.cgi?com=stopliveview")

    def run(self):
        """Run live view display"""
        if self.mode == "recview":
            self._run_recview()
        elif self.mode == "web":
            self._run_web()
        else:
            self._run_rtp()

    def _run_rtp(self):
        """Run RTP streaming live view"""
        # Switch to recording mode
        if not self.switch_to_rec_mode():
            print("Failed to switch to recording mode")
            return

        time.sleep(1)

        # Start RTP receiver
        self.receiver.start()

        # Start receiver thread
        receiver_thread = threading.Thread(target=self.receiver.receive_packets)
        receiver_thread.daemon = True
        receiver_thread.start()

        # Start live view on camera
        if not self.start_liveview():
            print("Failed to start live view")
            self.receiver.stop()
            return

        print("\nLive view active. Press 'q' to quit.\n")

        self._init_window()

        self.running = True
        frame_count = 0

        try:
            while self.running:
                frame_data = self.receiver.get_frame()

                if frame_data:
                    try:
                        # Decode JPEG frame
                        np_arr = np.frombuffer(frame_data, np.uint8)
                        frame = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)

                        if frame is not None:
                            frame_count += 1

                            # Log resolution changes
                            self._log_resolution(frame)

                            if self.display and self.window_initialized:
                                # Add frame counter overlay
                                cv2.putText(
                                    frame,
                                    f"Frame: {frame_count}",
                                    (10, 30),
                                    cv2.FONT_HERSHEY_SIMPLEX,
                                    1,
                                    (0, 255, 0),
                                    2
                                )

                                cv2.imshow(self.window_name, frame)
                            elif not self.display:
                                self._log_headless_frame(frame_count)

                    except Exception as e:
                        print(f"Frame decode error: {e}")

                # Check for quit key
                if self.display and self.window_initialized:
                    key = cv2.waitKey(1) & 0xFF
                    if key == ord('q'):
                        break

        except KeyboardInterrupt:
            print("\nInterrupted by user")

        finally:
            print("\nCleaning up...")
            self.running = False
            self.stop_liveview()
            self.receiver.stop()
            if self.window_initialized:
                cv2.destroyAllWindows()
            receiver_thread.join(timeout=2)
            print("Live view stopped")

    def _init_window(self):
        """Initialize OpenCV window when GUI is available"""
        if not self.display:
            print("Running in headless mode (no GUI).")
            return

        if self.window_initialized:
            return

        try:
            cv2.namedWindow(self.window_name, cv2.WINDOW_NORMAL)
            self.window_initialized = True
        except cv2.error as exc:
            print("OpenCV GUI functions unavailable:", exc)
            print("Falling back to headless mode. Re-run with --no-display to hide this message.")
            self.display = False

    def _log_headless_frame(self, frame_count: int):
        """Periodically log frame reception when no GUI is available"""
        now = time.time()
        if now - self._last_headless_log >= self._headless_log_interval:
            self._last_headless_log = now
            print(f"Received frame {frame_count}")

    def _log_resolution(self, frame: np.ndarray):
        """Log effective frame resolution when it changes"""
        height, width = frame.shape[:2]
        resolution = (width, height)
        if resolution != self._last_resolution:
            self._last_resolution = resolution
            self._last_resolution_ts = time.time()
            print(f"Live view resolution: {width}x{height}")

    def _run_recview(self):
        """Poll getrecview CGI for higher-quality still frames"""
        # Switch to recording mode
        if not self.switch_to_rec_mode():
            print("Failed to switch to recording mode")
            return

        self._init_window()
        self.running = True

        print("\nRecview polling active. Press 'q' to quit.\n")

        import requests

        try:
            while self.running:
                try:
                    response = requests.get(
                        f"{self.base_url}/exec_takemisc.cgi?com=getrecview",
                        timeout=5
                    )
                    if response.status_code != 200:
                        print(f"recview error: HTTP {response.status_code}")
                        time.sleep(self.recview_interval)
                        continue

                    frame = cv2.imdecode(
                        np.frombuffer(response.content, np.uint8),
                        cv2.IMREAD_COLOR
                    )

                    if frame is None:
                        print("recview decode error")
                        time.sleep(self.recview_interval)
                        continue

                    self._log_resolution(frame)

                    if self.display and self.window_initialized:
                        cv2.putText(
                            frame,
                            "Recview",
                            (10, 30),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            1,
                            (0, 255, 255),
                            2
                        )
                        cv2.imshow(self.window_name, frame)
                    else:
                        self._log_headless_frame(0)

                except Exception as exc:
                    print(f"recview request failed: {exc}")

                # Handle quit key when GUI is available
                if self.display and self.window_initialized:
                    key = cv2.waitKey(1) & 0xFF
                    if key == ord('q'):
                        break

                time.sleep(self.recview_interval)

        except KeyboardInterrupt:
            print("\nInterrupted by user")

        finally:
            self.running = False
            if self.window_initialized:
                cv2.destroyAllWindows()
            print("Recview mode stopped")

    def _run_web(self):
        """Serve MJPEG stream over HTTP using Flask"""
        try:
            from flask import Flask, Response, jsonify, render_template_string, request
        except ImportError:
            print("Flask is not installed. Please run `pip install flask` to use --mode web.")
            return

        if not self.switch_to_rec_mode():
            print("Failed to switch to recording mode")
            return

        self.receiver.start()
        receiver_thread = threading.Thread(target=self.receiver.receive_packets, daemon=True)
        receiver_thread.start()

        if not self.start_liveview():
            print("Failed to start live view")
            self.receiver.stop()
            return

        self.running = True

        app = Flask(__name__)
        mode_groups = PHOTO_MODE_GROUPS

        @app.route("/api/battery")
        def api_battery():
            battery = self.receiver.get_battery_level()
            if battery is not None:
                return jsonify({"battery_level": battery})
            return jsonify({"battery_level": None})

        @app.route("/")
        def index():
            return render_template_string(
                """
                <!DOCTYPE html>
                <html>
                <head>
                    <meta charset="utf-8">
                    <title>Olympus TG-5 Live View</title>
                    <style>
                        body { background: #111; color: #eee; font-family: sans-serif; text-align: center; margin: 0; padding: 2rem; }
                        .preview { display: inline-block; position: relative; }
                        .preview img { max-width: 90vw; height: auto; border: 2px solid #444; cursor: crosshair; }
                        .focus-indicator { position: absolute; border: 2px solid #f1c40f; border-radius: 50%; width: 30px; height: 30px; pointer-events: none; transform: translate(-50%, -50%); display: none; }
                        .battery-indicator { position: absolute; top: 10px; right: 10px; background: rgba(0,0,0,0.5); padding: 8px 12px; border-radius: 4px; font-size: 0.9rem; display: flex; align-items: center; gap: 8px; }
                        .battery-icon { width: 30px; height: 16px; border: 2px solid #eee; border-radius: 2px; position: relative; padding: 2px; }
                        .battery-icon::after { content: ''; position: absolute; right: -4px; top: 4px; width: 3px; height: 6px; background: #eee; border-radius: 0 2px 2px 0; }
                        .battery-fill { height: 100%; background: #27ae60; transition: width 0.3s, background-color 0.3s; border-radius: 1px; }
                        .battery-fill.low { background: #e74c3c; }
                        .battery-fill.medium { background: #f39c12; }
                        .controls { margin-top: 1.5rem; display: flex; gap: 1rem; justify-content: center; flex-wrap: wrap; }
                        button { padding: 0.75rem 1.5rem; font-size: 1rem; border: none; border-radius: 4px; cursor: pointer; }
                        button[data-action="tele"] { background: #c0392b; color: #fff; }
                        button[data-action="wide"] { background: #27ae60; color: #fff; }
                        button[data-action="stop"] { background: #7f8c8d; color: #fff; }
                        button[data-action="shutter"] { background: #e67e22; color: #fff; }
                        button[data-mode] { background: #2980b9; color: #fff; }
                        .mode-group { margin-top: 1.5rem; }
                        .mode-group h2 { margin-bottom: 0.5rem; }
                        #status { margin-top: 1rem; font-size: 0.9rem; min-height: 1.2rem; }
                    </style>
                </head>
                <body>
                    <h1>Olympus TG-5 Live View</h1>
                    <p>Streaming from {{host}}:{{port}} — click anywhere on the image to focus.</p>
                    <div class="preview" id="preview">
                        <img id="live-view" src="/stream.mjpg" alt="Live view">
                        <div id="focus-indicator" class="focus-indicator"></div>
                        <div class="battery-indicator" id="battery-indicator" style="display: none;">
                            <div class="battery-icon">
                                <div class="battery-fill" id="battery-fill"></div>
                            </div>
                            <span id="battery-text">---%</span>
                        </div>
                    </div>
                    <div class="controls">
                        <button data-action="wide">Zoom Wide</button>
                        <button data-action="stop">Zoom Stop</button>
                        <button data-action="tele">Zoom Tele</button>
                        <button data-action="shutter">Shutter</button>
                    </div>
                    {% for group in mode_groups %}
                    <div class="mode-group">
                        <h2>{{ group.title }}</h2>
                        <div class="controls">
                            {% for mode in group.modes %}
                            <button data-mode="{{ mode.slug }}">{{ mode.label }}</button>
                            {% endfor %}
                        </div>
                    </div>
                    {% endfor %}
                    <div id="status"></div>
                    <script>
                        async function sendZoom(action) {
                            try {
                                const res = await fetch('/api/zoom', {
                                    method: 'POST',
                                    headers: { 'Content-Type': 'application/json' },
                                    body: JSON.stringify({ action })
                                });
                                const data = await res.json();
                                document.getElementById('status').textContent = data.message || ('HTTP ' + res.status);
                            } catch (err) {
                                document.getElementById('status').textContent = 'Zoom request failed: ' + err;
                            }
                        }

                        document.querySelectorAll('button[data-action]').forEach(btn => {
                            btn.addEventListener('mousedown', () => {
                                const action = btn.dataset.action;
                                if (action === 'shutter') {
                                    sendShutter();
                                } else {
                                    sendZoom(action);
                                }
                            });
                        });

                        async function setMode(mode) {
                            try {
                                const res = await fetch('/api/takemode', {
                                    method: 'POST',
                                    headers: { 'Content-Type': 'application/json' },
                                    body: JSON.stringify({ mode })
                                });
                                const data = await res.json();
                                document.getElementById('status').textContent = data.message || ('HTTP ' + res.status);
                            } catch (err) {
                                document.getElementById('status').textContent = 'Mode request failed: ' + err;
                            }
                        }

                        document.querySelectorAll('button[data-mode]').forEach(btn => {
                            btn.addEventListener('click', () => setMode(btn.dataset.mode));
                        });

                        const focusIndicator = document.getElementById('focus-indicator');
                        const liveView = document.getElementById('live-view');
                        liveView.addEventListener('click', async (evt) => {
                            const rect = liveView.getBoundingClientRect();
                            const x = (evt.clientX - rect.left) / rect.width;
                            const y = (evt.clientY - rect.top) / rect.height;
                            focusIndicator.style.left = (x * 100) + '%';
                            focusIndicator.style.top = (y * 100) + '%';
                            focusIndicator.style.display = 'block';
                            await sendFocus(x, y);
                            setTimeout(() => { focusIndicator.style.display = 'none'; }, 1000);
                        });

                        async function sendFocus(x, y) {
                            try {
                                const res = await fetch('/api/focus', {
                                    method: 'POST',
                                    headers: { 'Content-Type': 'application/json' },
                                    body: JSON.stringify({ x, y })
                                });
                                const data = await res.json();
                                document.getElementById('status').textContent = data.message || ('HTTP ' + res.status);
                            } catch (err) {
                                document.getElementById('status').textContent = 'Focus request failed: ' + err;
                            }
                        }

                        async function sendShutter() {
                            try {
                                const res = await fetch('/api/shutter', { method: 'POST' });
                                const data = await res.json();
                                document.getElementById('status').textContent = data.message || ('HTTP ' + res.status);
                            } catch (err) {
                                document.getElementById('status').textContent = 'Shutter request failed: ' + err;
                            }
                        }

                        // Battery level monitoring
                        async function updateBattery() {
                            try {
                                const res = await fetch('/api/battery');
                                const data = await res.json();
                                if (data.battery_level !== null) {
                                    const batteryIndicator = document.getElementById('battery-indicator');
                                    const batteryFill = document.getElementById('battery-fill');
                                    const batteryText = document.getElementById('battery-text');

                                    batteryIndicator.style.display = 'flex';
                                    batteryText.textContent = data.battery_level + '%';
                                    batteryFill.style.width = data.battery_level + '%';

                                    // Color coding
                                    batteryFill.className = 'battery-fill';
                                    if (data.battery_level <= 20) {
                                        batteryFill.classList.add('low');
                                    } else if (data.battery_level <= 40) {
                                        batteryFill.classList.add('medium');
                                    }
                                }
                            } catch (err) {
                                // Silently fail battery updates
                            }
                        }

                        // Update battery every 30 seconds
                        setInterval(updateBattery, 30000);
                        updateBattery();
                    </script>
                </body>
                </html>
                """,
                host=self.web_host,
                port=self.web_port,
                mode_groups=mode_groups,
            )

        @app.route("/stream.mjpg")
        def stream():
            return Response(
                self._mjpeg_generator(),
                mimetype="multipart/x-mixed-replace; boundary=frame"
            )

        @app.route("/api/zoom", methods=["POST"])
        def api_zoom():
            payload = request.get_json(force=True, silent=True) or {}
            action = payload.get("action", "")
            moves = {
                "wide": "widemove",
                "tele": "telemove",
                "stop": "off",
            }
            move = moves.get(action)
            if not move:
                return jsonify({"message": "Invalid zoom action"}), 400

            success = self._send_command(f"exec_takemisc.cgi?com=ctrlzoom&move={move}")
            if success:
                return jsonify({"message": f"Zoom {action} command sent."})
            return jsonify({"message": "Camera did not accept zoom command."}), 502

        @app.route("/api/takemode", methods=["POST"])
        def api_takemode():
            payload = request.get_json(force=True, silent=True) or {}
            mode = payload.get("mode", "")
            success, message = self.apply_mode_slug(mode)
            if success:
                return jsonify({"message": message})
            status = 400 if "Unknown mode" in message else 502
            return jsonify({"message": message}), status

        @app.route("/api/focus", methods=["POST"])
        def api_focus():
            payload = request.get_json(force=True, silent=True) or {}
            try:
                x = float(payload.get("x", 0.5))
                y = float(payload.get("y", 0.5))
            except (TypeError, ValueError):
                return jsonify({"message": "Invalid coordinates"}), 400
            point = self._format_focus_point(x, y)
            if not point:
                return jsonify({"message": "Focus point unavailable"}), 400
            if self._send_command(f"exec_takemotion.cgi?com=assignafframe&point={point}"):
                return jsonify({"message": f"Focus set at {point}."})
            return jsonify({"message": "Camera did not accept focus point."}), 502

        @app.route("/api/shutter", methods=["POST"])
        def api_shutter():
            if self._trigger_shutter():
                return jsonify({"message": "Shutter triggered."})
            return jsonify({"message": "Camera did not accept shutter command."}), 502

        print(f"\nFlask server running at http://{self.web_host}:{self.web_port}/")
        print("Press Ctrl+C to stop.\n")

        try:
            app.run(host=self.web_host, port=self.web_port, threaded=True, use_reloader=False)
        except KeyboardInterrupt:
            print("\nInterrupted by user")
        finally:
            print("\nCleaning up web mode...")
            self.running = False
            self.stop_liveview()
            self.receiver.stop()
            receiver_thread.join(timeout=2)
            print("Web server stopped")

    def _mjpeg_generator(self):
        """Yield MJPEG frames for Flask streaming"""
        last_frame = None
        while self.running:
            frame = self.receiver.get_frame(clear=False)
            if frame is None or frame == last_frame:
                time.sleep(0.01)
                continue

            last_frame = frame
            yield (
                b"--frame\r\n"
                b"Content-Type: image/jpeg\r\n\r\n" +
                frame +
                b"\r\n"
            )


def main():
    """Main entry point"""
    import argparse

    parser = argparse.ArgumentParser(
        description="Olympus TG-5 Live View Streaming Test"
    )
    parser.add_argument(
        '--camera-ip',
        default='192.168.0.10',
        help='Camera IP address (default: 192.168.0.10)'
    )
    parser.add_argument(
        '--port',
        type=int,
        default=5555,
        help='UDP port for RTP stream (default: 5555)'
    )
    parser.add_argument(
        '--no-display',
        action='store_true',
        help='Run in headless mode without an OpenCV window'
    )
    parser.add_argument(
        '--mode',
        choices=['rtp', 'recview', 'web'],
        default='rtp',
        help='Live view mode: RTP stream, high-quality recview polling, or Flask web server'
    )
    parser.add_argument(
        '--quality',
        choices=sorted(QUALITY_PRESETS.keys()),
        default='high',
        help='Live view quality preset (default: high -> 0800x0600)'
    )
    parser.add_argument(
        '--lvqty',
        help='Override live view quality with a raw camera value like 0640x0480'
    )
    parser.add_argument(
        '--recview-interval',
        type=float,
        default=0.3,
        help='Delay between recview snapshots in seconds (default: 0.3)'
    )
    parser.add_argument(
        '--web-host',
        default='127.0.0.1',
        help='Flask binding host when using --mode web (default: 127.0.0.1)'
    )
    parser.add_argument(
        '--web-port',
        type=int,
        default=5000,
        help='Flask binding port when using --mode web (default: 5000)'
    )

    args = parser.parse_args()

    print("=== Olympus TG-5 Live View Test ===\n")
    print(f"Camera IP: {args.camera_ip}")
    print(f"RTP Port: {args.port}")
    print()

    if args.lvqty:
        lvqty = args.lvqty
        lv_label = f"custom:{args.lvqty}"
    else:
        lvqty = QUALITY_PRESETS[args.quality]
        lv_label = f"{args.quality} ({lvqty})"

    print(f"Live view quality: {lv_label}")

    liveview = OlympusLiveView(
        camera_ip=args.camera_ip,
        port=args.port,
        display=not args.no_display,
        lvqty=lvqty,
        mode=args.mode,
        recview_interval=args.recview_interval,
        web_host=args.web_host,
        web_port=args.web_port,
    )
    liveview.run()


if __name__ == "__main__":
    main()
