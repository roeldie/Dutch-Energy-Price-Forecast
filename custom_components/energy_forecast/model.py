"""Ridge-regression model: spot price = f(hour, weekday, wind, sun, temperature, recent price level)."""
import math
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import numpy as np

HOUR = 3600
_HOL = {}


def _easter(y):
    a, b, c = y % 19, y // 100, y % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month = (h + l - 7 * m + 114) // 31
    return date(y, month, (h + l - 7 * m + 114) % 31 + 1)


def nl_holidays(y):
    """Dutch public holidays: days on which demand looks like a Sunday."""
    if y not in _HOL:
        e = _easter(y)
        king = date(y, 4, 27) if date(y, 4, 27).weekday() != 6 else date(y, 4, 26)
        _HOL[y] = {date(y, 1, 1), e, e + timedelta(days=1), king, e + timedelta(days=39),
                   e + timedelta(days=49), e + timedelta(days=50), date(y, 12, 25), date(y, 12, 26)}
    return _HOL[y]


class Model:
    def __init__(self, tz, holidays=True):
        self.tz = ZoneInfo(tz)
        self.holidays = holidays
        # share of "same hour, last 7 known days" mixed into every forecast; tuned on real weather-forecast backtests
        self.blend = 0.25
        self.w = None
        self.mu = None
        self.sd = None
        self.sigma = 0.03
        self.mae = None
        self.samples = 0

    # ---- feature building -------------------------------------------------
    def _wx_arrays(self, wx, h0, h1):
        n = h1 - h0 + 1
        arr = np.full((3, n), np.nan)
        for ep, v in wx.items():
            if h0 <= ep <= h1:
                arr[:, ep - h0] = v
        idx = np.arange(n)
        for k in range(3):
            ok = ~np.isnan(arr[k])
            if ok.sum() < 2:
                return None
            arr[k] = np.interp(idx, idx[ok], arr[k][ok])
        ker = np.ones(24)
        norm = np.convolve(np.ones(n), ker, "same")
        roll = lambda a: np.convolve(a, ker, "same") / norm
        return arr[0], arr[1], arr[2], roll(arr[0]), roll(arr[1])

    def _features(self, hours, wxa, h0, levels):
        rows = []
        for ep, lvl in zip(hours, levels):
            dt = datetime.fromtimestamp(ep * HOUR, self.tz)
            i = ep - h0
            wind, rad, temp, wind24, rad24 = (a[i] for a in wxa)
            oh = [0.0] * 24
            oh[dt.hour] = 1.0
            ang = 2 * math.pi * (dt.timetuple().tm_yday / 365.25)
            cm, sm = math.cos(ang), math.sin(ang)
            d = dt.date()
            hol = self.holidays and d in nl_holidays(d.year)
            xmas = 1.0 if self.holidays and ((d.month == 12 and d.day >= 24) or (d.month == 1 and d.day == 1)) else 0.0
            rest = [1.0 if dt.weekday() >= 5 or hol else 0.0, xmas, wind / 10, (wind / 10) ** 2, wind24 / 10, rad / 100,
                    rad24 / 100, temp / 10, lvl * 10, cm, sm, rad / 100 * cm, wind24 / 10 * lvl * 10]
            rows.append(oh + rest + [lvl * 10 * o for o in oh])
        return np.array(rows)

    @staticmethod
    def _level_arrays(spot, h0, h1):
        n = h1 - h0 + 1
        s = np.zeros(n)
        c = np.zeros(n)
        for ep, v in spot.items():
            if h0 <= ep <= h1:
                s[ep - h0] = v
                c[ep - h0] = 1
        return np.concatenate([[0], np.cumsum(s)]), np.concatenate([[0], np.cumsum(c)])

    @staticmethod
    def _level(cs, cc, h0, ep, lag_h):
        b = ep - lag_h - h0
        a = b - 168
        if a < 0:
            return None
        cnt = cc[b] - cc[max(a, 0)]
        if cnt < 100:
            return None
        return (cs[b] - cs[a]) / cnt

    def _ridge(self, X, y, lam=4.0):
        self.mu = X.mean(axis=0)
        self.sd = X.std(axis=0)
        self.mu[:24] = 0
        self.sd[:24] = 1
        self.sd[self.sd < 1e-9] = 1
        Z = (X - self.mu) / self.sd
        A = Z.T @ Z + lam * np.eye(Z.shape[1])
        self.w = np.linalg.solve(A, Z.T @ y)

    def _predict_raw(self, X):
        return ((X - self.mu) / self.sd) @ self.w

    # ---- public -----------------------------------------------------------
    def train(self, spot, wx, train_hours):
        if len(spot) < 24 * 60 or not wx:
            return False
        h_last = max(spot)
        h0 = max(min(spot), h_last - train_hours) - 24
        h1 = max(max(wx), h_last)
        wxa = self._wx_arrays(wx, h0, h1)
        if wxa is None:
            return False
        cs, cc = self._level_arrays(spot, h0, h1)
        hours, lv, ys = [], [], []
        for ep in sorted(spot):
            if ep not in wx or ep < h0 + 24 * 9:
                continue
            lag = (1 + (ep // 24) % 7) * 24  # lag 1..7 days, mimics forecasting up to a week ahead
            lvl = self._level(cs, cc, h0, ep, lag)
            if lvl is None:
                continue
            hours.append(ep)
            lv.append(lvl)
            ys.append(spot[ep])
        if len(hours) < 24 * 45:
            return False
        X = self._features(hours, wxa, h0, lv)
        y = np.array(ys)
        hours = np.array(hours)
        # holdout: last 30 days for honest error estimate
        cut = h_last - 24 * 30
        tr = hours < cut
        if tr.sum() > 24 * 30 and (~tr).sum() > 24 * 7:
            self._ridge(X[tr], y[tr])
            err = self._predict_raw(X[~tr]) - y[~tr]
            self.mae = float(np.abs(err).mean())
            self.sigma = float(err.std())
        self._ridge(X, y)
        self.samples = len(hours)
        self._ctx = (spot, wx)
        return True

    def forecast(self, spot, wx, hours):
        """Predict spot price (EUR/kWh excl VAT) for the given epoch-hours."""
        if self.w is None:
            return {}
        h_last = max(spot)
        h0 = min(min(spot), min(hours)) - 24
        h1 = max(max(wx), max(hours))
        wxa = self._wx_arrays(wx, h0, h1)
        if wxa is None:
            return {}
        cs, cc = self._level_arrays(spot, h0, h1)
        lvl = self._level(cs, cc, h0, h_last + 1, 0)
        if lvl is None:
            return {}
        hs = [h for h in hours if h in wx or h <= h1]
        X = self._features(hs, wxa, h0, [lvl] * len(hs))
        pred = self._predict_raw(X)
        out = {}
        for h, p in zip(hs, pred):
            n = (h - h_last) // 24
            past = [spot[h - 24 * (n + j)] for j in range(1, 8) if h - 24 * (n + j) in spot]
            if past and self.blend:
                p = (1 - self.blend) * p + self.blend * sum(past) / len(past)
            d = max(0.0, (h - h_last) / 24)
            s = self.sigma * (0.8 + 0.07 * d) * 1.28
            out[h] = (float(p), float(p) - s, float(p) + s)
        return out
