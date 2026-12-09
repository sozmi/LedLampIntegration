import re
from typing import Any, override

import voluptuous as vol
from homeassistant.components.bluetooth import BluetoothServiceInfoBleak
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult

from .const import DOMAIN
from custom_components.led_lamp_ble.model.protocols import available_protocols, detect_protocol

MAC_RE = re.compile(r"^([0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}$")


def _mac(value: str) -> str:
    value = value.strip().upper()
    if not MAC_RE.match(value):
        raise vol.Invalid("invalid_mac")
    return value.replace("-", ":")


class LedLampBLEConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self) -> None:
        self._discovery_info: BluetoothServiceInfoBleak | None = None
        self._protocol: str | None = None

    @override
    async def async_step_bluetooth(
        self, discovery_info: BluetoothServiceInfoBleak
    ) -> ConfigFlowResult:
        protocol = detect_protocol(discovery_info.name)
        if protocol is None:
            return self.async_abort(reason="unsupported_device")

        await self.async_set_unique_id(discovery_info.address)
        self._abort_if_unique_id_configured()
        self._discovery_info = discovery_info
        self._protocol = protocol
        return await self.async_step_bluetooth_confirm()

    @override
    async def async_step_bluetooth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        assert self._discovery_info is not None
        assert self._protocol is not None

        if user_input is not None:
            return self.async_create_entry(
                title=self._discovery_info.name or self._discovery_info.address,
                data={
                    "address": self._discovery_info.address,
                    "protocol": self._protocol,
                },
            )

        self._set_confirm_only()
        return self.async_show_form(
            step_id="bluetooth_confirm",
            description_placeholders={
                "name": self._discovery_info.name or self._discovery_info.address,
            },
        )

    @override
    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}

        if user_input is not None:
            try:
                address = _mac(user_input["address"])
            except vol.Invalid:
                errors["address"] = "invalid_mac"
            else:
                await self.async_set_unique_id(address, raise_on_progress=False)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=f"LED {address}",
                    data={
                        "address": address,
                        "protocol": user_input["protocol"],
                    },
                )

        protocols = available_protocols()
        user_schema = vol.Schema({
            vol.Required("address"): str,
            vol.Required("protocol", default=protocols[0]): vol.In(protocols),
        })
        return self.async_show_form(
            step_id="user",
            data_schema=user_schema,
            errors=errors,
        )