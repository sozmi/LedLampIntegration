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
    _attr_assumed_state = True
    _attr_has_entity_name = True
    _attr_name = None

    def __init__(self, client) -> None:
        self._client = client
        self._op_lock = asyncio.Lock()
        self._is_on = False
        self._brightness = 255
        self._rgb = (255, 255, 255)

    async def async_turn_on(self, **kwargs) -> None:
        brightness = kwargs.get(ATTR_BRIGHTNESS)
        rgb = kwargs.get(ATTR_RGB_COLOR)

        async with self._op_lock:
            prev = (self._is_on, self._brightness, self._rgb)

            # оптимистичное обновление
            self._is_on = True
            if brightness is not None:
                self._brightness = brightness
            if rgb is not None:
                self._rgb = tuple(rgb)
            self.async_write_ha_state()

            try:
                await self._client.async_turn_on(brightness=brightness, rgb=rgb)
            except HomeAssistantError:
                self._is_on, self._brightness, self._rgb = prev
                self.async_write_ha_state()
                raise
            except Exception as ex:
                self._is_on, self._brightness, self._rgb = prev
                self.async_write_ha_state()
                raise HomeAssistantError(f"Failed to turn on: {ex}") from ex

    async def async_turn_off(self, **kwargs) -> None:
        async with self._op_lock:
            prev = (self._is_on, self._brightness, self._rgb)
            self._is_on = False
            self.async_write_ha_state()

            try:
                await self._client.async_turn_off()
            except HomeAssistantError:
                self._is_on, self._brightness, self._rgb = prev
                self.async_write_ha_state()
                raise
            except Exception as ex:
                self._is_on, self._brightness, self._rgb = prev
                self.async_write_ha_state()
                raise HomeAssistantError(f"Failed to turn off: {ex}") from ex