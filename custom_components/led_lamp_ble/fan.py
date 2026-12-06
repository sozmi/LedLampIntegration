from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.fan import (
    DIRECTION_FORWARD,
    DIRECTION_REVERSE,
    FanEntity,
    FanEntityFeature,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DATA_FAN_ENTITY, DOMAIN

_LOGGER = logging.getLogger(__name__)

# Список доступных пресетов
PRESET_MODES = ["Low", "Medium", "High", "Auto"]

# Соответствие пресетов и процентов скорости
PRESET_TO_PERCENTAGE: dict[str, int] = {
    "Low": 20,
    "Medium": 60,
    "High": 100,
    "Auto": 75,
}


async def async_setup_entry(
    has: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    fan_entity = ModesFan(entry.runtime_data, entry.data["address"])
    has.data.setdefault(DOMAIN, {})[DATA_FAN_ENTITY] = fan_entity
    async_add_entities([fan_entity])


class ModesFan(FanEntity):
    _attr_has_entity_name = True
    _attr_name = "Fan light"
    _attr_speed_count = 100
    _attr_preset_modes = PRESET_MODES
    _attr_assumed_state = True

    def __init__(self, client: LedBleClient, unique_id: str) -> None:
        self._attr_unique_id = unique_id
        self._attr_is_on = False
        self._op_lock = asyncio.Lock()
        self._attr_percentage = 0
        self._attr_preset_mode: str | None = None
        self._attr_current_direction = DIRECTION_FORWARD
        self._client = client
        self._attr_supported_features = (
            FanEntityFeature.SET_SPEED
            | FanEntityFeature.PRESET_MODE
            | FanEntityFeature.DIRECTION
        )

    @property
    def is_on(self) -> bool:
        return self._attr_is_on

    @property
    def percentage(self) -> int | None:
        return self._attr_percentage

    @property
    def preset_mode(self) -> str | None:
        return self._attr_preset_mode

    @property
    def current_direction(self) -> str:
        return self._attr_current_direction

    async def async_set_percentage(self, percentage: int) -> None:
        if percentage < 0 or percentage > 100:
            return

        if percentage == 0:
            self._attr_is_on = False
            self._attr_percentage = percentage
            self._attr_preset_mode = None

            # await self._api.turn_off()
        else:
            self._attr_is_on = True
            self._attr_percentage = percentage
            self._attr_preset_mode = None
            # await self._api.set_speed(percentage)

        self.async_write_ha_state()

    async def async_set_preset_mode(self, preset_mode: str) -> None:
        """Установка пресета вентилятора."""
        if preset_mode not in PRESET_MODES:
            _LOGGER.warning(
                "Неизвестный пресет: '%s'. Доступные пресеты: %s",
                preset_mode,
                ", ".join(PRESET_MODES),
            )
            return

        self._attr_preset_mode = preset_mode
        self._attr_percentage = PRESET_TO_PERCENTAGE.get(preset_mode, 50)
        self._attr_is_on = True
        _LOGGER.debug(
            "Выбран пресет '%s', скорость установлена на %s%%",
            preset_mode,
            self._attr_percentage,
        )
        # await self._api.set_speed(self._attr_percentage)
        # await self._api.set_preset(preset_mode)

        self.async_write_ha_state()

    async def async_set_direction(self, direction: str) -> None:
        """Установка направления вращения вентилятора."""
        if direction not in (DIRECTION_FORWARD, DIRECTION_REVERSE):
            _LOGGER.warning(
                "Недопустимое направление: '%s'. "
                "Допустимые значения: '%s' или '%s'",
                direction,
                DIRECTION_FORWARD,
                DIRECTION_REVERSE,
            )
            return

        self._attr_current_direction = direction
        _LOGGER.debug("Направление вращения изменено на '%s'", direction)
        # await self._api.set_direction(direction)
        self.async_write_ha_state()

    async def async_turn_on(
        self,
        percentage: int | None = None,
        preset_mode: str | None = None,
        **kwargs: Any,
    ) -> None:
        """Включение вентилятора."""
        if preset_mode is not None:
            await self.async_set_preset_mode(preset_mode)
            return

        if percentage is not None:
            await self.async_set_percentage(percentage)
            return

        # Если параметры не переданы, включаем на последней или средней скорости
        speed = self._attr_percentage or 50
        _LOGGER.debug(
            "Вентилятор включается без явно указанных параметров. "
            "Используется скорость %s%%",
            speed,
        )
        await self.async_set_percentage(speed)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Выключение вентилятора."""

        _LOGGER.debug("Вентилятор выключен")

        async with self._op_lock:
            prev = (self._attr_is_on, self._attr_percentage, self._attr_preset_mode)
            self._attr_is_on = False
            self._attr_percentage = 0
            self._attr_preset_mode = None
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