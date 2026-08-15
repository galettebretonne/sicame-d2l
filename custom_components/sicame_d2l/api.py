"""API client for Sicame D2L."""

from __future__ import annotations

from datetime import datetime
from typing import Any

import aiohttp

from .const import API_BASE_URL

REQUEST_TIMEOUT = 30


class SicameD2LApiError(Exception):
    """Base exception for Sicame D2L API errors."""


class SicameD2LAuthError(SicameD2LApiError):
    """Authentication error."""


class SicameD2LApiClient:
    """API client for Sicame D2L."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        api_key: str | None = None,
    ) -> None:
        """Initialize the API client."""
        self._session = session
        self._api_key = api_key

    @property
    def api_key(self) -> str | None:
        """Return the current API key."""
        return self._api_key

    @api_key.setter
    def api_key(self, value: str | None) -> None:
        """Update the API key."""
        self._api_key = value

    @property
    def _headers(self) -> dict[str, str]:
        """Return API headers."""
        if self._api_key:
            return {"APIKey": self._api_key}
        return {}

    async def get_api_key(self, login: str, password: str) -> dict[str, Any]:
        """Get API key from login and password."""
        url = f"{API_BASE_URL}/api/D2L/Security/GetAPIKey"
        payload = {"login": login, "password": password}
        try:
            async with self._session.post(
                url,
                json=payload,
                timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT),
            ) as resp:
                if resp.status in (401, 403):
                    raise SicameD2LAuthError("Login ou mot de passe incorrect")
                resp.raise_for_status()
                data = await resp.json()
                if isinstance(data, list):
                    if len(data) == 0:
                        raise SicameD2LAuthError(
                            "Aucune clé API retournée par le serveur"
                        )
                    return data[0]
                return data
        except aiohttp.ClientError as err:
            raise SicameD2LApiError(f"Erreur de communication: {err}") from err

    async def get_modules(self) -> list[dict[str, Any]]:
        """Get all D2L modules."""
        url = f"{API_BASE_URL}/api/D2L/D2Ls"
        return await self._request("GET", url)

    async def get_contract_type(self, module_id: int) -> str:
        """Get contract type for a module (returned as plain text, e.g. "TEMPO")."""
        url = f"{API_BASE_URL}/api/D2L/D2Ls/{module_id}/TypeContrat"
        return await self._request("GET", url, raw_text=True)

    async def get_last_indexes(self, module_id: int) -> dict[str, Any]:
        """Get last indexes for a module."""
        url = f"{API_BASE_URL}/api/D2L/D2Ls/{module_id}/LastIndexes"
        return await self._request("GET", url)

    async def get_last_currents(self, module_id: int) -> dict[str, Any]:
        """Get last currents for a module."""
        url = f"{API_BASE_URL}/api/D2L/D2Ls/{module_id}/LastCurrents"
        return await self._request("GET", url)

    async def get_last_state(self, module_id: int) -> dict[str, Any]:
        """Get last state for a module."""
        url = f"{API_BASE_URL}/api/D2L/D2Ls/{module_id}/LastState"
        return await self._request("GET", url)

    async def get_indexes_between(
        self, module_id: int, date_from: datetime, date_to: datetime
    ) -> list[dict[str, Any]]:
        """Get indexes between two dates."""
        url = f"{API_BASE_URL}/api/D2L/D2Ls/{module_id}/IndexesBetween"
        params = {
            "from": date_from.isoformat(),
            "to": date_to.isoformat(),
        }
        return await self._request("GET", url, params=params)

    async def get_currents_between(
        self, module_id: int, date_from: datetime, date_to: datetime
    ) -> list[dict[str, Any]]:
        """Get currents between two dates."""
        url = f"{API_BASE_URL}/api/D2L/D2Ls/{module_id}/CurrentsBetween"
        params = {
            "from": date_from.isoformat(),
            "to": date_to.isoformat(),
        }
        return await self._request("GET", url, params=params)

    async def _request(
        self,
        method: str,
        url: str,
        params: dict[str, Any] | None = None,
        *,
        raw_text: bool = False,
    ) -> Any:
        """Make an API request."""
        try:
            async with self._session.request(
                method,
                url,
                headers=self._headers,
                params=params,
                timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT),
            ) as resp:
                if resp.status == 401:
                    raise SicameD2LAuthError("Clé API invalide ou expirée")
                resp.raise_for_status()
                if raw_text:
                    return (await resp.text()).strip()
                return await resp.json()
        except aiohttp.ClientError as err:
            raise SicameD2LApiError(f"Erreur de communication: {err}") from err
