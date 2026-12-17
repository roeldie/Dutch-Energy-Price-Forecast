from __future__ import annotations

import logging
from datetime import datetime, timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .const import CONF_CALIBRATE, CONF_ENTITY, CONF_MARKUP, CONF_TAX, CONF_VAT, DEFAULTS, DOMAIN

_LOGGER = logging.getLogger(__name__)
SLOW, FAST = timedelta(minutes=30), timedelta(minutes=10)


class PriceCoordinator(DataUpdateCoordinator):
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry):
        super().__init__(hass, _LOGGER, name=DOMAIN, update_interval=SLOW)
        o = {**DEFAULTS, **entry.data, **entry.options}
        self.entity_id_src = o.get(CONF_ENTITY) or ""
        cfg = {
            "price_entity": self.entity_id_src, "energy_tax_ex_vat": float(o[CONF_TAX]),
            "vat_percent": float(o[CONF_VAT]), "supplier_markup_ex_vat": float(o[CONF_MARKUP]),
            "auto_calibrate": bool(o[CONF_CALIBRATE]), "training_days": 400,
            "latitude": hass.config.latitude, "longitude": hass.config.longitude, "tz": hass.config.time_zone,
        }
        self._cfg = cfg
        self.engine = None

    async def _async_update_data(self):
        st = self.hass.states.get(self.entity_id_src) if self.entity_id_src else None
        attrs = dict(st.attributes) if st else {}
        try:
            if self.engine is None:  # imports numpy; do it off the event loop
                self.engine = await self.hass.async_add_executor_job(self._make_engine)
            data = await self.hass.async_add_executor_job(self.engine.refresh, attrs)
        except Exception as err:
            raise UpdateFailed(str(err)) from err
        late = dt_util.now().hour >= 13 and not data["tomorrow_known"]
        self.update_interval = FAST if late else SLOW
        return data

    def _make_engine(self):
        from .engine import Engine
        return Engine(self._cfg, self.hass.config.path(".storage"))

    def point_now(self):
        """Current price: 15-min value when the supplier sensor provides it, else the hourly point."""
        if not self.data:
            return None
        now = dt_util.utcnow().timestamp() * 1000
        for q in self.data.get("quarters", []):
            if q[0] <= now < q[0] + 900_000:
                return [q[0], q[1], 0, None, None, 900_000]
        for x in self.data["points"]:
            if x[0] <= now < x[0] + x[5]:
                return x
        return None
