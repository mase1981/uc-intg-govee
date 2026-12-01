"""
Configuration for the Govee integration.

:copyright: (c) 2025 by Meir Miyara.
:license: MPL-2.0, see LICENSE for more details.
"""

import json
import logging
import os
from dataclasses import dataclass, field
from typing import Any

from ucapi_framework import BaseConfigManager

_LOG = logging.getLogger(__name__)

GOVEE_IDENTIFIER = "govee"


@dataclass
class GoveeConfig:
    identifier: str = GOVEE_IDENTIFIER
    name: str = "Govee"
    api_key: str = ""
    devices: dict[str, Any] = field(default_factory=dict)
    polling_interval: int = 30


class GoveeConfigManager(BaseConfigManager[GoveeConfig]):
    """Reads and writes the original config.json layout: {"api_key", "devices", "polling_interval"}."""

    def load(self) -> bool:
        if not os.path.exists(self._cfg_file_path):
            return False
        try:
            with open(self._cfg_file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, json.JSONDecodeError) as err:
            _LOG.error("Cannot read config file %s: %s", self._cfg_file_path, err)
            return False

        self._config.clear()
        if isinstance(data, dict):
            api_key = str(data.get("api_key") or "").strip()
            if api_key:
                devices = data.get("devices")
                interval = data.get("polling_interval", 30)
                self._config.append(
                    GoveeConfig(
                        api_key=api_key,
                        devices=devices if isinstance(devices, dict) else {},
                        polling_interval=interval if isinstance(interval, int) else 30,
                    )
                )
        elif isinstance(data, list):
            for item in data:
                device = self.deserialize_device(item) if isinstance(item, dict) else None
                if device:
                    self._config.append(device)
        _LOG.info("Loaded %d configuration(s)", len(self._config))
        return True

    def store(self) -> bool:
        data: dict[str, Any] = {}
        if self._config:
            item = self._config[0]
            data = {
                "api_key": item.api_key,
                "devices": item.devices,
                "polling_interval": item.polling_interval,
            }
        tmp_path = f"{self._cfg_file_path}.tmp"
        try:
            os.makedirs(self._data_path, exist_ok=True)
            with open(tmp_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp_path, self._cfg_file_path)
            return True
        except OSError as err:
            _LOG.error("Cannot write the config file: %s", err)
            return False
