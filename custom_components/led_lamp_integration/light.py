from typing import override

from . import IntegrationConfigEntry
from .entity import DeviceEntity

from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.components.light import (
    ATTR_BRIGHTNESS, ATTR_EFFECT, ATTR_RGB_COLOR, EFFECT_OFF,
    ColorMode, LightEntity, LightEntityFeature,
)

async def async_setup_entry(
    hass: HomeAssistant,
    entry: IntegrationConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    address = entry.data["address"]
    async_add_entities([
        BLELight(
            entry,
            entity_unique_id=f"{address}_light",
            device_id=entry.entry_id,
            device_name=entry.title,
        ),
    ])

class BLELight(DeviceEntity, LightEntity):
    _attr_color_mode = ColorMode.RGB
    _attr_supported_color_modes = {ColorMode.RGB}
    _attr_supported_features = LightEntityFeature.EFFECT
    _attr_assumed_state = True
    _attr_has_entity_name = True
    _attr_name = None

    def __init__(
            self,
            entry: IntegrationConfigEntry,
            entity_unique_id: str,
            device_id: str,
            device_name: str,
    ) -> None:
        super().__init__(entry, entity_unique_id, device_id, device_name)

    @property
    def effect(self) -> str | None:
        return self._manager.state.preset_mode

    @property
    def effect_list(self) -> list[str]:
        return [EFFECT_OFF, *self._manager.preset_modes]

    @property
    def is_on(self) -> bool:
        return self._manager.state.light_on

    @property
    def brightness(self) -> int:
        return self._manager.state.light_brightness

    @property
    def rgb_color(self) -> tuple[int, int, int]:
        return self._manager.state.light_rgb

    @override
    async def async_turn_on(self, **kwargs) -> None:
        brightness = kwargs.get(ATTR_BRIGHTNESS)
        rgb = kwargs.get(ATTR_RGB_COLOR)
        effect = kwargs.get(ATTR_EFFECT)
        await self._manager.async_turn_on(brightness=brightness, rgb=rgb, mode=effect)

    @override
    async def async_turn_off(self, **kwargs) -> None:
        await self._manager.async_turn_off()