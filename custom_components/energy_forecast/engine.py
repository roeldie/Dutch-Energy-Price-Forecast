"""Blocking computation: actual prices + model forecast -> one 8-day series (runs in an executor)."""
import json
import os
import statistics
import time
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from . import pricing
from .model import Model
from .sources import HOUR, fetch_spot, fetch_weather

DAY_NL = ["ma", "di", "wo", "do", "vr", "za", "zo"]
DAY_NL_LONG = ["Maandag", "Dinsdag", "Woensdag", "Donderdag", "Vrijdag", "Zaterdag", "Zondag"]


def _ts(t):
    return t if isinstance(t, datetime) else datetime.fromisoformat(str(t))


def sensor_entries(attrs):
    """Prices from a supplier/market sensor -> {start_ts_seconds: (price, duration_s)}.

    Understands Tibber-style lists (today/tomorrow: startsAt,total) and the Nord Pool HACS integration
    (raw_today/raw_tomorrow: start,end,value; value in EUR/kWh or EUR/MWh).
    """
    mwh = "MWh" in str(attrs.get("unit") or attrs.get("unit_of_measurement") or "")
    out = {}
    for key in ("yesterday", "today", "tomorrow", "raw_yesterday", "raw_today", "raw_tomorrow"):
        items = []
        for e in attrs.get(key) or []:
            if not isinstance(e, dict):
                continue  # plain number lists (Nord Pool 'today') carry no timestamps
            try:
                t = e.get("startsAt") or e.get("start_time") or e.get("start")
                v = e.get("total", e.get("price", e.get("value")))
                if t is None or v is None:
                    continue
                start = int(_ts(t).timestamp())
                span = int(_ts(e["end"]).timestamp()) - start if e.get("end") else None
                items.append((start, float(v) / (1000 if mwh else 1), span))
            except Exception:
                continue
        items.sort()
        guess = 900 if any(b[0] - a[0] == 900 for a, b in zip(items, items[1:])) else 3600
        for ts, v, span in items:
            dur = guess if not span else (900 if span <= 900 else 3600 if span >= 3600 else span)
            out[ts] = (v, dur)
    return out


def hourly_means(entries):
    acc = {}
    for ts, (v, _d) in entries.items():
        acc.setdefault(ts // HOUR, []).append(v)
    return {h: sum(v) / len(v) for h, v in acc.items()}


class Engine:
    def __init__(self, cfg, data_dir):
        self.cfg = cfg
        self.dir = data_dir
        self.tz = ZoneInfo(cfg["tz"])
        self.model = Model(cfg["tz"])
        self.trained_at = 0
        self.offset = 0.0
        self._wx = {}
        self._hist_path = data_dir + "/energy_forecast_history.json"
        try:
            self.hist = {int(k): v for k, v in json.load(open(self._hist_path)).items()}
        except Exception:
            self.hist = {}

    def _record_and_score(self, fc, spot, now_h):
        """Remember the first forecast made per target hour and lead time; score them against real prices."""
        for h, (mid, _lo, _hi) in fc.items():
            lead = str((h - now_h) // 24 + 1)
            self.hist.setdefault(h, {}).setdefault(lead, round(mid, 5))
        for h in [h for h in self.hist if h < now_h - 24 * 60]:
            del self.hist[h]
        try:
            tmp = self._hist_path + ".tmp"
            json.dump({str(k): v for k, v in self.hist.items()}, open(tmp, "w"))
            os.replace(tmp, self._hist_path)
        except Exception:
            pass
        by = {}
        for h, leads in self.hist.items():
            if h in spot:
                for lead, pred in leads.items():
                    by.setdefault(int(lead), []).append(pred - spot[h])
        out = {}
        for lead, errs in sorted(by.items()):
            if len(errs) >= 24:
                out[str(lead)] = {"n": len(errs), "mae_ct": round(100 * sum(abs(e) for e in errs) / len(errs), 2),
                                  "bias_ct": round(100 * sum(errs) / len(errs), 2)}
        return out

    def refresh(self, sensor_attrs):
        cfg = self.cfg
        now = datetime.now(timezone.utc)
        now_h = int(now.timestamp() // HOUR)
        day0 = now.astimezone(self.tz).replace(hour=0, minute=0, second=0, microsecond=0)
        first_h = int(day0.timestamp() // HOUR)
        last_h = int((day0 + timedelta(days=8)).timestamp() // HOUR) - 1  # today + 7 days
        train_h = cfg["training_days"] * 24

        spot = fetch_spot(self.dir + "/energy_forecast_spot.json", now_h - train_h - 24 * 10, last_h + 1)
        if not spot:
            raise RuntimeError("Geen beursprijzen kunnen ophalen (EnergyZero)")
        if time.time() - self.trained_at > 12 * 3600 or self.model.w is None:
            self._wx = fetch_weather(cfg["latitude"], cfg["longitude"], now_h - train_h - 24 * 10)
            if self.model.train(spot, self._wx, train_h):
                self.trained_at = time.time()
        else:
            self._wx.update(fetch_weather(cfg["latitude"], cfg["longitude"], now_h, True))
        wx = self._wx

        entries = sensor_entries(sensor_attrs or {})
        sensor = hourly_means(entries)
        if cfg["auto_calibrate"]:
            diffs = [p - pricing.consumer(spot[h], cfg) for h, p in sensor.items() if h in spot]
            if len(diffs) >= 12:
                off = statistics.median(diffs)
                if abs(off) < 0.3:
                    self.offset = off

        hours = list(range(first_h, last_h + 1))
        need = [h for h in hours if h not in spot and h not in sensor]
        fc = self.model.forecast(spot, wx, need) if need else {}
        c = lambda s: pricing.consumer(s, cfg, self.offset)

        accuracy = self._record_and_score(fc, spot, now_h) if fc else {}
        pts = []
        for h in hours:
            hs = h * HOUR
            mine = [(ts, *entries[ts]) for ts in range(hs, hs + HOUR, 900) if ts in entries]
            covered = sum(d for _, _, d in mine) >= HOUR or (mine and mine[0][2] == HOUR)
            if mine and covered:  # real supplier prices; hourly mean for the charts
                pts.append([hs * 1000, round(sum(v for _, v, _ in mine) / len(mine), 4), 0, None, None, HOUR * 1000])
            elif h in spot:
                pts.append([hs * 1000, round(c(spot[h]), 4), 0, None, None, HOUR * 1000])
            elif h in fc:
                mid, lo_, hi_ = fc[h]
                pts.append([hs * 1000, round(c(mid), 4), 1, round(c(lo_), 4), round(c(hi_), 4), HOUR * 1000])
            # point format: [start_ms, price, 0=actual/1=forecast, low, high, duration_ms]

        quarters = sorted([ts * 1000, round(v, 4)] for ts, (v, d) in entries.items()
                          if d == 900 and ts >= first_h * HOUR)  # 15-min prices, only for the live price
        tomorrow = int((day0 + timedelta(days=1)).timestamp() * 1000)
        return {
            "points": pts,
            "quarters": quarters,
            "accuracy": accuracy,
            "days": self._days(pts),
            "tz": cfg["tz"],
            "model_mae": self.model.mae,
            "model_samples": self.model.samples,
            "offset": round(self.offset, 4),
            "tomorrow_known": any(x[2] == 0 and x[0] >= tomorrow for x in pts),
            "generated": int(time.time() * 1000),
        }

    def _days(self, pts):
        # expand to a uniform 15-minute grid: (start_ms, price, kind)
        by = {}
        for x in pts:
            for k in range(max(1, x[5] // 900000)):
                t = x[0] + k * 900000
                by.setdefault(datetime.fromtimestamp(t / 1000, self.tz).date(), []).append((t, x[1], x[2]))
        days = []
        for date, items in sorted(by.items()):
            ps = [x[1] for x in items]
            avg = sum(ps) / len(ps)
            imin = min(range(len(ps)), key=ps.__getitem__)
            imax = max(range(len(ps)), key=ps.__getitem__)
            best3 = None
            if len(ps) >= 12:
                i3 = min(range(len(ps) - 11), key=lambda i: sum(ps[i:i + 12]))
                best3 = {"t": items[i3][0], "avg": round(sum(ps[i3:i3 + 12]) / 12, 4)}
            days.append({
                "date": date.isoformat(), "dow": DAY_NL[date.weekday()], "dow_long": DAY_NL_LONG[date.weekday()],
                "avg": round(avg, 4), "min": round(ps[imin], 4), "max": round(ps[imax], 4),
                "min_t": items[imin][0], "max_t": items[imax][0], "best3": best3,
                "actual_share": round(sum(1 for x in items if x[2] == 0) / len(items), 2),
            })
        if days:
            wk = sum(d["avg"] for d in days) / len(days)
            for d in days:
                r = d["avg"] / wk - 1 if wk else 0
                d["level"] = "cheap" if r < -0.07 else "expensive" if r > 0.07 else "normal"
        return days
