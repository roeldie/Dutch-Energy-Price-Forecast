from __future__ import annotations

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import CONF_CALIBRATE, CONF_ENTITY, CONF_MARKUP, CONF_TAX, CONF_VAT, DEFAULTS, DOMAIN


def _schema(d):
    num = lambda lo, hi, step: selector.NumberSelector(
        selector.NumberSelectorConfig(min=lo, max=hi, step=step, mode=selector.NumberSelectorMode.BOX))
    return vol.Schema({
        vol.Optional(CONF_ENTITY, description={"suggested_value": d.get(CONF_ENTITY) or None}): selector.EntitySelector(
            selector.EntitySelectorConfig(domain="sensor")),
        vol.Required(CONF_TAX, default=d[CONF_TAX]): num(0, 1, "any"),
        vol.Required(CONF_MARKUP, default=d[CONF_MARKUP]): num(-0.2, 0.5, "any"),
        vol.Required(CONF_VAT, default=d[CONF_VAT]): num(0, 50, "any"),
        vol.Required(CONF_CALIBRATE, default=d[CONF_CALIBRATE]): bool,
    })


class ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        if user_input is not None:
            user_input.setdefault(CONF_ENTITY, "")  # empty = EnergyZero only
            return self.async_create_entry(title="Dutch Energy Price Forecast", data=user_input)
        return self.async_show_form(step_id="user", data_schema=_schema(DEFAULTS))

    @staticmethod
    @callback
    def async_get_options_flow(entry):
        return OptionsFlow()


class OptionsFlow(config_entries.OptionsFlow):
    async def async_step_init(self, user_input=None):
        if user_input is not None:
            user_input.setdefault(CONF_ENTITY, "")  # cleared field = EnergyZero only
            return self.async_create_entry(data=user_input)
        cur = {**DEFAULTS, **self.config_entry.data, **self.config_entry.options}
        return self.async_show_form(step_id="init", data_schema=_schema(cur))
