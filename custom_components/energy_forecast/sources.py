"""Data sources: EnergyZero (NL day-ahead spot prices) and Open-Meteo (weather)."""
import json
import os
import urllib.request
from datetime import datetime, timedelta, timezone

HOUR = 3600


def http_json(url, headers=None, data=None, timeout=40):
    req = urllib.request.Request(url, headers={"User-Agent": "energy-forecast-addon", **(headers or {})}, data=data)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        body = r.read()
        return json.loads(body) if body else None


def _iso(ep_hour):
    return datetime.fromtimestamp(ep_hour * HOUR, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def fetch_spot(cache_path, start_h, end_h):
    """Spot prices excl. VAT in EUR/kWh, keyed by epoch-hour (UTC). Cached on disk."""
    cache = {}
    if os.path.exists(cache_path):
        try:
            cache = {int(k): v for k, v in json.load(open(cache_path)).items()}
        except Exception:
            cache = {}
    now_h = int(datetime.now(timezone.utc).timestamp() // HOUR)
    # Past data is final: only re-fetch the last 3 days (and the future) when we already have a cache.
    frm = start_h if not cache else max(start_h, now_h - 72)
    cur = frm
    while cur < end_h:
        nxt = min(cur + 24 * 28, end_h)
        url = ("https://api.energyzero.nl/v1/energyprices?fromDate=%s&tillDate=%s&interval=4&usageType=1&inclBtw=false"
               % (_iso(cur), _iso(nxt)))
        try:
            for p in http_json(url).get("Prices", []):
                t = datetime.fromisoformat(p["readingDate"].replace("Z", "+00:00"))
                cache[int(t.timestamp() // HOUR)] = float(p["price"])
        except Exception as e:  # keep going with what we have
            print("EnergyZero fetch failed:", e, flush=True)
            break
        cur = nxt
    try:
        json.dump(cache, open(cache_path, "w"))
    except Exception:
        pass
    return cache


def fetch_weather(lat, lon, start_h, with_forecast=True):
    """Hourly wind (m/s @100m), shortwave radiation (W/m2), temperature (C), keyed by epoch-hour."""
    out = {}
    vars_ = "wind_speed_100m,shortwave_radiation,temperature_2m"

    def merge(js):
        h = js["hourly"]
        for i, ts in enumerate(h["time"]):
            ep = int(datetime.fromisoformat(ts).replace(tzinfo=timezone.utc).timestamp() // HOUR)
            w, r, t = h["wind_speed_100m"][i], h["shortwave_radiation"][i], h["temperature_2m"][i]
            if w is None or r is None or t is None:
                continue
            out[ep] = (float(w), float(r), float(t))

    today = datetime.now(timezone.utc).date()
    arch_end = today - timedelta(days=8)
    start = datetime.fromtimestamp(start_h * HOUR, timezone.utc).date()
    if start < arch_end:
        url = ("https://archive-api.open-meteo.com/v1/archive?latitude=%.3f&longitude=%.3f&start_date=%s&end_date=%s"
               "&hourly=%s&wind_speed_unit=ms&timezone=UTC" % (lat, lon, start, arch_end, vars_))
        try:
            merge(http_json(url, timeout=90))
        except Exception as e:
            print("Open-Meteo archive failed:", e, flush=True)
    if with_forecast:
        url = ("https://api.open-meteo.com/v1/forecast?latitude=%.3f&longitude=%.3f&hourly=%s&wind_speed_unit=ms"
               "&past_days=10&forecast_days=9&timezone=UTC" % (lat, lon, vars_))
        try:
            merge(http_json(url))
        except Exception as e:
            print("Open-Meteo forecast failed:", e, flush=True)
    return out
