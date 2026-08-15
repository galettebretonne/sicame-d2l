"""Constants for the Sicame D2L integration."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "sicame_d2l"
DEFAULT_SCAN_INTERVAL: Final = 120

API_BASE_URL: Final = "https://d2lapi.sicame.io"

CONF_API_KEY: Final = "api_key"
CONF_LOGIN: Final = "login"
CONF_PASSWORD: Final = "password"
CONF_MODULE_ID: Final = "module_id"
CONF_MODULE_LABEL: Final = "module_label"
CONF_COUNTER: Final = "counter"

CONTRACT_BASE: Final = "base"
CONTRACT_HC_HP: Final = "hc_hp"
CONTRACT_EJP: Final = "ejp"
CONTRACT_TEMPO: Final = "tempo"
CONTRACT_UNKNOWN: Final = "unknown"

VOLTAGE: Final = 230

ATTR_HORLOGE: Final = "horloge"
ATTR_COMPTEUR: Final = "compteur"
ATTR_EAIT: Final = "eait"
ATTR_BASE: Final = "baseHchcEjphnBbrhcjb"
ATTR_HP: Final = "hchpEjphpmBbrhpjb"
ATTR_BBRHCJW: Final = "bbrhcjw"
ATTR_BBRHPJW: Final = "bbrhpjw"
ATTR_BBRHCJR: Final = "bbrhcjr"
ATTR_BBRHPJR: Final = "bbrhpjr"
ATTR_IINST1: Final = "iinst1"
ATTR_IINST2: Final = "iinst2"
ATTR_IINST3: Final = "iinst3"
ATTR_ISOUSC: Final = "isousc"

PLATFORMS: Final = ["sensor"]


def classify_contract_type(contract_type: str | None) -> str:
    """Classify the raw contract type string into a known category.

    The API returns a plain-text string (e.g. "TEMPO") even though the
    swagger documentation claims an integer enum. We classify it loosely
    so that unexpected spellings still map to the right sensor set.
    """
    if not contract_type:
        return CONTRACT_UNKNOWN
    ct = contract_type.upper()
    if "TEMPO" in ct:
        return CONTRACT_TEMPO
    if "EJP" in ct:
        return CONTRACT_EJP
    if "HC" in ct or "HP" in ct:
        return CONTRACT_HC_HP
    if "BASE" in ct:
        return CONTRACT_BASE
    return CONTRACT_UNKNOWN
