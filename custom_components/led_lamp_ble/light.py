import asyncio
import logging
from homeassistant.exceptions import HomeAssistantError
from homeassistant.components.light import LightEntity, ColorMode, ATTR_BRIGHTNESS, ATTR_RGB_COLOR
from homeassistant.components.bluetooth import async_ble_device_from_address
from homeassistant.helpers.device_registry import DeviceInfo
from bleak_retry_connector import establish_connection, BleakClientWithServiceCache
from .protocols import leddmx00 as dmx00
from .const import DOMAIN, CHAR_UUID

_LOGGER = logging.getLogger(__name__)

async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([BLELight(entry.data["address"])])

async def async_send(client, cmd):
    await client.write_gatt_char(CHAR_UUID, cmd, response=False)

class BLELight(LightEntity):
    _attr_color_mode = ColorMode.RGB
    _attr_supported_color_modes = {ColorMode.RGB}
    _attr_has_entity_name = True

    def __init__(self, address: str):
        self._address = address
        self._attr_unique_id = address
        self._attr_name = "BLE Light"
        self._is_on = False
        self._brightness = 255
        self._rgb = (255, 255, 255)
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, address)},
        )

    @property
    def is_on(self):
        return self._is_on

    @property
    def brightness(self):
        return self._brightness

    @property
    def rgb_color(self):
        return self._rgb

    async def async_turn_on(self, **kwargs):
        """
        Command to turn on the light.
        :param kwargs:
        ATTR_BRIGHTNESS - int
        ATTR_RGB_COLOR - [int, int, int]
        """
        self._is_on = True
        if ATTR_BRIGHTNESS in kwargs:
            self._brightness = kwargs[ATTR_BRIGHTNESS]
        if ATTR_RGB_COLOR in kwargs:
            self._rgb = kwargs[ATTR_RGB_COLOR]
        self.async_write_ha_state()
        device = async_ble_device_from_address(self.hass, self._address, connectable=True)
        if device is None:
            raise HomeAssistantError(f"Device {self._address} not found.")
        try:
            client = await establish_connection(BleakClientWithServiceCache, device, self.name)
            _LOGGER.debug("Send ON")
            await async_send(client, dmx00.on())
            if ATTR_BRIGHTNESS in kwargs:
                await asyncio.sleep(0.1)
                _LOGGER.debug("Send set brightness")
                await async_send(client, dmx00.brightness(kwargs[ATTR_BRIGHTNESS]))
            if ATTR_RGB_COLOR in kwargs:
                _LOGGER.debug("Send set rgb color")
                await asyncio.sleep(0.1)
                await async_send(client, dmx00.rgb(*kwargs[ATTR_RGB_COLOR]))
            await client.disconnect()
        except Exception as ex:
            _LOGGER.exception("BLE command failed")
            self._is_on = False
            self.async_write_ha_state()
            raise HomeAssistantError("No send command: %s", ex) from ex

    async def async_turn_off(self, **kwargs):
        """
        Command to turn off the light.
        :param kwargs: unknown
        """
        self._is_on = False
        self.async_write_ha_state()
        device = async_ble_device_from_address(self.hass, self._address, connectable=True)
        if device is None:
            raise HomeAssistantError(f"Device {self._address} not found.")
        try:
            client = await establish_connection(BleakClientWithServiceCache, device, self.name)
            _LOGGER.debug("Send OFF")
            await async_send(client, dmx00.off())
            await client.disconnect()
        except Exception as ex:
            self._is_on = True
            self.async_write_ha_state()
            _LOGGER.exception("BLE command failed")
            raise HomeAssistantError("No send command: %s", ex) from ex