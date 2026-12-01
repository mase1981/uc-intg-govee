"""
Govee integration driver.

:copyright: (c) 2025 by Meir Miyara.
:license: MPL-2.0, see LICENSE for more details.
"""

from typing import Any

from ucapi_framework import BaseIntegrationDriver

from uc_intg_govee.config import GOVEE_IDENTIFIER, GoveeConfig
from uc_intg_govee.device import GoveeCloudDevice
from uc_intg_govee.remote import GoveeRemote


def create_remote(config: GoveeConfig, device: GoveeCloudDevice) -> list[Any]:
    return [GoveeRemote(config, device)] if config.devices else []


class GoveeDriver(BaseIntegrationDriver[GoveeCloudDevice, GoveeConfig]):
    def __init__(self) -> None:
        super().__init__(
            device_class=GoveeCloudDevice,
            entity_classes=[create_remote],
            driver_id="uc-intg-govee",
        )

    def device_from_entity_id(self, entity_id: str) -> str | None:
        return GOVEE_IDENTIFIER

    def entity_type_from_entity_id(self, entity_id: str) -> str | None:
        return "remote"
