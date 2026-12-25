<p align="center">
  <img src="custom_components/energy_forecast/brand/icon.png" alt="Dutch Energy Price Forecast icon" width="128">
</p>

# Dutch Energy Price Forecast

🇳🇱 [Nederlandse versie](README.nl.md)

[![Buy Me A Coffee](https://img.shields.io/badge/Buy%20Me%20A%20Coffee-support-ffdd00?logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/roeldie)

A Home Assistant (HACS) integration that forecasts the **dynamic electricity price in the Netherlands 7 days ahead**, including energy tax, supplier markup and VAT. As soon as the real prices are known (the day-ahead auction publishes around 13:00–15:00, or your supplier sensor already has them) **they automatically replace the forecast**. A ready-made dashboard card is included.

> The card, the sensor names and the setup screen follow the language of your Home Assistant (English or Dutch). Other languages fall back to English.

<p align="center">
  <img src="assets/screenshot.png" alt="The dashboard card: current price, a tile per day and a week chart with forecast" width="380"><br>
  <em>Screenshot of the card (dark theme)</em>
</p>

## How it works

| What | Source |
|---|---|
| Real day-ahead spot prices (NL) | [EnergyZero](https://www.energyzero.nl/) (free, no key) |
| Real final prices for today/tomorrow | your own sensor (Tibber or Nord Pool, see below) |
| Weather: wind, sun, temperature | [Open-Meteo](https://open-meteo.com/) (free, no key) |
| Model | Ridge regression trained on ~400 days: hour of day, weekend, wind, solar radiation, temperature, season and the recent price level (gas and CO₂ are implicit in that level) |

- **Today and tomorrow** are not a forecast: they are the real prices from your sensor, or the day-ahead spot price converted to your price.
- **The days after that** are estimated by the model, using the weather forecast for each hour.
- **Replacement:** the integration refreshes every 30 minutes (every 10 minutes after 13:00 until tomorrow's prices are known). Once a day's real prices arrive they replace the estimate.

**Price build-up:** `(spot + supplier markup + energy tax) × (1 + VAT)`. With *auto calibrate* (default) the integration compares this with your real sensor every refresh and corrects the difference, so your supplier markup is picked up automatically. Defaults: energy tax 0.10154 and markup 0.0205 €/kWh excl. VAT. **Check these for your own contract and year.** Everything can be changed later under *Configure*.

## Installation

1. HACS → ⋮ → *Custom repositories* → add `https://github.com/roeldie/Dutch-Energy-Price-Forecast` as category **Integration**.
2. Find *Dutch Energy Price Forecast* in HACS → Download → restart Home Assistant.
3. *Settings → Devices & services → Add integration → Dutch Energy Price Forecast*. Pick your price sensor (optional, see below) and check tax/markup.
4. The first calculation takes 10–30 seconds (it downloads history and trains the model). The sensors become available afterwards.

Without HACS: copy `custom_components/energy_forecast` to your `config/custom_components/` folder and restart.

### Which price sensor?

Choose the sensor whose prices for today and tomorrow you want to follow:

- **Tibber** (core integration): attributes `today` / `tomorrow` with `startsAt` and `total`.
- **Nord Pool** ([`nordpool`](https://github.com/custom-components/nordpool) HACS integration): attributes `raw_today` / `raw_tomorrow` with `start`, `end` and `value`. EUR/kWh and EUR/MWh are detected, also with 15-minute data. Only EUR is supported.
- Any other sensor exposing the same attributes should work too.
- **No sensor at all (no Tibber, no Nord Pool)?** Leave the sensor field empty. The integration then uses only the EnergyZero day-ahead prices (known for today, and for tomorrow once published) and converts them to a consumer price with the energy tax, markup and VAT you entered. Because there is nothing to calibrate against, set the **supplier markup** to what your own contract charges, or the absolute level will be off. You still get the full 7-day forecast and the card; the current price is then per hour instead of per 15 minutes.

The forecast follows the definition of *your* sensor. If your Nord Pool sensor shows only the bare spot price including VAT, the forecast will also be without energy tax and markup. This relies on **auto calibrate** (on by default). Without calibration the forecast is `(spot + markup + tax) × VAT`, which does not match a bare Nord Pool price.
The historical spot prices used to train the model always come from EnergyZero (Netherlands). The Home Assistant core Nord Pool integration (which has no price lists in its attributes) is not supported.

## The dashboard card

The card is loaded by the integration itself, so you do not need to add a resource (hard-refresh the browser once after installing: Ctrl+F5).

*Edit dashboard → Add card → "Dutch Energy Price Forecast"*, or in YAML:

```yaml
type: custom:energy-forecast-card
# entity: sensor.your_forecast_sensor   # optional: the card finds the sensor automatically
title: Electricity price this week                         # optional (default depends on your language)
```

Check the exact entity name under *Settings → Devices & services → Entities*.

The card shows the current price (per 15 minutes if your sensor provides that), the lowest and highest moment of the week, one tile per day (cheap / normal / expensive, with mini bars), a week chart (solid = real prices, dashed + band = forecast with an 80% uncertainty band) and, for the selected day, the hourly prices with the cheapest 3-hour block. It follows your theme (light/dark).

Tip for your **home screen**: put the card at the top of its own "Energy" view, in a *Panel (1 card)* or a full-width section.

## Sensors

| Sensor | Contents |
|---|---|
| `Price now` | price of the current 15-minute slot, or hour (€/kWh) |
| `Average price today` / `tomorrow` | attributes: min, max, level, cheapest / most expensive hour, start of the cheapest 3 hours |
| `Forecast` | week average; attributes `points` (`[ms, price, 0=real/1=forecast, low, high, duration_ms]`), `days`, `quarters` and `accuracy` |

Useful for automations, for example "start the washing machine when `goedkoopste_3_uur_start` is reached".

## Measuring accuracy

The integration stores every forecast and later compares it with the real spot price. Below the week chart you will see something like "1 day ahead ±1.5 ct · 3 days ahead ±2.4 ct". After a few days this gives an honest picture of how well the forecast works in your situation. The history is kept in `.storage/energy_forecast_history.json` (60 days), and the figures are also available as the `accuracy` attribute of the `Forecast` sensor.

## How good is the forecast?

Tested honestly: for every day from late October to mid-December 2026 the model was run as it would have been that afternoon, using the weather forecasts that were available at that moment (Open-Meteo previous runs), and compared with the real prices. Results for 2 to 7 days ahead, on the spot price: the error per hour was about **±5.4 ct/kWh at 2 days to ±6.8 ct/kWh at 7 days ahead** (average ±6.1), and on the daily average about ±5.6 ct/kWh. A naive "same hour last week" estimate scored ±7.2 ct/kWh per hour. Most of the error is in the level of a whole day, not in the shape within the day, so the cheap and expensive hours of a day are usually right even when the level is off. Public holidays (including the Christmas period) are taken into account, and every forecast is mixed for 25% with "same hour, last 7 days", which reduces large misses.

It remains an estimate and gets less certain the further ahead you look; the band in the chart shows that. Use it to see which days are likely cheap or expensive and when the cheap hours are, not to plan to the cent 5–7 days ahead. The model does not know about power plant outages, sudden gas price moves or weather in neighbouring countries.

## Data sources and disclaimer

- Spot prices: [EnergyZero](https://www.energyzero.nl/). This is a public but not officially documented endpoint and may change without notice.
- Weather: [Open-Meteo.com](https://open-meteo.com/), used under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- The forecast is a statistical estimate, not a guarantee and not financial advice.
- This integration is an independent project and is not affiliated with Tibber, Nord Pool, EnergyZero or Open-Meteo.

## Support
If this integration is useful to you, you can [buy me a coffee](https://buymeacoffee.com/roeldie). Thank you!
