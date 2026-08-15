"""Sensor platform for Sicame D2L."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    UnitOfElectricCurrent,
    UnitOfEnergy,
    UnitOfPower,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo, EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import (
    ATTR_BASE,
    ATTR_BBRHCJR,
    ATTR_BBRHCJW,
    ATTR_BBRHPJR,
    ATTR_BBRHPJW,
    ATTR_EAIT,
    ATTR_HP,
    ATTR_IINST1,
    ATTR_IINST2,
    ATTR_IINST3,
    ATTR_ISOUSC,
    CONF_COUNTER,
    CONTRACT_BASE,
    CONTRACT_EJP,
    CONTRACT_HC_HP,
    CONTRACT_TEMPO,
    DOMAIN,
    VOLTAGE,
    classify_contract_type,
)
from .coordinator import SicameD2LDataUpdateCoordinator


def _energy_sensor_specs(
    contract_type: str | None,
) -> list[tuple[str, str, str]]:
    """Return (sensor_key, name, unique_id_suffix) for energy indexes.

    The composite fields (baseHchcEjphnBbrhcjb / hchpEjphpmBbrhpjb) map to
    different indexes depending on the subscribed contract type.
    """
    category = classify_contract_type(contract_type)

    if category == CONTRACT_TEMPO:
        return [
            (ATTR_BASE, "Index Tempo Heures Creuses Jours Bleus", "bbrhcjb"),
            (ATTR_HP, "Index Tempo Heures Pleines Jours Bleus", "bbrhpjb"),
            (ATTR_BBRHCJW, "Index Tempo Heures Creuses Jours Blancs", "bbrhcjw"),
            (ATTR_BBRHPJW, "Index Tempo Heures Pleines Jours Blancs", "bbrhpjw"),
            (ATTR_BBRHCJR, "Index Tempo Heures Creuses Jours Rouges", "bbrhcjr"),
            (ATTR_BBRHPJR, "Index Tempo Heures Pleines Jours Rouges", "bbrhpjr"),
        ]
    if category == CONTRACT_EJP:
        return [
            (ATTR_BASE, "Index EJP Heures Normales", "ejphn"),
            (ATTR_HP, "Index EJP Heures de Pointe Mobile", "ejphpm"),
        ]
    if category == CONTRACT_HC_HP:
        return [
            (ATTR_BASE, "Index Heures Creuses", "hchc"),
            (ATTR_HP, "Index Heures Pleines", "hchp"),
        ]
    if category == CONTRACT_BASE:
        return [
            (ATTR_BASE, "Index Base", "base"),
        ]
    # Unknown contract type: expose the two main composite fields.
    return [
        (ATTR_BASE, "Index Principal", "base"),
        (ATTR_HP, "Index Secondaire", "hp"),
    ]


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Sicame D2L sensors."""
    coordinator: SicameD2LDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]

    contract_type = coordinator.contract_type

    module_id = coordinator.module_id
    module_label = coordinator.module_label
    counter = entry.data.get(CONF_COUNTER)

    device_info = DeviceInfo(
        identifiers={(DOMAIN, str(module_id))},
        name=module_label,
        manufacturer="Sicame",
        model="D2L",
        serial_number=str(counter) if counter else None,
    )

    entities: list[SensorEntity] = []

    energy_sensor_specs = _energy_sensor_specs(contract_type)

    for sensor_key, sensor_name, unique_id_suffix in energy_sensor_specs:
        entities.append(
            SicameD2LEnergySensor(
                coordinator=coordinator,
                sensor_key=sensor_key,
                sensor_name=sensor_name,
                unique_id_suffix=unique_id_suffix,
                device_info=device_info,
            )
        )

    entities.append(
        SicameD2LTotalEnergySensor(
            coordinator=coordinator,
            sensor_keys=[key for key, _, _ in energy_sensor_specs],
            device_info=device_info,
        )
    )

    entities.append(
        SicameD2LEnergySensor(
            coordinator=coordinator,
            sensor_key=ATTR_EAIT,
            sensor_name="Énergie active injectée",
            unique_id_suffix="eait",
            device_info=device_info,
        )
    )

    for sensor_key, sensor_name, unique_id_suffix in (
        (ATTR_IINST1, "Intensité Phase 1", "iinst1"),
        (ATTR_IINST2, "Intensité Phase 2", "iinst2"),
        (ATTR_IINST3, "Intensité Phase 3", "iinst3"),
    ):
        entities.append(
            SicameD2LCurrentSensor(
                coordinator=coordinator,
                sensor_key=sensor_key,
                sensor_name=sensor_name,
                unique_id_suffix=unique_id_suffix,
                device_info=device_info,
            )
        )

    for sensor_key, sensor_name, unique_id_suffix in (
        (ATTR_IINST1, "Puissance Phase 1", "power_p1"),
        (ATTR_IINST2, "Puissance Phase 2", "power_p2"),
        (ATTR_IINST3, "Puissance Phase 3", "power_p3"),
    ):
        entities.append(
            SicameD2LPowerSensor(
                coordinator=coordinator,
                sensor_key=sensor_key,
                sensor_name=sensor_name,
                unique_id_suffix=unique_id_suffix,
                device_info=device_info,
            )
        )

    entities.append(
        SicameD2LTotalPowerSensor(
            coordinator=coordinator,
            sensor_name="Puissance totale",
            unique_id_suffix="power_total",
            device_info=device_info,
        )
    )

    entities.append(
        SicameD2LSubscribedIntensitySensor(
            coordinator=coordinator,
            device_info=device_info,
        )
    )

    entities.append(
        SicameD2LContractTypeSensor(
            coordinator=coordinator,
            device_info=device_info,
        )
    )

    async_add_entities(entities)


class SicameD2LBaseSensor(CoordinatorEntity[SicameD2LDataUpdateCoordinator], SensorEntity):
    """Base sensor for Sicame D2L."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: SicameD2LDataUpdateCoordinator,
        sensor_name: str,
        unique_id_suffix: str,
        device_info: DeviceInfo,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self._attr_name = sensor_name
        self._attr_unique_id = f"sicame_d2l_{coordinator.module_id}_{unique_id_suffix}"
        self._attr_device_info = device_info

    @property
    def _indexes(self) -> dict[str, Any]:
        """Return the indexes dict, safely."""
        if self.coordinator.data is None:
            return {}
        return self.coordinator.data.get("indexes", {})

    @property
    def _currents(self) -> dict[str, Any]:
        """Return the currents dict, safely."""
        if self.coordinator.data is None:
            return {}
        return self.coordinator.data.get("currents", {})

    @property
    def _state(self) -> dict[str, Any]:
        """Return the state dict, safely."""
        if self.coordinator.data is None:
            return {}
        return self.coordinator.data.get("state", {})


class SicameD2LEnergySensor(SicameD2LBaseSensor):
    """Energy sensor for Sicame D2L (for energy dashboard)."""

    _attr_device_class = SensorDeviceClass.ENERGY
    _attr_state_class = SensorStateClass.TOTAL_INCREASING
    _attr_native_unit_of_measurement = UnitOfEnergy.WATT_HOUR

    def __init__(
        self,
        coordinator: SicameD2LDataUpdateCoordinator,
        sensor_key: str,
        sensor_name: str,
        unique_id_suffix: str,
        device_info: DeviceInfo,
    ) -> None:
        """Initialize the energy sensor."""
        super().__init__(coordinator, sensor_name, unique_id_suffix, device_info)
        self._sensor_key = sensor_key

    @property
    def native_value(self) -> int | None:
        """Return the sensor value."""
        value = self._indexes.get(self._sensor_key)
        if value is not None:
            return int(value)
        return None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return extra attributes."""
        attrs: dict[str, Any] = {}
        horloge = self._indexes.get("horloge")
        if horloge:
            attrs["horloge"] = horloge
        compteur = self._indexes.get("compteur")
        if compteur:
            attrs["compteur"] = compteur
        return attrs


class SicameD2LTotalEnergySensor(SicameD2LBaseSensor):
    """Total energy sensor summing all contract indexes (for energy dashboard)."""

    _attr_device_class = SensorDeviceClass.ENERGY
    _attr_state_class = SensorStateClass.TOTAL_INCREASING
    _attr_native_unit_of_measurement = UnitOfEnergy.WATT_HOUR

    def __init__(
        self,
        coordinator: SicameD2LDataUpdateCoordinator,
        sensor_keys: list[str],
        device_info: DeviceInfo,
    ) -> None:
        """Initialize the total energy sensor."""
        super().__init__(
            coordinator,
            "Consommation totale",
            "total",
            device_info,
        )
        self._sensor_keys = sensor_keys

    @property
    def native_value(self) -> int | None:
        """Return the sum of the relevant energy indexes."""
        total: int | None = None
        for key in self._sensor_keys:
            value = self._indexes.get(key)
            if value is not None:
                total = (total or 0) + int(value)
        return total


class SicameD2LCurrentSensor(SicameD2LBaseSensor):
    """Current sensor for Sicame D2L."""

    _attr_device_class = SensorDeviceClass.CURRENT
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfElectricCurrent.AMPERE

    def __init__(
        self,
        coordinator: SicameD2LDataUpdateCoordinator,
        sensor_key: str,
        sensor_name: str,
        unique_id_suffix: str,
        device_info: DeviceInfo,
    ) -> None:
        """Initialize the current sensor."""
        super().__init__(coordinator, sensor_name, unique_id_suffix, device_info)
        self._sensor_key = sensor_key

    @property
    def native_value(self) -> int | None:
        """Return the sensor value."""
        value = self._currents.get(self._sensor_key)
        if value is not None:
            return int(value)
        return None


class SicameD2LPowerSensor(SicameD2LBaseSensor):
    """Power sensor for Sicame D2L (calculated from current)."""

    _attr_device_class = SensorDeviceClass.POWER
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfPower.WATT

    def __init__(
        self,
        coordinator: SicameD2LDataUpdateCoordinator,
        sensor_key: str,
        sensor_name: str,
        unique_id_suffix: str,
        device_info: DeviceInfo,
    ) -> None:
        """Initialize the power sensor."""
        super().__init__(coordinator, sensor_name, unique_id_suffix, device_info)
        self._sensor_key = sensor_key

    @property
    def native_value(self) -> int | None:
        """Return the sensor value (P = U x I)."""
        current = self._currents.get(self._sensor_key)
        if current is not None:
            return int(current) * VOLTAGE
        return None


class SicameD2LTotalPowerSensor(SicameD2LBaseSensor):
    """Total power sensor for Sicame D2L."""

    _attr_device_class = SensorDeviceClass.POWER
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfPower.WATT

    @property
    def native_value(self) -> int | None:
        """Return the total power (sum of all phases)."""
        total = 0
        has_value = False
        for key in (ATTR_IINST1, ATTR_IINST2, ATTR_IINST3):
            value = self._currents.get(key)
            if value is not None:
                total += int(value) * VOLTAGE
                has_value = True
        if has_value:
            return total
        return None


class SicameD2LSubscribedIntensitySensor(SicameD2LBaseSensor):
    """Subscribed intensity sensor for Sicame D2L."""

    _attr_device_class = SensorDeviceClass.CURRENT
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfElectricCurrent.AMPERE
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(
        self,
        coordinator: SicameD2LDataUpdateCoordinator,
        device_info: DeviceInfo,
    ) -> None:
        """Initialize the subscribed intensity sensor."""
        super().__init__(
            coordinator,
            "Intensité souscrite",
            "isousc",
            device_info,
        )

    @property
    def native_value(self) -> int | None:
        """Return the sensor value."""
        value = self._state.get(ATTR_ISOUSC)
        if value is not None:
            return int(value)
        return None


class SicameD2LContractTypeSensor(SicameD2LBaseSensor):
    """Contract type sensor for Sicame D2L."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:file-document-outline"

    def __init__(
        self,
        coordinator: SicameD2LDataUpdateCoordinator,
        device_info: DeviceInfo,
    ) -> None:
        """Initialize the contract type sensor."""
        super().__init__(
            coordinator,
            "Type de contrat",
            "contract_type",
            device_info,
        )

    @property
    def native_value(self) -> str | None:
        """Return the sensor value."""
        return self.coordinator.contract_type
