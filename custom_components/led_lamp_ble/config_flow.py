import re
import voluptuous as vol
from typing import Any, override
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.components.bluetooth import BluetoothServiceInfoBleak

from .const import DOMAIN

MAC_RE = re.compile(r"^([0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}$")
def _mac(value: str) -> str:
    value = value.strip().upper()
    if not MAC_RE.match(value):
        raise vol.Invalid("invalid_mac")
    return value.replace("-", ":")

class LedLampBLEConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self):
        self._discovery_info = None

    @override
    async def async_step_bluetooth(
            self, discovery_info: BluetoothServiceInfoBleak):
        await self.async_set_unique_id(discovery_info.address)
        self._abort_if_unique_id_configured()
        self._discovery_info = discovery_info
        return await self.async_step_bluetooth_confirm()
        
    @override
    async def async_step_bluetooth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Подтверждение обнаружения пользователем."""
        assert self._discovery_info is not None

        if user_input is not None:
            # Пользователь подтвердил добавление — создаем запись
            return self.async_create_entry(
                title=self._discovery_info.name,
                data={"address": self._discovery_info.address},
            )

        # Показываем пользователю форму для подтверждения
        self._set_confirm_only()
        placeholders = {"name": self._discovery_info.name}
        return self.async_show_form(
            step_id="bluetooth_confirm",
            description_placeholders=placeholders,
        )
    @override
    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}

        if user_input is not None:
            try:
                address = _mac(user_input["address"])  # валидация и нормализация здесь
            except vol.Invalid:
                errors["address"] = "invalid_mac"
            else:
                await self.async_set_unique_id(address, raise_on_progress=False)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=f"LED {address}",
                    data={"address": address},
                )

        user_schema = vol.Schema({
            vol.Required("address"): str,
        })
        return self.async_show_form(
            step_id="user",
            data_schema=user_schema,
            errors=errors
        )
