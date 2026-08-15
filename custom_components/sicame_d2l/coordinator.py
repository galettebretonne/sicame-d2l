"""DataUpdateCoordinator for Sicame D2L."""

from __future__ import annotations

import asyncio
import logging
from datetime import timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import (
    SicameD2LApiClient,
    SicameD2LApiError,
    SicameD2LAuthError,
)
from .const import (
    CONF_API_KEY,
    CONF_LOGIN,
    CONF_MODULE_ID,
    CONF_MODULE_LABEL,
    CONF_PASSWORD,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
)

_LOGGER = logging.getLogger(__name__)


class SicameD2LDataUpdateCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Data update coordinator for Sicame D2L."""

    def __init__(
        self,
        hass: HomeAssistant,
        api: SicameD2LApiClient,
        entry: ConfigEntry,
    ) -> None:
        """Initialize the coordinator."""
        self.api = api
        self.entry = entry
        self.module_id: int = entry.data[CONF_MODULE_ID]
        self.module_label: str = entry.data.get(
            CONF_MODULE_LABEL, str(self.module_id)
        )
        self.contract_type: str | None = None
        self._last_indexes: dict[str, Any] = {}
        self._last_currents: dict[str, Any] = {}
        self._last_state: dict[str, Any] = {}

        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_{self.module_id}",
            update_interval=timedelta(seconds=DEFAULT_SCAN_INTERVAL),
        )

    async def _refresh_api_key(self) -> None:
        """Refresh the API key using stored credentials.

        Raises ConfigEntryAuthFailed if credentials are invalid or missing.
        """
        login = self.entry.data.get(CONF_LOGIN)
        password = self.entry.data.get(CONF_PASSWORD)
        if not login or not password:
            raise ConfigEntryAuthFailed(
                "Identifiants manquants pour renouveler la clé API"
            )

        _LOGGER.info("Renouvellement de la clé API Sicame D2L")
        try:
            api_key_data = await self.api.get_api_key(login, password)
        except SicameD2LAuthError as err:
            raise ConfigEntryAuthFailed(
                "Identifiants Sicame D2L invalides"
            ) from err

        new_key = api_key_data.get("apiKey")
        if not new_key:
            raise ConfigEntryAuthFailed(
                "Impossible de renouveler la clé API Sicame D2L"
            )

        self.api.api_key = new_key
        new_data = {**self.entry.data, CONF_API_KEY: new_key}
        self.hass.config_entries.async_update_entry(self.entry, data=new_data)

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch data from API."""
        try:
            if self.contract_type is None:
                self.contract_type = await self._fetch_contract_type()

            indexes, currents, state = await self._fetch_all_data()
        except ConfigEntryAuthFailed:
            raise
        except SicameD2LAuthError as err:
            raise ConfigEntryAuthFailed(
                "Authentification Sicame D2L échouée"
            ) from err
        except SicameD2LApiError as err:
            raise UpdateFailed(f"Erreur de mise à jour: {err}") from err

        self._last_indexes = indexes or {}
        self._last_currents = currents or {}
        self._last_state = state or {}

        return {
            "contract_type": self.contract_type,
            "indexes": self._last_indexes,
            "currents": self._last_currents,
            "state": self._last_state,
        }

    async def _fetch_contract_type(self) -> str:
        """Fetch the contract type, refreshing the API key if needed."""
        try:
            return await self.api.get_contract_type(self.module_id)
        except SicameD2LAuthError:
            await self._refresh_api_key()
            return await self.api.get_contract_type(self.module_id)

    async def _fetch_all_data(self) -> tuple[dict, dict, dict]:
        """Fetch all data concurrently, refreshing the API key if needed."""
        try:
            return await self._gather_all_data()
        except SicameD2LAuthError:
            await self._refresh_api_key()
            return await self._gather_all_data()

    async def _gather_all_data(self) -> tuple[dict, dict, dict]:
        """Gather all data concurrently, keeping last known values on error."""
        results = await asyncio.gather(
            self.api.get_last_indexes(self.module_id),
            self.api.get_last_currents(self.module_id),
            self.api.get_last_state(self.module_id),
            return_exceptions=True,
        )

        if any(isinstance(result, SicameD2LAuthError) for result in results):
            raise SicameD2LAuthError("Clé API invalide")

        indexes, currents, state = results

        if isinstance(indexes, Exception):
            _LOGGER.warning("Erreur lors de la récupération des index: %s", indexes)
            indexes = self._last_indexes
        if isinstance(currents, Exception):
            _LOGGER.warning("Erreur lors de la récupération des courants: %s", currents)
            currents = self._last_currents
        if isinstance(state, Exception):
            _LOGGER.warning("Erreur lors de la récupération de l'état: %s", state)
            state = self._last_state

        return indexes, currents, state
