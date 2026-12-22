from __future__ import annotations

import subprocess
from typing import Any

import cv2
import mss
import numpy as np


class ScreenCapture:
    """High-speed ROI screen capture via mss with optional ADB screencap fallback."""

    def __init__(self, device_cfg: dict[str, Any]) -> None:
        self._backend = device_cfg.get("backend", "adb").lower()
        self._adb_path = device_cfg.get("adb_path", "adb")
        self._adb_serial = device_cfg.get("adb_serial", "")
        self._window_region = device_cfg.get(
            "window_region",
            {"left": 0, "top": 0, "width": 1280, "height": 720},
        )
        self._sct = mss.mss()

    def grab_roi(self, roi: dict[str, int] | None = None) -> np.ndarray:
        """Return BGR frame for absolute screen ROI or window region."""
        region = roi if roi is not None else self._window_region
        monitor = {
            "left": int(region["left"]),
            "top": int(region["top"]),
            "width": int(region["width"]),
            "height": int(region["height"]),
        }
        shot = self._sct.grab(monitor)
        frame_bgra = np.asarray(shot, dtype=np.uint8)
        return cv2.cvtColor(frame_bgra, cv2.COLOR_BGRA2BGR)

    def grab_adb_full(self) -> np.ndarray:
        """Fallback full-frame capture directly from Android device via ADB."""
        cmd = [self._adb_path]
        if self._adb_serial:
            cmd.extend(["-s", self._adb_serial])
        cmd.extend(["exec-out", "screencap", "-p"])
        proc = subprocess.run(cmd, capture_output=True, check=True)
        buf = np.frombuffer(proc.stdout, dtype=np.uint8)
        frame = cv2.imdecode(buf, cv2.IMREAD_COLOR)
        if frame is None:
            raise RuntimeError("Failed to decode ADB screencap PNG.")
        return frame

    def close(self) -> None:
        try:
            self._sct.close()
        except Exception:
            pass
