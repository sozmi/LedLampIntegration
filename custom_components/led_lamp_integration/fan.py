from __future__ import annotations
from typing import Any, override

from homeassistant.components.fan import (
    FanEntity,
    FanEntityFeature, ATTR_DIRECTION,
)
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import IntegrationConfigEntry
from .entity import DeviceEntity

PRESET_MODES = ["Low", "Medium", "High", "Auto"]
PRESET_TO_PERCENTAGE: dict[str, int] = {
    "Low": 20,
    "Medium": 60,
    "High": 100,
    "Auto": 75,
}

async def async_setup_entry(
    hass: HomeAssistant,
    entry: IntegrationConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    address = entry.data["address"]
    async_add_entities([
        SpeedFan(
            entry,
            entity_unique_id=f"{address}_mode",
            device_id=entry.entry_id,
            device_name=entry.title,
            name="mode",
        ),
        SpeedFan(
            entry,
            entity_unique_id=f"{address}_custom",
            device_id=entry.entry_id,
            device_name=entry.title,
            name="custom",
        ),
    ])


class SpeedFan(DeviceEntity, FanEntity):
    _attr_has_entity_name = True
    _attr_speed_count = 100
    _attr_preset_modes = PRESET_MODES
    _attr_assumed_state = True
    _attr_supported_features = (
            FanEntityFeature.SET_SPEED
            | FanEntityFeature.PRESET_MODE
            | FanEntityFeature.DIRECTION
            | FanEntityFeature.TURN_ON
            | FanEntityFeature.TURN_OFF
    )

    def __init__(
        self,
        entry: IntegrationConfigEntry,
        entity_unique_id: str,
        device_id: str,
        device_name: str,
        *,
        name: str,
    ) -> None:
        super().__init__(entry, entity_unique_id, device_id, device_name)
        self._attr_translation_key = name

    @property
    def is_on(self) -> bool:
        return self._manager.state.mode_play

    @property
    def percentage(self) -> int | None:
        return self._manager.state.speed

    @property
    def preset_mode(self) -> str | None:
        return self._manager.state.speed_preset_mode

    @property
    def current_direction(self) -> str:
        return self._manager.state.direction

    @override
    async def async_turn_on(
            self,
            percentage: int | None = None,
            preset_mode: str | None = None,
            **kwargs: Any,
    ) -> None:
        direction: str | None = kwargs.get(ATTR_DIRECTION)

        if preset_mode is not None:
            percentage = PRESET_TO_PERCENTAGE[preset_mode]

        if percentage is not None and not 0 <= percentage <= 100:
            raise HomeAssistantError(f"Invalid percentage: {percentage}")

        await self._manager.async_play_mode(
            speed=percentage,
            preset_mode=preset_mode,
            direction=direction,
        )

    @override
    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._manager.async_pause_mode()

    @override
    async def async_set_percentage(self, percentage: int) -> None:
        if not 0 <= percentage <= 100:
            raise HomeAssistantError(f"Invalid percentage: {percentage}")
        if percentage == 0:
            await self.async_turn_off()
            return
        await self._manager.async_set_speed(percentage)

    @override
    async def async_set_direction(self, direction: str) -> None:
        await self._manager.async_set_direction(direction)

    @override
    async def async_set_preset_mode(self, preset_mode: str) -> None:
        percentage = PRESET_TO_PERCENTAGE[preset_mode]
        await self._manager.async_set_speed_preset_mode(preset_mode, percentage)
