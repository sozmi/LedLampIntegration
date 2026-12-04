import asyncio
import logging
from homeassistant.exceptions import HomeAssistantError
from homeassistant.components.light import LightEntity, ColorMode, ATTR_BRIGHTNESS, ATTR_RGB_COLOR
from homeassistant.components.bluetooth import async_ble_device_from_address
from bleak_retry_connector import establish_connection, BleakClientWithServiceCache
from .protocols import leddmx00 as dmx00
from .const import CHAR_UUID, SERVICE_UUID

_LOGGER = logging.getLogger(__name__)

async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([MyBLELight(entry.data["address"])])
async def async_send(client, char, cmd):
    await client.write_gatt_char(char, cmd, response=False)
def _get_characteristic(client):
    service = client.services.get_service(SERVICE_UUID)
    if service is None:
        raise HomeAssistantError(f"Service {SERVICE_UUID} not found")
    char = service.get_characteristic(CHAR_UUID)
    if char is None:
        raise HomeAssistantError(f"Characteristic {CHAR_UUID} not found")
    return char

class MyBLELight(LightEntity):
    _attr_color_mode = ColorMode.RGB
    _attr_supported_color_modes = {ColorMode.RGB}
    _attr_has_entity_name = True

    def __init__(self, address: str):
        self._address = address
        self._attr_unique_id = address
        self._attr_name = f"BLE Light {address}"
        self._is_on = False
        self._brightness = 255
        self._rgb = (255, 255, 255)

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
        try:
            device = async_ble_device_from_address(self.hass, self._address, connectable=True)
            if device is None:
                raise HomeAssistantError(f"Device {self._address} not found.")
            client = await establish_connection(BleakClientWithServiceCache, device, self.name)
            char = _get_characteristic(client)
            await async_send(client, char, dmx00.on())
            _LOGGER.debug("Send ON")
            if ATTR_BRIGHTNESS in kwargs:
                await asyncio.sleep(0.1)
                await async_send(client, char, dmx00.brightness(kwargs[ATTR_BRIGHTNESS]))
            if ATTR_RGB_COLOR in kwargs:
                await asyncio.sleep(0.1)
                await async_send(client, char, dmx00.rgb(*kwargs[ATTR_RGB_COLOR]))
            await client.disconnect()
        except Exception as ex:
            _LOGGER.exception("BLE command failed")
            raise HomeAssistantError("No send command: %s", ex) from ex
        self._is_on = True
        if ATTR_BRIGHTNESS in kwargs:
            self._brightness = kwargs[ATTR_BRIGHTNESS]
        if ATTR_RGB_COLOR in kwargs:
            self._rgb = kwargs[ATTR_RGB_COLOR]
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs):
        self._is_on = False
        try:
            device = async_ble_device_from_address(self.hass, self._address, connectable=True)
            if device is None:
                raise HomeAssistantError(f"Device {self._address} not found.")
            client = await establish_connection(BleakClientWithServiceCache, device, self.name)
            char = _get_characteristic(client)
            await async_send(client, char, dmx00.off())
            await client.disconnect()
        except Exception as ex:
            _LOGGER.exception("BLE command failed")
            raise HomeAssistantError("No send command: %s", ex) from ex
        self.async_write_ha_state()