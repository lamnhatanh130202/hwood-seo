from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def load_config(config_path: str | Path = "config.json") -> dict[str, Any]:
    path = Path(config_path)
    if not path.is_file():
        raise FileNotFoundError(f"Config file not found: {path}")
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    _validate_config(data)
    return data


def _validate_config(cfg: dict[str, Any]) -> None:
    required_sections = ("device", "hotkeys", "rhythm_assist", "card_upgrader")
    for key in required_sections:
        if key not in cfg:
            raise ValueError(f"Missing required config section: '{key}'")

    acc = float(cfg["rhythm_assist"].get("accuracy_rate", 1.0))
    if not (0.0 <= acc <= 1.0):
        raise ValueError("rhythm_assist.accuracy_rate must be between 0.0 and 1.0")

    max_rp = int(cfg["card_upgrader"].get("max_rp_spend", 0))
    if max_rp < 0:
        raise ValueError("card_upgrader.max_rp_spend must be >= 0")
