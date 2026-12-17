from __future__ import annotations

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN

UNIT = "EUR/kWh"


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback):
    c = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([NowSensor(c, entry), ForecastSensor(c, entry), DaySensor(c, entry, 0), DaySensor(c, entry, 1)])


class Base(CoordinatorEntity, SensorEntity):
    _attr_has_entity_name = True
    _attr_native_unit_of_measurement = UNIT
    _attr_suggested_display_precision = 3

    def __init__(self, coordinator, entry, key, name):
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_name = name
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, entry.entry_id)}, name="Dutch Energy Price Forecast",
                                            entry_type=DeviceEntryType.SERVICE)

    @property
    def available(self):
        return self.coordinator.data is not None


class NowSensor(Base):
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, c, entry):
        super().__init__(c, entry, "now", "Prijs nu")

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        # move to the next 15-minute price without waiting for the 30-minute refresh
        self.async_on_remove(async_track_time_change(
            self.hass, lambda _now: self.async_write_ha_state(), minute=[0, 15, 30, 45], second=1))

    @property
    def native_value(self):
        p = self.coordinator.point_now()
        return p[1] if p else None

    @property
    def extra_state_attributes(self):
        p = self.coordinator.point_now()
        return {"definitief": p[2] == 0} if p else {}


class DaySensor(Base):
    def __init__(self, c, entry, idx):
        super().__init__(c, entry, f"day{idx}", "Gemiddelde prijs vandaag" if idx == 0 else "Gemiddelde prijs morgen")
        self.idx = idx

    @property
    def _day(self):
        d = (self.coordinator.data or {}).get("days") or []
        return d[self.idx] if len(d) > self.idx else None

    @property
    def native_value(self):
        return self._day["avg"] if self._day else None

    @property
    def extra_state_attributes(self):
        d = self._day
        if not d:
            return {}
        return {"min": d["min"], "max": d["max"], "niveau": d["level"], "datum": d["date"],
                "definitief_aandeel": d["actual_share"],
                "goedkoopste_uur": d["min_t"] // 1000, "duurste_uur": d["max_t"] // 1000,
                "goedkoopste_3_uur_start": d["best3"]["t"] // 1000 if d["best3"] else None}


class ForecastSensor(Base):
    """State = week average; attributes hold the whole series for the card."""
    _unrecorded_attributes = frozenset({"points", "days", "quarters"})

    def __init__(self, c, entry):
        super().__init__(c, entry, "forecast", "Voorspelling")

    @property
    def native_value(self):
        d = (self.coordinator.data or {}).get("days") or []
        return round(sum(x["avg"] for x in d) / len(d), 4) if d else None

    @property
    def extra_state_attributes(self):
        d = self.coordinator.data
        if not d:
            return {}
        return {"points": d["points"], "days": d["days"], "tz": d["tz"], "model_mae": d["model_mae"],
                "offset": d["offset"], "generated": d["generated"], "quarters": d.get("quarters", []),
                "accuracy": d.get("accuracy", {})}
