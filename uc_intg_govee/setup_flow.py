"""
Setup flow for the Govee integration.

:copyright: (c) 2025 by Meir Miyara.
:license: MPL-2.0, see LICENSE for more details.
"""

import logging
from typing import Any

from ucapi import RequestUserInput
from ucapi_framework import BaseSetupFlow

from uc_intg_govee.client import GoveeAPIError, GoveeClient, GoveeDevice
from uc_intg_govee.config import GoveeConfig

_LOG = logging.getLogger(__name__)

_SUMMARY_KEYS = (
    "supports_power", "supports_brightness", "supports_color", "supports_color_temp",
    "supports_scenes", "supports_music", "supports_temperature", "supports_work_mode",
    "supports_timer", "supports_humidity", "supports_fan_mode", "supports_gradient",
    "supports_dreamview", "supports_segmented", "brightness_range", "color_temp_range",
    "temperature_range", "work_modes", "music_modes", "scenes",
)


def device_entry(device: GoveeDevice) -> dict[str, Any]:
    summary = device.get_all_capabilities_summary()
    return {
        "name": device.device_name,
        "type": device.device_type,
        "api_type": device.api_type,
        "sku": device.sku,
        "capabilities": device.capabilities,
        **{key: summary[key] for key in _SUMMARY_KEYS},
    }


class GoveeSetupFlow(BaseSetupFlow[GoveeConfig]):
    def get_manual_entry_form(self, error: str = "") -> RequestUserInput:
        settings: list[dict[str, Any]] = []
        if error:
            settings.append(
                {"id": "error", "label": {"en": ""}, "field": {"label": {"value": {"en": f"Error: {error}"}}}}
            )
        settings.append(
            {
                "id": "api_key",
                "label": {"en": "Govee API Key"},
                "field": {"text": {"value": ""}},
            }
        )
        return RequestUserInput({"en": "Govee API Configuration"}, settings)

    async def query_device(self, input_values: dict[str, Any]) -> GoveeConfig | RequestUserInput:
        api_key = str(input_values.get("api_key", "")).strip()
        if not api_key:
            return self.get_manual_entry_form("Please enter your Govee API key.")

        client = GoveeClient(api_key)
        try:
            devices = await client.get_devices()
        except GoveeAPIError as err:
            if err.code == 401:
                return self.get_manual_entry_form("Invalid API key.")
            if err.code == 429:
                return self.get_manual_entry_form("Govee rate limit reached, try again in a minute.")
            return self.get_manual_entry_form(f"Cannot reach the Govee API: {err}")
        finally:
            await client.disconnect()

        _LOG.info("Discovered %d Govee devices", len(devices))
        return GoveeConfig(
            api_key=api_key,
            devices={device.device_id: device_entry(device) for device in devices},
        )
