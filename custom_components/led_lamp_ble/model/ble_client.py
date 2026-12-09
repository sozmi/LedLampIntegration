import asyncio
import logging
from contextlib import asynccontextmanager
from functools import cached_property
from typing import AsyncIterator, Awaitable, Callable

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.components.bluetooth import async_ble_device_from_address
from bleak_retry_connector import establish_connection, BleakClientWithServiceCache

from custom_components.led_lamp_ble.const import CHAR_UUID
from custom_components.led_lamp_ble.model.protocols import load_protocol
from custom_components.led_lamp_ble.model.protocols.base import Protocol

_LOGGER = logging.getLogger(__name__)

SendFn = Callable[[bytes], Awaitable[None]]
_CMD_PAUSE = 0.1  # пауза между командами в одной сессии, секунды


class LedBleClient:
    """Владеет транспортом и жизненным циклом BLE-соединения."""

    def __init__(self, has: HomeAssistant, address: str, protocol_name: str) -> None:
        self._has = has
        self._address = address
        self.protocol_name = protocol_name
        self._lock = asyncio.Lock()

    @cached_property
    def _protocol(self) -> Protocol:
        return load_protocol(self.protocol_name)

    @asynccontextmanager
    async def session(self) -> AsyncIterator[SendFn]:
        """Одно подключение на всю последовательность команд."""
        device = async_ble_device_from_address(
            self._has, self._address, connectable=True
        )
        if device is None:
            raise HomeAssistantError(f"Device {self._address} not found")

        async with self._lock:
            client = None
            try:
                client = await establish_connection(
                    BleakClientWithServiceCache, device, self._address
                )

                async def send(cmd: bytes) -> None:
                    await client.write_gatt_char(CHAR_UUID, cmd, response=False)

                yield send
            finally:
                if client is not None:
                    await client.disconnect()

    async def async_send(self, cmd: bytes) -> None:
        """Одна команда — одна сессия. Не дублируем connect/disconnect."""
        async with self.session() as send:
            await send(cmd)

    async def async_turn_on(
        self,
        *,
        brightness: int | None = None,
        rgb: tuple[int, int, int] | None = None,
    ) -> None:
        """Включить, опционально яркость и цвет — всё в одном соединении."""
        async with self.session() as send:
            await send(self._protocol.on())
            if brightness is not None:
                await asyncio.sleep(_CMD_PAUSE)
                await send(self._protocol.set_brightness(brightness))
            if rgb is not None:
                await asyncio.sleep(_CMD_PAUSE)
                await send(self._protocol.set_rgb(*rgb))

    async def async_turn_off(self) -> None:
        await self.async_send(self._protocol.off())

    @property
    def modes(self) -> dict[str, int]:
        """Доступные режимы: ключ -> индекс команды."""
        return self._protocol.modes()

    async def async_set_mode(self, mode: int) -> None:
        """Включить светильник, применить яркость/цвет и запустить режим."""
        async with self.session() as send:
            await asyncio.sleep(_CMD_PAUSE)
            await send(self._protocol.set_mode(mode))

    async def async_play_mode(self):
        async with self.session() as send:
            await asyncio.sleep(_CMD_PAUSE)
            await send(self._protocol.play_mode())

    async def async_direction_forward(self):
        async with self.session() as send:
            await asyncio.sleep(_CMD_PAUSE)
            await send(self._protocol.forward())

    async def async_direction_reverse(self):
        async with self.session() as send:
            await asyncio.sleep(_CMD_PAUSE)
            await send(self._protocol.reverse())

    async def async_speed(self, speed):
        pass

    async def async_pause_mode(self):
        async with self.session() as send:
            await asyncio.sleep(_CMD_PAUSE)
            await send(self._protocol.pause_mode())
