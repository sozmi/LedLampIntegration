import asyncio
from dataclasses import dataclass
from dataclasses import replace

from homeassistant.components.fan import DIRECTION_FORWARD
from homeassistant.components.light import EFFECT_OFF
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.dispatcher import async_dispatcher_send

from const import SIGNAL_DEVICE_UPDATED
from legacy.leddmx0 import mode_play
from model.ble_client import LedBleClient


@dataclass
class DeviceState:
    speed_preset_mode: str | None = None

    speed: int = 0
    direction: str = DIRECTION_FORWARD

    light_on: bool = False
    light_brightness: int = 0
    light_rgb = (255, 255, 255)

    preset_mode: str | None = None
    mode_play: bool = True


class DeviceStateManager:

    def __init__(self, has: HomeAssistant, api: LedBleClient) -> None:
        self.has = has
        self._api = api
        self.state = DeviceState()
        self._lock = asyncio.Lock()

    @callback
    def _notify(self) -> None:
        async_dispatcher_send(self.has, SIGNAL_DEVICE_UPDATED)

    @property
    def preset_modes(self):
        return self._api.modes

    async def async_turn_on(self, brightness=None, rgb=None, mode=None):
        async with self._lock:
            previous = replace(self.state)
            self.state.light_on = True
            if brightness is not None:
                self.state.light_brightness = brightness
            if rgb is not None:
                self.state.light_rgb = rgb
            if mode is not None:
                self.state.preset_mode = mode
            self._notify()
            try:
                await self._api.async_turn_on(brightness=brightness, rgb=rgb)
                if mode not in (None, EFFECT_OFF):
                    await self._api.async_set_mode(mode=mode)

            except Exception as err:
                self.state = previous
                self._notify()
                raise HomeAssistantError(f"BLE command failed: {err}") from err

    async def async_turn_off(self):
        async with self._lock:
            previous = replace(self.state)
            self.state.light_on = False
            try:
                await self._api.async_turn_off()
            except HomeAssistantError:
                self.state = previous
                self._notify()
                raise
            except Exception as ex:
                self.state = previous
                self._notify()
                raise HomeAssistantError(f"Failed to turn off: {ex}") from ex

    async def async_play_mode(self, speed, preset_mode, direction):
        async with self._lock:
            previous = replace(self.state)
            self.state.mode_play = True
            try:
                await self._api.async_play_mode()
                if speed is not None and preset_mode is None:
                    await self.async_unsafe_set_speed(speed)
                else:
                    await self.async_unsafe_set_speed_preset_mode(speed, preset_mode)
                if direction is not None:
                    await self.async_unsafe_set_direction(direction)

            except HomeAssistantError:
                self.state = previous
                self._notify()
                raise
            except Exception as ex:
                self.state = previous
                self._notify()
                raise HomeAssistantError(f"Failed to play on: {ex}") from ex

    async def async_pause_mode(self):
        async with self._lock:
            previous = replace(self.state)
            self.state.mode_play = False
            try:
                await self._api.async_pause_mode()

            except HomeAssistantError:
                self.state = previous
                self._notify()
                raise
            except Exception as ex:
                self.state = previous
                self._notify()
                raise HomeAssistantError(f"Failed to play on: {ex}") from ex

    async def async_set_speed(self, speed):
        async with self._lock:
            await self.async_unsafe_set_speed(speed)

    async def async_set_direction(self, direction):
        async with self._lock:
            await self.async_unsafe_set_direction(direction)

    async def async_set_speed_preset_mode(self, speed, preset_mode):
        async with self._lock:
            await self.async_unsafe_set_speed_preset_mode(speed, preset_mode)

    async def async_unsafe_set_direction(self, direction):
        previous = replace(self.state)
        self.state.direction = direction
        self._notify()
        try:
            if direction is DIRECTION_FORWARD:
                await self._api.async_direction_forward()
            else:
                await self._api.async_direction_reverse()
        except HomeAssistantError:
            self.state = previous
            self._notify()
            raise
        except Exception as ex:
            self.state = previous
            self._notify()
            raise HomeAssistantError(f"Failed set direction: {ex}") from ex

    async def async_unsafe_set_speed(self, speed):
        await self.async_unsafe_set_speed_preset_mode(speed, None)

    async def async_unsafe_set_speed_preset_mode(self, speed, preset_mode):
        previous = replace(self.state)
        self.state.speed = speed
        self.state.speed_preset_mode = preset_mode
        self._notify()
        try:
            await self._api.async_speed(speed)
        except HomeAssistantError:
            self.state = previous
            self._notify()
            raise
        except Exception as ex:
            self.state = previous
            self._notify()
            raise HomeAssistantError(f"Failed set speed: {ex}") from ex