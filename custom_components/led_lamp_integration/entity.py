from . import IntegrationConfigEntry
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.restore_state import RestoreEntity
from homeassistant.helpers.entity import Entity
from homeassistant.core import callback

from .const import DOMAIN
from .model.device_state import SIGNAL_DEVICE_UPDATED, DeviceStateManager


class DeviceEntity(Entity, RestoreEntity):
    def __init__(
        self,
        entry: IntegrationConfigEntry,
        entity_unique_id: str,
        device_id: str,
        device_name: str,
    ) -> None:
        self._entry = entry
        self._attr_unique_id = entity_unique_id
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, device_id)},
            name=device_name,
        )

    @property
    def _manager(self) -> DeviceStateManager:
        return self._entry.runtime_data

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(
            async_dispatcher_connect(
                self.hass, SIGNAL_DEVICE_UPDATED, self._handle_update
            )
        )
        await self._async_restore_state()

    @callback
    def _handle_update(self) -> None:
        self.async_write_ha_state()

    async def _async_restore_state(self) -> None:
        pass