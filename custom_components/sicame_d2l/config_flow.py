"""Config flow for Sicame D2L integration."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import SicameD2LApiClient, SicameD2LApiError, SicameD2LAuthError
from .const import (
    CONF_API_KEY,
    CONF_COUNTER,
    CONF_LOGIN,
    CONF_MODULE_ID,
    CONF_MODULE_LABEL,
    CONF_PASSWORD,
    DOMAIN,
)

_LOGGER = logging.getLogger(__name__)


async def validate_credentials(
    hass: HomeAssistant, login: str, password: str
) -> dict[str, Any]:
    """Validate user credentials and return API key data."""
    session = async_get_clientsession(hass)
    client = SicameD2LApiClient(session)
    return await client.get_api_key(login, password)


async def fetch_modules(
    hass: HomeAssistant, api_key: str
) -> list[dict[str, Any]]:
    """Fetch available D2L modules."""
    session = async_get_clientsession(hass)
    client = SicameD2LApiClient(session, api_key=api_key)
    return await client.get_modules()


class SicameD2LConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Sicame D2L."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialize the config flow."""
        self._api_key: str | None = None
        self._login: str | None = None
        self._password: str | None = None
        self._modules: list[dict[str, Any]] = []

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle the initial step - credentials."""
        errors: dict[str, str] = {}

        if user_input is not None:
            try:
                api_key_data = await validate_credentials(
                    self.hass,
                    user_input[CONF_LOGIN],
                    user_input[CONF_PASSWORD],
                )
                self._api_key = api_key_data["apiKey"]
                self._login = user_input[CONF_LOGIN]
                self._password = user_input[CONF_PASSWORD]

                self._modules = await fetch_modules(self.hass, self._api_key)

                if not self._modules:
                    errors["base"] = "no_modules"
                elif len(self._modules) == 1:
                    module = self._modules[0]
                    return self._create_entry(
                        module["idModule"],
                        module.get("labelModule"),
                        module.get(CONF_COUNTER),
                    )
                else:
                    return await self.async_step_select_module()

            except SicameD2LAuthError:
                errors["base"] = "invalid_auth"
            except SicameD2LApiError:
                errors["base"] = "cannot_connect"
            except Exception:
                _LOGGER.exception("Erreur inattendue")
                errors["base"] = "unknown"

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_LOGIN): str,
                    vol.Required(CONF_PASSWORD): str,
                }
            ),
            errors=errors,
        )

    async def async_step_select_module(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle module selection step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            module_id = user_input[CONF_MODULE_ID]
            module = next(
                (m for m in self._modules if m["idModule"] == module_id),
                None,
            )
            return self._create_entry(
                module_id,
                module.get("labelModule") if module else None,
                module.get(CONF_COUNTER) if module else None,
            )

        module_options = {
            m["idModule"]: m.get("labelModule", f"D2L-{m['idModule']}")
            for m in self._modules
        }

        return self.async_show_form(
            step_id="select_module",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_MODULE_ID): vol.In(module_options),
                }
            ),
            errors=errors,
        )

    async def async_step_reauth(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle reauthentication."""
        errors: dict[str, str] = {}
        entry = self._get_reauth_entry()

        if user_input is not None:
            try:
                api_key_data = await validate_credentials(
                    self.hass,
                    user_input[CONF_LOGIN],
                    user_input[CONF_PASSWORD],
                )
                new_key = api_key_data["apiKey"]

                new_data = {
                    **entry.data,
                    CONF_API_KEY: new_key,
                    CONF_LOGIN: user_input[CONF_LOGIN],
                    CONF_PASSWORD: user_input[CONF_PASSWORD],
                }
                self.hass.config_entries.async_update_entry(entry, data=new_data)
                await self.hass.config_entries.async_reload(entry.entry_id)
                return self.async_abort(reason="reauth_successful")

            except SicameD2LAuthError:
                errors["base"] = "invalid_auth"
            except SicameD2LApiError:
                errors["base"] = "cannot_connect"
            except Exception:
                _LOGGER.exception("Erreur inattendue")
                errors["base"] = "unknown"

        return self.async_show_form(
            step_id="reauth",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_LOGIN, default=entry.data.get(CONF_LOGIN, "")
                    ): str,
                    vol.Required(CONF_PASSWORD): str,
                }
            ),
            errors=errors,
        )

    def _create_entry(
        self,
        module_id: int,
        module_label: str | None,
        counter: int | None,
    ) -> FlowResult:
        """Create a config entry for the given module."""
        label = module_label or f"D2L-{module_id}"
        self.async_set_unique_id(str(module_id))
        self._abort_if_unique_id_configured()
        return self.async_create_entry(
            title=label,
            data={
                CONF_API_KEY: self._api_key,
                CONF_LOGIN: self._login,
                CONF_PASSWORD: self._password,
                CONF_MODULE_ID: module_id,
                CONF_MODULE_LABEL: label,
                CONF_COUNTER: counter,
            },
        )
