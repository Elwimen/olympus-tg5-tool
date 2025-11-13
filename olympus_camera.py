#!/usr/bin/env python3
"""
Olympus Camera Communication Library
Implements the OPC (Olympus Protocol Communication) for TG-5 camera
"""

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


@dataclass
class CameraInfo:
    """Camera information response"""
    model: str
    firmware_version: str
    battery_level: Optional[int] = None


@dataclass
class AgpsInfo:
    """A-GPS information from camera"""
    status: str
    expiration_date: Optional[str] = None
    last_update: Optional[str] = None


class OlympusCamera:
    """
    Olympus TG-5 Camera Communication Class

    Communicates with Olympus camera via HTTP API
    Camera must be in WiFi AP mode at 192.168.0.10
    """

    def __init__(self, camera_ip: str = "192.168.0.10", timeout: int = 10):
        self.camera_ip = camera_ip
        self.base_url = f"http://{camera_ip}"
        self.timeout = timeout

        self.session = requests.Session()

        retry_strategy = Retry(
            total=3,
            backoff_factor=0.5,
            status_forcelist=[500, 502, 503, 504]
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session.mount("http://", adapter)

    def _get(self, endpoint: str, timeout: Optional[int] = None) -> requests.Response:
        """Execute GET request to camera"""
        url = f"{self.base_url}/{endpoint}"
        timeout = timeout or self.timeout
        return self.session.get(url, timeout=timeout)

    def _post(self, endpoint: str, data: bytes, timeout: Optional[int] = None) -> requests.Response:
        """Execute POST request to camera with binary data"""
        url = f"{self.base_url}/{endpoint}"
        timeout = timeout or self.timeout
        return self.session.post(url, data=data, timeout=timeout)

    def test_connection(self) -> bool:
        """Test if camera is accessible"""
        try:
            response = self._get("get_caminfo.cgi", timeout=5)
            return response.status_code == 200
        except Exception:
            return False

    def get_camera_info(self) -> CameraInfo:
        """Get camera information"""
        response = self._get("get_caminfo.cgi")
        response.raise_for_status()

        text = response.text

        model = "Unknown"
        firmware = "Unknown"

        if "<model>" in text:
            start = text.index("<model>") + 7
            end = text.index("</model>")
            model = text[start:end]

        if "<firmware>" in text:
            start = text.index("<firmware>") + 10
            end = text.index("</firmware>")
            firmware = text[start:end]

        return CameraInfo(model=model, firmware_version=firmware)

    def get_agps_info(self) -> AgpsInfo:
        """Get A-GPS status from camera"""
        response = self._get("get_agpsinfo.cgi")
        response.raise_for_status()

        text = response.text
        status = "Not loaded"

        expiration = None
        if "<expiredate>" in text:
            start = text.index("<expiredate>") + 12
            end = text.index("</expiredate>")
            expiration = text[start:end]
            status = "Loaded" if expiration else "Not loaded"

        if "<expiration-date>" in text:
            start = text.index("<expiration-date>") + 17
            end = text.index("</expiration-date>")
            expiration = text[start:end]
            status = "Loaded" if expiration else "Not loaded"

        return AgpsInfo(status=status, expiration_date=expiration)

    def check_gps_recording(self) -> bool:
        """
        Check if GPS is currently recording
        Returns True if NOT recording (safe to update)
        """
        response = self._get("check_gpsrecording.cgi")
        response.raise_for_status()

        text = response.text

        if "<status>" in text:
            start = text.index("<status>") + 8
            end = text.index("</status>")
            status = text[start:end]
            return status != "RECORDING"

        return False

    def send_agps_data(self, agps_data: bytes) -> bool:
        """Send A-GPS assistance data to camera"""
        try:
            response = self._post("send_agpsassistdata.cgi", agps_data, timeout=60)
            response.raise_for_status()
            return True
        except Exception as e:
            print(f"Error sending A-GPS data: {e}")
            return False

    def set_utc_time(self) -> bool:
        """Synchronize UTC time with camera"""
        now = datetime.now(timezone.utc)

        utc_time = now.strftime("%Y%m%dT%H%M%S")

        local_now = datetime.now()
        offset = local_now.astimezone().strftime("%z")

        endpoint = f"set_utctimediff.cgi?utctime={utc_time}&diff={offset}"

        try:
            response = self._get(endpoint)
            response.raise_for_status()
            return True
        except Exception as e:
            print(f"Error setting UTC time: {e}")
            return False

    def update_agps_expiration(self, days: int = 28) -> bool:
        """
        Update A-GPS expiration date

        Args:
            days: Number of days from now for expiration (default 28)
        """
        from datetime import timedelta

        expiration_date = datetime.now() + timedelta(days=days)
        date_str = expiration_date.strftime("%Y%m%d")

        endpoint = f"update_agpsassistdata.cgi?expiration-date={date_str}"

        try:
            response = self._get(endpoint, timeout=60)
            response.raise_for_status()
            return True
        except Exception as e:
            print(f"Error updating expiration: {e}")
            return False

    def switch_to_play_mode(self) -> bool:
        """Switch camera to play mode"""
        try:
            response = self._get("switch_cammode.cgi?mode=play")
            response.raise_for_status()
            return True
        except Exception:
            return False

    def power_off(self) -> bool:
        """Power off camera"""
        try:
            response = self._get("exec_pwoff.cgi")
            response.raise_for_status()
            return True
        except Exception:
            return False