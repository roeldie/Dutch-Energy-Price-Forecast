/* Dutch Energy Price Forecast card \u2013 served by the energy_forecast integration. */
const NS = "http://www.w3.org/2000/svg";
const TR = {
  nl: { title: "Stroomprijs komende week", loading: "Prijzen worden berekend\u2026 (eerste keer duurt even)", nosensor: "Sensor niet gevonden of nog niet beschikbaar. Controleer de integratie en de 'entity'-regel (of haal die weg).",
    final: "Definitief", fc: "Voorspeld", next: "volgend", quarter: "kwartier", hour: "uur", weekAvg: "Gem. week", lowest: "Laagste", highest: "Hoogste",
    hint: "Beweeg over de grafiek voor details", legFinal: "Definitief", legFc: "Voorspelling", legBand: "Onzekerheid 80%",
    tagFinal: "def.", tagPart: "deels", tagFc: "voorsp.", today: "Vandaag", tomorrow: "Morgen", todayLc: "vandaag",
    cheap: "Goedkoop", normal: "Normaal", expensive: "Duur",
    accNone: "Nauwkeurigheid wordt gemeten: na een paar dagen zie je hier hoe ver de voorspelling ernaast zat.", accHead: "Gemeten afwijking van de voorspelling (beursprijs)",
    day: "dag", days: "dagen", ahead: "vooruit", dayFinal: "definitieve prijzen", dayPart: "deels definitief", dayFc: "voorspelling", perQuarter: "(per kwartier)",
    hovFc: "voorspeld", hovFinal: "definitief", plan3: "Goedkoopste 3 uur", avg: "gem.", cheapest: "Goedkoopste moment", priciest: "Duurste moment",
    desc: "Stroomprijs komende 7 dagen: echt + voorspeld" },
  en: { title: "Electricity price this week", loading: "Calculating prices\u2026 (the first run takes a moment)", nosensor: "Sensor not found or not available yet. Check the integration and the 'entity' line (or remove it).",
    final: "Final", fc: "Forecast", next: "next", quarter: "quarter-hour", hour: "hour", weekAvg: "Week avg", lowest: "Lowest", highest: "Highest",
    hint: "Hover over the chart for details", legFinal: "Final", legFc: "Forecast", legBand: "Uncertainty 80%",
    tagFinal: "final", tagPart: "part", tagFc: "fcst", today: "Today", tomorrow: "Tomorrow", todayLc: "today",
    cheap: "Cheap", normal: "Normal", expensive: "Expensive",
    accNone: "Accuracy is being measured: after a few days you will see here how far off the forecast was.", accHead: "Measured forecast error (spot price)",
    day: "day", days: "days", ahead: "ahead", dayFinal: "final prices", dayPart: "partly final", dayFc: "forecast", perQuarter: "(per quarter-hour)",
    hovFc: "forecast", hovFinal: "final", plan3: "Cheapest 3 hours", avg: "avg.", cheapest: "Cheapest moment", priciest: "Priciest moment",
    desc: "Electricity price for the next 7 days: real + forecast" },
};
let LANG = "nl";
const eur = v => { const x = v.toFixed(3); return LANG === "nl" ? x.replace(".", ",") : x; };
const CSS = `
:host{--cheap:#1fa86a;--norm:#3b82c4;--exp:#e8682a;--fc:#8b6cf0}
ha-card{padding:16px;overflow:hidden}
.top{display:flex;flex-wrap:wrap;gap:12px 24px;align-items:flex-end;justify-content:space-between}
.title{font-size:13px;color:var(--secondary-text-color)}
.now{font-size:44px;font-weight:700;letter-spacing:-1px;line-height:1.05;color:var(--primary-text-color)}
.now small{font-size:15px;font-weight:500;color:var(--secondary-text-color);margin-left:4px}
.sub{font-size:13px;color:var(--secondary-text-color)}
.facts{display:flex;gap:20px}.facts div{font-size:12px;color:var(--secondary-text-color)}.facts b{display:block;font-size:18px;color:var(--primary-text-color)}
.days{display:grid;grid-template-columns:repeat(auto-fit,minmax(92px,1fr));gap:8px;margin:14px 0 10px}
.day{border-radius:12px;padding:8px 9px 7px;cursor:pointer;background:var(--secondary-background-color,rgba(127,127,127,.1));border-top:3px solid var(--c);position:relative;transition:transform .12s}
.day.sel{outline:2px solid var(--c);transform:translateY(-1px)}
.day.cheap{--c:var(--cheap)}.day.normal{--c:var(--norm)}.day.expensive{--c:var(--exp)}
.day .dn{gap:4px;font-size:12px;font-weight:600;color:var(--primary-text-color);display:flex;justify-content:space-between}
.day .dn i{font-style:normal;font-size:9px;font-weight:600;color:var(--secondary-text-color);text-transform:uppercase}
.day .av{font-size:20px;font-weight:700;color:var(--primary-text-color);margin:1px 0}
.day .lv{font-size:10px;font-weight:700;color:var(--c)}
.spark{display:flex;align-items:flex-end;height:22px;gap:0;margin-top:5px}
.spark b.h{box-shadow:inset -1px 0 0 var(--secondary-background-color,#222)}.spark b{flex:1;min-width:0;background:var(--c);border-radius:1px 1px 0 0;opacity:.85}.spark b.f{opacity:.35}
svg{width:100%;display:block;touch-action:pan-y;user-select:none}
.info{min-height:18px;font-size:12px;color:var(--secondary-text-color);margin:2px 0 6px}
.info b{color:var(--primary-text-color)}
.legend{display:flex;gap:14px;flex-wrap:wrap;font-size:11px;color:var(--secondary-text-color);margin:4px 0 10px}
.legend span:before{content:"";display:inline-block;width:16px;height:3px;border-radius:2px;background:var(--lc);margin-right:5px;vertical-align:middle}
.plan{display:flex;gap:10px;flex-wrap:wrap;margin-top:6px}
.plan div{flex:1 1 110px;background:var(--secondary-background-color,rgba(127,127,127,.1));border-radius:10px;padding:8px 10px;font-size:12px;color:var(--secondary-text-color)}
.plan b{display:block;font-size:15px;color:var(--primary-text-color)}
.msg{padding:20px;text-align:center;color:var(--secondary-text-color)}
`;
function el(n, a, p, t) { const e = document.createElementNS(NS, n); for (const k in a) e.setAttribute(k, a[k]); if (t != null) e.textContent = t; p && p.appendChild(e); return e; }

class EnergyForecastCard extends HTMLElement {
  constructor() { super(); this.attachShadow({ mode: "open" }); this.sel = 0; this._key = ""; }
  connectedCallback() {
    this._tm = setInterval(() => { const k = Math.floor(Date.now() / 900000); if (this.st && k !== this._k) { this._k = k; this.render(); } }, 20000);
  }
  disconnectedCallback() { clearInterval(this._tm); }
  setConfig(c) { this.config = { ...c }; this._key = ""; }
  get t() { return TR[LANG]; }
  get loc() { return LANG === "nl" ? "nl-NL" : "en-GB"; }
  wd(date, w) { const x = new Intl.DateTimeFormat(this.loc, { timeZone: "UTC", weekday: w }).format(new Date(date + "T12:00:00Z")); return w === "long" ? x.charAt(0).toUpperCase() + x.slice(1) : x; }
  getCardSize() { return 7; }
  static getStubConfig(hass) {
    const e = Object.keys(hass.states).find(k => hass.states[k].attributes && hass.states[k].attributes.points && hass.states[k].attributes.days);
    return { entity: e || "sensor.energie_prijsvoorspelling_voorspelling" };
  }
  set hass(h) {
    this._hass = h;
    LANG = String(h.language || (h.locale && h.locale.language) || "en").toLowerCase().startsWith("nl") ? "nl" : "en";
    // use the configured entity; if it does not exist (typo, renamed), look for the forecast sensor ourselves
    let st = this.config && this.config.entity ? h.states[this.config.entity] : null;
    if (!st) {
      const id = Object.keys(h.states).find(k => h.states[k].attributes && h.states[k].attributes.points && h.states[k].attributes.days);
      st = id ? h.states[id] : null;
    }
    const key = (st ? st.attributes.generated + "|" + st.state : "none") + "|" + LANG;
    if (key === this._key) return;
    this._key = key; this.st = st; this.render();
  }
  hh(t) { return new Intl.DateTimeFormat(this.loc, { timeZone: this.tz, hour: "2-digit", minute: "2-digit" }).format(new Date(t)); }
  dayPts(d) { return this.pts.filter(p => new Date(p[0]).toLocaleDateString("sv-SE", { timeZone: this.tz }) === d.date); }
  render() {
    const r = this.shadowRoot, t = this.t;
    if (!this.st || !this.st.attributes.points || !this.st.attributes.points.length) {
      r.innerHTML = `<style>${CSS}</style><ha-card><div class="msg">${this.st ? t.loading : t.nosensor}</div></ha-card>`; return;
    }
    const a = this.st.attributes; this.pts = a.points; this.days = a.days; this.tz = a.tz;
    if (this.sel >= this.days.length) this.sel = 0;
    const now = Date.now(), Q = a.quarters || [], qc = Q.find(q => q[0] <= now && now < q[0] + 900000), qn = Q.find(q => q[0] > now);
    const cur = qc ? [qc[0], qc[1], 0, null, null, 900000] : this.pts.find(p => p[0] <= now && now < p[0] + p[5]);
    const nxt = qc && qn ? [qn[0], qn[1], 0, null, null, 900000] : this.pts.find(p => p[0] > now);
    const mn = this.days.reduce((x, d) => d.min < x.min ? d : x), mx = this.days.reduce((x, d) => d.max > x.max ? d : x);
    const wk = this.days.reduce((s, d) => s + d.avg, 0) / this.days.length;
    const wd = x => new Intl.DateTimeFormat(this.loc, { timeZone: this.tz, weekday: "short" }).format(new Date(x));
    r.innerHTML = `<style>${CSS}</style><ha-card>
    <div class="top"><div><div class="title">${this.config.title || t.title}</div>
      <div class="now">${cur ? eur(cur[1]) : "\u2013"}<small>\u20ac/kWh</small></div>
      <div class="sub">${cur ? (cur[2] === 0 ? t.final : t.fc) : ""}${nxt ? " \u00b7 " + t.next + " " + (nxt[5] < 3600000 ? t.quarter : t.hour) + " " + eur(nxt[1]) : ""}</div></div>
      <div class="facts"><div>${t.weekAvg}<b>${eur(wk)}</b></div><div>${t.lowest} \u00b7 ${wd(mn.min_t)} ${this.hh(mn.min_t)}<b style="color:var(--cheap)">${eur(mn.min)}</b></div><div>${t.highest} \u00b7 ${wd(mx.max_t)} ${this.hh(mx.max_t)}<b style="color:var(--exp)">${eur(mx.max)}</b></div></div></div>
    <div class="days" id="days"></div>
    <div class="info" id="i1">${t.hint}</div>
    <svg id="week" viewBox="0 0 1000 260"></svg>
    <div class="legend"><span style="--lc:var(--norm)">${t.legFinal}</span><span style="--lc:var(--fc)">${t.legFc}</span><span style="--lc:var(--fc);opacity:.45">${t.legBand}</span></div>
    ${this.accHtml(a.accuracy)}
    <div class="info" id="dt"></div><svg id="day" viewBox="0 0 1000 200"></svg><div class="plan" id="plan"></div></ha-card>`;
    const days = r.getElementById("days");
    this.days.forEach((d, i) => {
      const dp = this.dayPts(d), lo = Math.min(...dp.map(p => p[1])), hi = Math.max(...dp.map(p => p[1]));
      const e = document.createElement("div"); e.className = `day ${d.level}${i === this.sel ? " sel" : ""}`;
      const tag = d.actual_share >= 1 ? t.tagFinal : d.actual_share > 0 ? t.tagPart : t.tagFc;
      e.innerHTML = `<div class="dn"><span>${i === 0 ? t.today : i === 1 ? t.tomorrow : this.wd(d.date, "short") + " " + +d.date.slice(8)}</span><i>${tag}</i></div><div class="av">${eur(d.avg)}</div><div class="lv">${t[d.level]}</div><div class="spark">${dp.map(p => `<b class="${p[2] ? "f" : ""}${p[5] >= 3600000 ? " h" : ""}" style="flex:${p[5] / 900000};height:${10 + 90 * (p[1] - lo) / (hi - lo || 1)}%"></b>`).join("")}</div>`;
      e.onclick = () => { this.sel = i; this.render(); };
      days.appendChild(e);
    });
    this.week(); this.dayChart();
  }
  accHtml(acc) {
    const t = this.t, ks = Object.keys(acc || {}).map(Number).sort((x, y) => x - y).filter(k => k <= 7);
    if (!ks.length) return `<div class="info">${t.accNone}</div>`;
    const pick = [1, 3, 5, 7].map(k => ks.reduce((b, x) => Math.abs(x - k) < Math.abs(b - k) ? x : b, ks[0])).filter((v, i, a) => a.indexOf(v) === i);
    return `<div class="info">${t.accHead}: ${pick.map(k => `${k} ${k === 1 ? t.day : t.days} ${t.ahead} <b>\u00b1${LANG === "nl" ? acc[k].mae_ct.toFixed(1).replace(".", ",") : acc[k].mae_ct.toFixed(1)} ct</b>`).join(" \u00b7 ")}</div>`;
  }
  week() {
    const s = this.shadowRoot.getElementById("week"), info = this.shadowRoot.getElementById("i1"), P = this.pts;
    const W = 1000, H = 260, L = 56, R = 8, T = 8, B = 24, t0 = P[0][0], t1 = P[P.length - 1][0] + P[P.length - 1][5];
    let lo = Math.min(...P.map(p => p[3] ?? p[1])), hi = Math.max(...P.map(p => p[4] ?? p[1]));
    lo = Math.floor((lo - .02) * 20) / 20; hi = Math.ceil((hi + .02) * 20) / 20;
    const X = t => L + (t - t0) / (t1 - t0) * (W - L - R), Y = v => T + (1 - (v - lo) / (hi - lo)) * (H - T - B);
    const gs = hi - lo > .35 ? .1 : .05; for (let v = Math.ceil(lo / gs - 1e-9) * gs; v <= hi + 1e-9; v += gs) { el("line", { x1: L, x2: W - R, y1: Y(v), y2: Y(v), stroke: "var(--divider-color,#8883)" }, s); el("text", { x: L - 6, y: Y(v) + 4, "text-anchor": "end", "font-size": 20, fill: "var(--secondary-text-color)" }, s, v.toFixed(2)); }
    this.days.forEach((d, i) => {
      const dp = this.dayPts(d); if (!dp.length) return; const x = X(dp[0][0]), w = X(dp[dp.length - 1][0] + dp[dp.length - 1][5]) - x;
      if (i % 2) el("rect", { x, y: T, width: w, height: H - T - B, fill: "var(--secondary-text-color)", opacity: .06 }, s);
      el("text", { x: x + w / 2, y: H - 6, "text-anchor": "middle", "font-size": 20, fill: "var(--secondary-text-color)", "font-weight": i === this.sel ? 700 : 400 }, s, i === 0 ? this.t.todayLc : this.wd(d.date, "short"));
    });
    const act = P.filter(p => !p[2]), fc = P.filter(p => p[2]);
    const step = a => a.map((p, i) => (i ? "L" : "M") + X(p[0]).toFixed(1) + " " + Y(p[1]).toFixed(1) + "L" + X(p[0] + p[5]).toFixed(1) + " " + Y(p[1]).toFixed(1)).join("");
    if (fc.length) {
      const up = fc.map(p => X(p[0]).toFixed(1) + " " + Y(p[4]).toFixed(1)), dn = fc.slice().reverse().map(p => X(p[0] + p[5]).toFixed(1) + " " + Y(p[3]).toFixed(1));
      el("path", { d: "M" + up.join("L") + "L" + dn.join("L") + "Z", fill: "var(--fc)", opacity: .15 }, s);
      el("path", { d: step(act.length ? [act[act.length - 1], ...fc] : fc), fill: "none", stroke: "var(--fc)", "stroke-width": 2.4, "stroke-dasharray": "7 5" }, s);
    }
    if (act.length) {
      el("path", { d: step(act) + `L${X(act[act.length - 1][0] + act[act.length - 1][5])} ${Y(lo)}L${X(act[0][0])} ${Y(lo)}Z`, fill: "var(--norm)", opacity: .14 }, s);
      el("path", { d: step(act), fill: "none", stroke: "var(--norm)", "stroke-width": 2.6 }, s);
    }
    const n = Date.now(); if (n >= t0 && n <= t1) el("line", { x1: X(n), x2: X(n), y1: T, y2: H - B, stroke: "var(--exp)", "stroke-width": 1.5, "stroke-dasharray": "3 3" }, s);
    const hov = el("line", { y1: T, y2: H - B, stroke: "var(--primary-text-color)", opacity: 0 }, s);
    const hit = el("rect", { x: L, y: T, width: W - L - R, height: H - T - B, fill: "transparent" }, s);
    const mv = e => {
      const r = s.getBoundingClientRect(), t = t0 + (((e.clientX - r.left) / r.width * W) - L) / (W - L - R) * (t1 - t0);
      const p = P.reduce((a, b) => Math.abs(b[0] + b[5] / 2 - t) < Math.abs(a[0] + a[5] / 2 - t) ? b : a);
      hov.setAttribute("x1", X(p[0] + p[5] / 2)); hov.setAttribute("x2", X(p[0] + p[5] / 2)); hov.setAttribute("opacity", .4);
      info.innerHTML = `<b>${new Intl.DateTimeFormat(this.loc, { timeZone: this.tz, weekday: "short", day: "numeric", month: "short" }).format(new Date(p[0]))} ${this.hh(p[0])}</b> \u00b7 \u20ac ${eur(p[1])}/kWh \u00b7 ${p[2] ? this.t.hovFc + " (" + eur(p[3]) + "\u2013" + eur(p[4]) + ")" : this.t.hovFinal}`;
    };
    hit.addEventListener("pointermove", mv); hit.addEventListener("pointerdown", mv);
    hit.addEventListener("click", e => {
      const r = s.getBoundingClientRect(), t = t0 + (((e.clientX - r.left) / r.width * W) - L) / (W - L - R) * (t1 - t0);
      const i = this.days.findIndex(d => { const dp = this.dayPts(d); return dp.length && t >= dp[0][0] && t < dp[dp.length - 1][0] + dp[dp.length - 1][5]; });
      if (i >= 0 && i !== this.sel) { this.sel = i; this.render(); }
    });
  }
  dayChart() {
    const r = this.shadowRoot, t = this.t, s = r.getElementById("day"), d = this.days[this.sel], dp = this.dayPts(d);
    r.getElementById("dt").innerHTML = `<b>${this.wd(d.date, "long")} ${+d.date.slice(8)}-${d.date.slice(5, 7)}</b> \u00b7 ${d.actual_share >= 1 ? t.dayFinal : d.actual_share > 0 ? t.dayPart : t.dayFc}${dp.some(p => p[5] < 3600000) ? " " + t.perQuarter : ""}`;
    const W = 1000, H = 200, L = 56, B = 24, T = 8, lo = Math.min(...dp.map(p => p[1])), hi = Math.max(...dp.map(p => p[1])), y0 = Math.min(0, lo), y1 = hi * 1.06;
    const x0 = dp[0][0], x1 = dp[dp.length - 1][0] + dp[dp.length - 1][5], XW = W - L - 6, Y = v => T + (1 - (v - y0) / (y1 - y0)) * (H - T - B), X = t => L + (t - x0) / (x1 - x0) * XW;
    if (d.best3) el("rect", { x: X(d.best3.t), y: T, width: 10800000 / (x1 - x0) * XW, height: H - T - B, fill: "var(--cheap)", opacity: .16, rx: 6 }, s);
    const hv = r.getElementById("i1");
    dp.forEach(p => {
      const f = (p[1] - lo) / (hi - lo || 1), w = p[5] / (x1 - x0) * XW;
      const bar = el("rect", { x: X(p[0]) + w * .06, y: Math.min(Y(p[1]), Y(0)), width: w * .88, height: Math.max(Math.abs(Y(p[1]) - Y(0)), 1), rx: w > 20 ? 3 : 1, fill: f < .33 ? "var(--cheap)" : f > .66 ? "var(--exp)" : "var(--norm)", opacity: p[2] ? .55 : 1 }, s);
      const show = () => { hv.innerHTML = `<b>${this.hh(p[0])}\u2013${this.hh(p[0] + p[5])}</b> \u00b7 \u20ac ${eur(p[1])}/kWh \u00b7 ${p[2] ? t.hovFc : t.hovFinal}`; };
      bar.addEventListener("pointermove", show); bar.addEventListener("pointerdown", show);
      const dt = new Date(p[0]), hr = +new Intl.DateTimeFormat(this.loc, { timeZone: this.tz, hour: "2-digit", hourCycle: "h23" }).format(dt), mi = +new Intl.DateTimeFormat(this.loc, { timeZone: this.tz, minute: "2-digit" }).format(dt);
      if (mi === 0 && hr % 3 === 0) el("text", { x: X(p[0]) + 2, y: H - 6, "font-size": 20, fill: "var(--secondary-text-color)" }, s, String(hr).padStart(2, "0"));
    });
    el("text", { x: L - 6, y: Y(hi) + 5, "text-anchor": "end", "font-size": 20, fill: "var(--secondary-text-color)" }, s, hi.toFixed(2));
    r.getElementById("plan").innerHTML =
      (d.best3 ? `<div>${t.plan3}<b style="color:var(--cheap)">${this.hh(d.best3.t)}\u2013${this.hh(d.best3.t + 10800000)}</b>${t.avg} ${eur(d.best3.avg)}</div>` : "") +
      `<div>${t.cheapest}<b style="color:var(--cheap)">${this.hh(d.min_t)}</b>${eur(d.min)}</div><div>${t.priciest}<b style="color:var(--exp)">${this.hh(d.max_t)}</b>${eur(d.max)}</div>`;
  }
}
customElements.define("energy-forecast-card", EnergyForecastCard);
window.customCards = window.customCards || [];
window.customCards.push({ type: "energy-forecast-card", name: "Dutch Energy Price Forecast", description: TR.en.desc, preview: false });
