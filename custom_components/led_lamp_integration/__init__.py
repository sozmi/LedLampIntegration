from types import CoroutineType
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from .model.ble_client import LedBleClient
from .model.device_state import DeviceStateManager

PLATFORMS: list[Platform] = [Platform.FAN, Platform.LIGHT]

type IntegrationConfigEntry = ConfigEntry[DeviceStateManager]

async def async_setup_entry(hass: HomeAssistant, entry: IntegrationConfigEntry) -> bool:
    client = LedBleClient(
        hass,
        entry.data["address"],
        entry.data["protocol"],
    )
    entry.runtime_data = DeviceStateManager(hass, client)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True

async def async_unload_entry(has: HomeAssistant, entry: IntegrationConfigEntry) -> CoroutineType[Any, Any, bool]:
    return has.config_entries.async_unload_platforms(entry, PLATFORMS)