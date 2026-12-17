DOMAIN = "energy_forecast"
CONF_ENTITY = "price_entity"
CONF_TAX = "energy_tax_ex_vat"
CONF_VAT = "vat_percent"
CONF_MARKUP = "supplier_markup_ex_vat"
CONF_CALIBRATE = "auto_calibrate"
DEFAULTS = {CONF_ENTITY: "sensor.tibber_prices", CONF_TAX: 0.10154, CONF_VAT: 21.0, CONF_MARKUP: 0.0205,
            CONF_CALIBRATE: True}
VERSION = "1.0.6"
CARD_URL = f"/energy_forecast_static/energy-forecast-card.js?v={VERSION}"
