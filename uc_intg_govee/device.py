"""
Govee cloud account device.

:copyright: (c) 2025 by Meir Miyara.
:license: MPL-2.0, see LICENSE for more details.
"""

import asyncio
import logging
import time
from typing import Any

from ucapi_framework import DeviceEvents, PollingDevice

from uc_intg_govee.client import GoveeAPIError, GoveeClient
from uc_intg_govee.config import GoveeConfig

_LOG = logging.getLogger(__name__)

_POLL_INTERVAL = 300
_RETRY_MIN, _RETRY_MAX = 30, 900


class GoveeCloudDevice(PollingDevice):
    def __init__(self, device_config: GoveeConfig, **kwargs: Any) -> None:
        super().__init__(device_config, poll_interval=_POLL_INTERVAL, **kwargs)
        self._device_config = device_config
        self._client = GoveeClient(device_config.api_key)
        self._connect_lock = asyncio.Lock()
        self._client_lock = asyncio.Lock()
        self._state = "UNAVAILABLE"
        self._retry_at = 0.0
        self._retry_delay = _RETRY_MIN
        self._auth_failed = False

    @property
    def identifier(self) -> str:
        return self._device_config.identifier

    @property
    def name(self) -> str:
        return self._device_config.name

    @property
    def address(self) -> str:
        return "openapi.api.govee.com"

    @property
    def log_id(self) -> str:
        return self.name

    @property
    def state(self) -> str:
        return self._state

    @property
    def client(self) -> GoveeClient:
        return self._client

    async def connect(self) -> bool:
        async with self._connect_lock:
            return await super().connect()

    async def establish_connection(self) -> None:
        await self._refresh()

    async def poll_device(self) -> None:
        if self._auth_failed:
            return
        if self._state == "UNAVAILABLE" and time.monotonic() < self._retry_at:
            return
        await self._refresh()

    async def _refresh(self) -> None:
        try:
            async with self._client_lock:
                await self._client.verify()
            self._mark_reachable()
        except GoveeAPIError as err:
            if err.code == 429:
                self._mark_reachable()
            elif err.code == 401:
                _LOG.error("[%s] Govee rejected the API key, reconfigure the integration", self.log_id)
                self._auth_failed = True
                self._mark_unavailable()
            else:
                _LOG.warning("[%s] Govee API unreachable: %s", self.log_id, err)
                self._mark_unavailable()
                self._retry_at = time.monotonic() + self._retry_delay
                self._retry_delay = min(self._retry_delay * 2, _RETRY_MAX)
        self.push_update()

    def _mark_reachable(self) -> None:
        self._state = "ON"
        self._auth_failed = False
        self._retry_delay = _RETRY_MIN

    def _mark_unavailable(self) -> None:
        if self._state != "UNAVAILABLE":
            self.events.emit(DeviceEvents.DISCONNECTED, self.identifier)
        self._state = "UNAVAILABLE"

    def note_command_result(self, success: bool) -> None:
        if success and self._state != "ON":
            self._mark_reachable()
            self.push_update()

    async def disconnect(self) -> None:
        async with self._connect_lock:
            await super().disconnect()
            self._state = "UNAVAILABLE"
            async with self._client_lock:
                await self._client.disconnect()
