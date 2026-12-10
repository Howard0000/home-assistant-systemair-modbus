"""Switch platform for Systemair Modbus."""
from __future__ import annotations

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityCategory

from .const import DOMAIN
from .entity import SystemairBaseEntity
from .models.cd4 import LEGACY_GENERATION_CD3, legacy_controller_generation


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities) -> None:
    data = hass.data[DOMAIN][entry.entry_id]
    coordinator = data["coordinator"]
    client = data["client"]
    model = coordinator.model

    entities = []
    if getattr(model, "model_id", None) == "save":
        entities.extend(
            [
                EcoModeSwitch(entry, coordinator, client, model),
                FreeCoolingSwitch(entry, coordinator, client, model),
            ]
        )

    if getattr(model, "model_id", None) == "legacy_cd4":
        entities.extend(
            Cd4DigitalInputSwitch(entry, coordinator, client, model, input_number, model.DIGITAL_INPUT_COILS[input_number])
            for input_number in model.EXPOSED_DIGITAL_INPUTS
        )

    async_add_entities(entities)


class EcoModeSwitch(SystemairBaseEntity, SwitchEntity):
    _attr_entity_category = EntityCategory.CONFIG
    _attr_translation_key = "eco_mode"
    _attr_icon = "mdi:leaf"

    def __init__(self, entry: ConfigEntry, coordinator, client, model) -> None:
        super().__init__(entry, coordinator)
        self._client = client
        self._model = model
        self._attr_unique_id = f"{entry.entry_id}_eco_mode_switch"

    @property
    def is_on(self) -> bool | None:
        raw = self.coordinator.data.get("eco_mode")
        try:
            return int(float(raw or 0)) == 1
        except (TypeError, ValueError):
            return None

    async def async_turn_on(self, **kwargs):
        await self._client.write_register(self._model.ADDR_ECO_MODE, 1)
        await self.coordinator.async_request_refresh()

    async def async_turn_off(self, **kwargs):
        await self._client.write_register(self._model.ADDR_ECO_MODE, 0)
        await self.coordinator.async_request_refresh()


class FreeCoolingSwitch(SystemairBaseEntity, SwitchEntity):
    _attr_entity_category = EntityCategory.CONFIG
    _attr_translation_key = "free_cooling"
    _attr_icon = "mdi:snowflake"

    def __init__(self, entry: ConfigEntry, coordinator, client, model) -> None:
        super().__init__(entry, coordinator)
        self._client = client
        self._model = model
        self._attr_unique_id = f"{entry.entry_id}_free_cooling_switch"

    @property
    def is_on(self) -> bool | None:
        raw = self.coordinator.data.get("free_cooling_enable")
        try:
            return int(float(raw or 0)) == 1
        except (TypeError, ValueError):
            return None

    async def async_turn_on(self, **kwargs):
        await self._client.write_register(self._model.ADDR_FREE_COOLING_ENABLE, 1)
        await self.coordinator.async_request_refresh()

    async def async_turn_off(self, **kwargs):
        await self._client.write_register(self._model.ADDR_FREE_COOLING_ENABLE, 0)
        await self.coordinator.async_request_refresh()


class Cd4DigitalInputSwitch(SystemairBaseEntity, SwitchEntity):
    """Software activation of a CD4 digital input function via FC05 coil write.

    Activation sources are OR-ed on the unit: the function is active if the
    physical input, a wireless input or the Modbus activation holds it, and a
    Modbus write cannot override the other sources. The switch state therefore
    reflects the effective function state (REG_DI_FUNCTIONS), not just the
    Modbus write state. Turning off while another source is active has no
    effect, and the switch reverts to on at the next refresh.
    """

    _attr_icon = "mdi:electric-switch"
    # Rarely used on most installations; users enable the inputs they have
    # wired via the entity registry. Keeps the device page uncluttered.
    _attr_entity_registry_enabled_default = False

    def __init__(self, entry: ConfigEntry, coordinator, client, model, input_number: int, coil: int) -> None:
        super().__init__(entry, coordinator)
        self._client = client
        self._model = model
        self._coil = coil
        # Inputs are numbered 1..7 and map to bits 0..6.
        self._bit = input_number - 1
        self._attr_unique_id = f"{entry.entry_id}_cd4_di{input_number}_activation"
        # DI1-3 are generic (nameless) inputs; DI4/5/7 have functions fixed by
        # the manual and get translated function names.
        self._attr_translation_key = f"cd4_di{input_number}"

    def _bit_set(self, key: str) -> bool | None:
        raw = self.coordinator.data.get(key)
        try:
            return bool(int(float(raw)) & (1 << self._bit))
        except (TypeError, ValueError):
            return None

    @property
    def is_on(self) -> bool | None:
        return self._bit_set("di_effective_state")

    @property
    def extra_state_attributes(self) -> dict[str, bool | None]:
        reported_input = self._bit_set("di_reported_state")
        if legacy_controller_generation(self.coordinator.data) == LEGACY_GENERATION_CD3:
            # CD3 has only REG_DI_ALL. It does not expose separate physical,
            # effective and Modbus-written state like PCU-EC4/CD4 does.
            return {"reported_input": reported_input}
        return {
            "physical_input": reported_input,
            "modbus_activation": self._bit_set("di_modbus_activation"),
        }

    async def async_turn_on(self, **kwargs):
        await self._client.write_coil(self._coil, True)
        await self.coordinator.async_request_refresh()

    async def async_turn_off(self, **kwargs):
        await self._client.write_coil(self._coil, False)
        await self.coordinator.async_request_refresh()
