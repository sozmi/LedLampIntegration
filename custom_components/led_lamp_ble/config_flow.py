import re
import voluptuous as vol
from typing import Any, override
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.components.bluetooth import BluetoothServiceInfoBleak
import homeassistant.helpers.config_validation as cv

from .const import DOMAIN

MAC_RE = re.compile(r"^([0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}$")
def _mac(value: str) -> str:
    value = value.strip().upper()
    if not MAC_RE.match(value):
        raise vol.Invalid("invalid_mac")
    return value.replace("-", ":")

class LedLampBLEConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    @override
    async def async_step_bluetooth(self, discovery_info: BluetoothServiceInfoBleak):
        await self.async_set_unique_id(discovery_info.address)
        self._abort_if_unique_id_configured()
        return self.async_create_entry(
            title=discovery_info.name,
            data={"address": discovery_info.address}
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
