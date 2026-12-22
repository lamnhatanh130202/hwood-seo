from __future__ import annotations

import threading
from typing import Callable

from pynput import keyboard


class HotkeyGuard:
    """Global emergency stop and pause controller using pynput."""

    def __init__(
        self,
        stop_key: str = "f12",
        pause_key: str = "f10",
        on_stop: Callable[[], None] | None = None,
    ) -> None:
        self.stop_event = threading.Event()
        self.paused = threading.Event()
        self._stop_key = stop_key.lower()
        self._pause_key = pause_key.lower()
        self._on_stop = on_stop
        self._listener: keyboard.Listener | None = None

    def _normalize(self, key: keyboard.Key | keyboard.KeyCode | None) -> str:
        if key is None:
            return ""
        if isinstance(key, keyboard.Key):
            return key.name.lower() if key.name else ""
        if isinstance(key, keyboard.KeyCode) and key.char:
            return key.char.lower()
        return ""

    def _on_press(self, key: keyboard.Key | keyboard.KeyCode | None) -> None:
        name = self._normalize(key)
        if name == self._stop_key:
            print(f"\n[HOTKEY] Emergency stop triggered ({self._stop_key.upper()})")
            self.stop_event.set()
            if self._on_stop is not None:
                self._on_stop()
        elif name == self._pause_key:
            if self.paused.is_set():
                self.paused.clear()
                print(f"[HOTKEY] Resumed ({self._pause_key.upper()})")
            else:
                self.paused.set()
                print(f"[HOTKEY] Paused ({self._pause_key.upper()})")

    def start(self) -> None:
        if self._listener is not None:
            return
        self._listener = keyboard.Listener(on_press=self._on_press)
        self._listener.daemon = True
        self._listener.start()

    def stop(self) -> None:
        if self._listener is not None:
            self._listener.stop()
            self._listener = None

    def should_stop(self) -> bool:
        return self.stop_event.is_set()

    def is_paused(self) -> bool:
        return self.paused.is_set()
