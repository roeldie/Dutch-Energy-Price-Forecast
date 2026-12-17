"""Spot price (EUR/kWh excl. VAT) -> consumer price incl. energy tax, supplier markup and VAT."""


def consumer(spot, cfg, offset=0.0):
    return (spot + cfg["supplier_markup_ex_vat"] + cfg["energy_tax_ex_vat"]) * (1 + cfg["vat_percent"] / 100) + offset


def to_spot(price, cfg, offset=0.0):
    return (price - offset) / (1 + cfg["vat_percent"] / 100) - cfg["supplier_markup_ex_vat"] - cfg["energy_tax_ex_vat"]
