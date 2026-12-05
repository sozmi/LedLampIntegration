from homeassistant.components.light import (
    ATTR_BRIGHTNESS, ATTR_RGB_COLOR, ColorMode, LightEntity,
)
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo

from .ble_client import LedBleClient
from .const import DOMAIN


async def async_setup_entry(hass, entry, async_add_entities):
    client = LedBleClient(
        hass,
        entry.data["address"],
        entry.data["protocol"]
    )
    async_add_entities([BLELight(client)])


class BLELight(LightEntity):
    _attr_color_mode = ColorMode.RGB
    _attr_supported_color_modes = {ColorMode.RGB}
    _attr_has_entity_name = True
    _attr_name = None

    def __init__(self, client: LedBleClient) -> None:
        self._client = client
        self._attr_unique_id = client._address
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, client._address)},
            name="BLE Light",
        )
        self._is_on = False
        self._brightness = 255
        self._rgb = (255, 255, 255)

    @property
    def is_on(self) -> bool:
        return self._is_on

    @property
    def brightness(self) -> int:
        return self._brightness

    @property
    def rgb_color(self) -> tuple[int, int, int]:
        return self._rgb

    async def async_turn_on(self, **kwargs) -> None:
        brightness = kwargs.get(ATTR_BRIGHTNESS)
        rgb = kwargs.get(ATTR_RGB_COLOR)
        self._is_on = True
        self.async_write_ha_state()
        try:
            await self._client.async_turn_on(brightness=brightness, rgb=rgb)
        except HomeAssistantError:
            self._is_on = False
            self.async_write_ha_state()
            raise
        except Exception as ex:
            self._is_on = False
            self.async_write_ha_state()
            raise HomeAssistantError(f"Failed to turn on: {ex}") from ex

        if brightness is not None:
            self._brightness = brightness
        if rgb is not None:
            self._rgb = tuple(rgb)
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs) -> None:
        self._is_on = False
        self.async_write_ha_state()
        try:
            await self._client.async_turn_off()
        except HomeAssistantError:
            self._is_on = True
            self.async_write_ha_state()
            raise
        except Exception as ex:
            self._is_on = True
            self.async_write_ha_state()
            raise HomeAssistantError(f"Failed to turn off: {ex}") from ex