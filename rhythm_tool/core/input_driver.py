from __future__ import annotations

import subprocess
import threading
import time
from typing import Any, Sequence

from pynput.mouse import Button, Controller as MouseController


class InputDriver:
    """Low-latency unified input driver for ADB (Android emulator) and PC window.

    Supports tap, hold (down/up), and multi-point slide/drag.
    Tracks active pointer state for clean release on emergency stop.
    """

    def __init__(self, device_cfg: dict[str, Any], use_persistent_shell: bool = True) -> None:
        self.backend = device_cfg.get("backend", "adb").lower()
        self.adb_path = device_cfg.get("adb_path", "adb")
        self.adb_serial = device_cfg.get("adb_serial", "")
        self.window_offset_x = int(device_cfg.get("window_region", {}).get("left", 0))
        self.window_offset_y = int(device_cfg.get("window_region", {}).get("top", 0))
        self._use_persistent_shell = use_persistent_shell
        self._shell_proc: subprocess.Popen[str] | None = None
        self._lock = threading.Lock()
        self._mouse = MouseController() if self.backend == "pc" else None

        if self.backend == "adb" and self._use_persistent_shell:
            self._start_adb_shell()

    def _adb_base_cmd(self) -> list[str]:
        cmd = [self.adb_path]
        if self.adb_serial:
            cmd.extend(["-s", self.adb_serial])
        return cmd

    def _start_adb_shell(self) -> None:
        cmd = self._adb_base_cmd() + ["shell"]
        self._shell_proc = subprocess.Popen(
            cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            text=True,
            bufsize=1,
        )

    def _exec_adb(self, shell_cmd: str) -> None:
        with self._lock:
            if self._use_persistent_shell and self._shell_proc and self._shell_proc.stdin:
                try:
                    self._shell_proc.stdin.write(shell_cmd + "\n")
                    self._shell_proc.stdin.flush()
                    return
                except BrokenPipeError:
                    self._start_adb_shell()
                    if self._shell_proc and self._shell_proc.stdin:
                        self._shell_proc.stdin.write(shell_cmd + "\n")
                        self._shell_proc.stdin.flush()
                        return
            subprocess.Popen(
                self._adb_base_cmd() + ["shell", shell_cmd],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

    def _to_pc_coords(self, x: int, y: int) -> tuple[int, int]:
        return (self.window_offset_x + int(x), self.window_offset_y + int(y))

    def tap(self, x: int, y: int, duration_ms: int = 22) -> None:
        x_i, y_i = int(x), int(y)
        dur = max(1, int(duration_ms))
        if self.backend == "adb":
            self._exec_adb(f"input swipe {x_i} {y_i} {x_i} {y_i} {dur}")
        elif self._mouse is not None:
            px, py = self._to_pc_coords(x_i, y_i)
            with self._lock:
                self._mouse.position = (px, py)
                self._mouse.press(Button.left)
            time.sleep(dur / 1000.0)
            with self._lock:
                self._mouse.release(Button.left)

    def hold(self, x: int, y: int, duration_ms: int) -> None:
        self.tap(x, y, duration_ms=max(40, int(duration_ms)))

    def pointer_down(self, x: int, y: int) -> None:
        if self.backend == "pc" and self._mouse is not None:
            px, py = self._to_pc_coords(x, y)
            with self._lock:
                self._mouse.position = (px, py)
                self._mouse.press(Button.left)
        else:
            # ADB input does not expose stateful multi-touch down/up without sendevent;
            # approximate start touch with a short hold command in background.
            self._exec_adb(f"input swipe {int(x)} {int(y)} {int(x)} {int(y)} 250")

    def pointer_up(self) -> None:
        if self.backend == "pc" and self._mouse is not None:
            with self._lock:
                self._mouse.release(Button.left)

    def slide(self, path: Sequence[tuple[int, int, int]], step_fallback_ms: int = 12) -> None:
        """Execute a multi-point slide/drag path.

        Args:
            path: sequence of (t_offset_ms, x, y) sorted by t_offset_ms.
        """
        if not path:
            return
        if len(path) == 1:
            _, x, y = path[0]
            self.tap(x, y, duration_ms=step_fallback_ms)
            return

        if self.backend == "adb":
            # Chain segment swipes inside a single shell line to minimize IPC latency.
            cmds: list[str] = []
            for idx in range(len(path) - 1):
                t0, x0, y0 = path[idx]
                t1, x1, y1 = path[idx + 1]
                dt = max(step_fallback_ms, int(t1 - t0))
                cmds.append(f"input swipe {int(x0)} {int(y0)} {int(x1)} {int(y1)} {dt}")
            self._exec_adb("; ".join(cmds))
        elif self._mouse is not None:
            start_t = time.perf_counter()
            _, sx, sy = path[0]
            px, py = self._to_pc_coords(sx, sy)
            with self._lock:
                self._mouse.position = (px, py)
                self._mouse.press(Button.left)
            try:
                for idx in range(len(path) - 1):
                    t0, x0, y0 = path[idx]
                    t1, x1, y1 = path[idx + 1]
                    seg_dur_ms = max(step_fallback_ms, int(t1 - t0))
                    steps = max(2, seg_dur_ms // 6)
                    for s in range(1, steps + 1):
                        alpha = s / steps
                        ix = int(x0 + (x1 - x0) * alpha)
                        iy = int(y0 + (y1 - y0) * alpha)
                        target_t = start_t + (t0 + (t1 - t0) * alpha) / 1000.0
                        now = time.perf_counter()
                        if target_t > now:
                            time.sleep(target_t - now)
                        nx, ny = self._to_pc_coords(ix, iy)
                        with self._lock:
                            self._mouse.position = (nx, ny)
            finally:
                with self._lock:
                    self._mouse.release(Button.left)

    def release_all(self) -> None:
        if self.backend == "pc" and self._mouse is not None:
            try:
                with self._lock:
                    self._mouse.release(Button.left)
            except Exception:
                pass

    def close(self) -> None:
        self.release_all()
        if self._shell_proc is not None:
            try:
                if self._shell_proc.stdin:
                    self._shell_proc.stdin.write("exit\n")
                    self._shell_proc.stdin.flush()
                self._shell_proc.terminate()
                self._shell_proc.wait(timeout=1.5)
            except Exception:
                self._shell_proc.kill()
            finally:
                self._shell_proc = None
