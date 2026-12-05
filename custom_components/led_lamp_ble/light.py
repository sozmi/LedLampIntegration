import asyncio

from homeassistant.components.light import (
    ATTR_BRIGHTNESS, ATTR_EFFECT, ATTR_RGB_COLOR, EFFECT_OFF,
    ColorMode, LightEntity, LightEntityFeature,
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
    unique_id = entry.unique_id or entry.data["address"]
    async_add_entities([BLELight(client, unique_id, entry.title)])


class BLELight(LightEntity):
    _attr_color_mode = ColorMode.RGB
    _attr_supported_color_modes = {ColorMode.RGB}
    _attr_supported_features = LightEntityFeature.EFFECT
    _attr_assumed_state = True
    _attr_has_entity_name = True
    _attr_name = None
    _attr_translation_key = "ble_light"

    def __init__(self, client, unique_id: str, device_name: str) -> None:
        self._client = client
        self._attr_unique_id = unique_id
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, unique_id)},
            name=device_name,
        )
        self._op_lock = asyncio.Lock()
        self._is_on = False
        self._brightness = 255
        self._rgb = (255, 255, 255)
        self._modes = client.modes
        self._attr_effect_list = [EFFECT_OFF, *self._modes]
        self._attr_effect = EFFECT_OFF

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
        effect = kwargs.get(ATTR_EFFECT)

        async with self._op_lock:
            prev = (
                self._is_on,
                self._brightness,
                self._rgb,
                self._attr_effect,
            )

            # оптимистичное обновление
            self._is_on = True
            if brightness is not None:
                self._brightness = brightness
            if rgb is not None:
                self._rgb = tuple(rgb)

            try:
                if effect is not None and effect != EFFECT_OFF:
                    mode = self._modes.get(effect)
                    if mode is None:
                        raise HomeAssistantError(f"Unknown effect: {effect}")
                    self._attr_effect = effect
                    self.async_write_ha_state()
                    await self._client.async_set_mode(
                        mode, brightness=brightness, rgb=rgb
                    )
                    return

                if effect == EFFECT_OFF or (effect is None and rgb is not None):
                    # явный выход из режима или установка статичного цвета
                    if self._attr_effect not in (None, EFFECT_OFF):
                        rgb = rgb if rgb is not None else self._rgb
                    self._attr_effect = EFFECT_OFF
                    self.async_write_ha_state()
                    await self._client.async_turn_on(
                        brightness=brightness, rgb=rgb
                    )
                    return

                if self._attr_effect not in (None, EFFECT_OFF):
                    # режим уже выбран — сохраняем его и повторно отправляем
                    mode = self._modes[self._attr_effect]
                    self.async_write_ha_state()
                    await self._client.async_set_mode(
                        mode, brightness=brightness
                    )
                    return

                self._attr_effect = EFFECT_OFF
                self.async_write_ha_state()
                await self._client.async_turn_on(
                    brightness=brightness, rgb=rgb
                )
            except HomeAssistantError:
                (
                    self._is_on,
                    self._brightness,
                    self._rgb,
                    self._attr_effect,
                ) = prev
                self.async_write_ha_state()
                raise
            except Exception as ex:
                (
                    self._is_on,
                    self._brightness,
                    self._rgb,
                    self._attr_effect,
                ) = prev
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
