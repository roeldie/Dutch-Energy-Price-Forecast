<p align="center">
  <img src="custom_components/energy_forecast/brand/icon.png" alt="Dutch Energy Price Forecast icon" width="128">
</p>

# Dutch Energy Price Forecast (HACS-integratie)

🇬🇧 [English version](README.md)

[![Buy Me A Coffee](https://img.shields.io/badge/Buy%20Me%20A%20Coffee-support-ffdd00?logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/roeldie)

Voorspelt de dynamische stroomprijs **7 dagen vooruit**, inclusief energiebelasting, leverancierstoeslag en BTW. Zodra de echte prijzen bekend zijn (day-ahead rond 13:00–15:00, of via je Tibber-sensor) **vervangen die automatisch de voorspelling**. Inclusief een kant-en-klare dashboardkaart.

<p align="center">
  <img src="assets/screenshot.png" alt="De dashboardkaart: prijs nu, een tegel per dag en een weekgrafiek met voorspelling" width="380"><br>
  <em>Screenshot van de kaart (donker thema)</em>
</p>

## Installeren
1. HACS → ⋮ → *Aangepaste repositories* → voeg `https://github.com/roeldie/Dutch-Energy-Price-Forecast` toe als categorie **Integratie**.
2. Zoek *Dutch Energy Price Forecast* in HACS → downloaden → Home Assistant herstarten.
3. *Instellingen → Apparaten & services → Integratie toevoegen → Dutch Energy Price Forecast*. Kies je prijssensor (optioneel, zie hieronder) en controleer belasting/toeslag.
4. De eerste berekening duurt 10–30 s (historie ophalen en model trainen). Daarna verschijnen de sensoren.

Zonder HACS: kopieer `custom_components/energy_forecast` naar je `config/custom_components/` en herstart.

## De kaart op je dashboard
De kaart wordt door de integratie zelf geladen, je hoeft geen resource toe te voegen (ververs de browser na de eerste installatie met Ctrl+F5).

*Dashboard bewerken → Kaart toevoegen → "Dutch Energy Price Forecast"*, of in YAML:

```yaml
type: custom:energy-forecast-card
# entity: sensor.jouw_voorspelling_sensor   # optioneel: de kaart vindt de sensor zelf
title: Stroomprijs komende week                         # optioneel
```

De kaart toont: prijs nu, laagste/hoogste moment van de week, een tegel per dag (goedkoop/normaal/duur met mini-staafjes), een weekgrafiek (doorgetrokken = definitief, stippel + band = voorspelling met 80%-onzekerheid) en per aangetikte dag de uurprijzen met het goedkoopste blok van 3 uur. Past zich aan je thema aan (licht/donker).

Tip voor je **thuisscherm**: zet de kaart bovenaan een eigen "Energie"-weergave in een *Paneel (1 kaart)* of sectie met volle breedte. Wil je alleen een compact overzicht, voeg dan de losse sensoren toe aan een gewone entiteitenkaart.

## Sensoren
De namen van de sensoren, de kaart en het instelscherm volgen de taal van je Home Assistant (Nederlands of Engels, andere talen vallen terug op Engels). De entity-ID wordt bij het installeren vastgelegd in de taal van dat moment, bijvoorbeeld `sensor.dutch_energy_price_forecast_voorspelling` of `..._forecast`.

| Sensor | Inhoud |
|---|---|
| `Prijs nu` | prijs van dit uur (€/kWh) |
| `Gemiddelde prijs vandaag` / `morgen` | attributen: min, max, niveau, goedkoopste/duurste uur, start goedkoopste 3 uur |
| `Voorspelling` | gemiddelde van de week; attributen `points` (`[ms, prijs, 0=definitief/1=voorspeld, laag, hoog]`) en `days` |

Handig voor automatiseringen, bijvoorbeeld "start de wasmachine als `goedkoopste_3_uur_start` bereikt is".

## Welke prijssensor?
Kies bij het instellen de sensor waarvan je de prijzen van vandaag en morgen wilt volgen. Ondersteund:
- **Tibber** (kernintegratie): attributen `today`/`tomorrow` met `startsAt` en `total`.
- **Nord Pool** (HACS-integratie [`nordpool`](https://github.com/custom-components/nordpool)): attributen `raw_today`/`raw_tomorrow` met `start`, `end` en `value`. Waarden in EUR/kWh of EUR/MWh worden herkend, ook per kwartier. Alleen EUR wordt ondersteund.
- Andere sensoren met dezelfde attributen werken ook.
- **Geen sensor (geen Tibber, geen Nord Pool)?** Laat het sensorveld leeg. De integratie gebruikt dan alleen de EnergyZero day-ahead prijzen (bekend voor vandaag, en voor morgen zodra ze gepubliceerd zijn) en rekent die om naar een consumentenprijs met de energiebelasting, toeslag en BTW die je invult. Omdat er niets is om tegen te kalibreren, moet je de **leverancierstoeslag** instellen op wat jouw contract rekent, anders klopt het absolute niveau niet. De 7-daagse voorspelling en de kaart werken gewoon; de prijs nu is dan per uur in plaats van per kwartier.

De voorspelling volgt de definitie van jouw sensor. Toont je Nord Pool-sensor bijvoorbeeld alleen de kale prijs inclusief BTW, dan krijg je ook de voorspelling zonder energiebelasting en toeslag. Zet daarvoor **automatisch kalibreren aan** (standaard): de integratie rekent het verschil met haar eigen berekening uit en past dat toe. Zonder kalibratie komt de voorspelling uit op `(spot + toeslag + belasting) × BTW`, wat niet overeenkomt met een kale Nord Pool-prijs.
De historische beursprijzen voor het model komen altijd van EnergyZero (Nederland). De kernintegratie van Home Assistant voor Nord Pool (zonder prijslijsten in de attributen) wordt niet ondersteund.

## Nauwkeurigheid meten
De integratie bewaart elke voorspelling en vergelijkt die later met de echte beursprijs. Onder de weekgrafiek staat dan bijvoorbeeld "1 dag vooruit ±1,5 ct · 3 dagen vooruit ±2,4 ct". Na een paar dagen is dat een eerlijk beeld van hoe goed de voorspelling op jouw situatie werkt. De geschiedenis staat in `.storage/energy_forecast_history.json` (60 dagen) en de cijfers staan ook als attribuut `accuracy` op de sensor `Voorspelling`.

## Hoe goed is de voorspelling?
| Wat | Bron |
|---|---|
| Echte beursprijzen (NL day-ahead) | EnergyZero (gratis, geen key) |
| Echte eindprijzen vandaag/morgen | je eigen sensor (attributen `today`/`tomorrow`) |
| Weer: wind, zon, temperatuur | Open-Meteo (gratis, geen key) |
| Model | Ridge-regressie op ±400 dagen: uur, weekend, wind, zon, temperatuur, seizoen, recent prijsniveau |

Eerlijk getest: voor elke dag van eind oktober tot half december 2026 is het model gedraaid zoals het die middag zou hebben gedaan, met de weerberichten die toen beschikbaar waren (Open-Meteo previous runs), en vergeleken met de echte prijzen. Resultaat voor 2 tot 7 dagen vooruit, op de beursprijs: de fout per uur was ongeveer **±5,4 ct/kWh bij 2 dagen tot ±6,8 ct/kWh bij 7 dagen vooruit** (gemiddeld ±6,1), en op het daggemiddelde ongeveer ±5,6 ct/kWh. Een simpele schatting "zelfde uur vorige week" haalde ±7,2 ct/kWh per uur. Het grootste deel van de fout zit in het niveau van een hele dag, niet in het verloop binnen de dag: de goedkope en dure uren van een dag kloppen meestal, ook als het niveau ernaast zit. Feestdagen (inclusief de kerstperiode) worden meegenomen, en elke voorspelling wordt voor 25% gemengd met "zelfde uur, afgelopen 7 dagen", wat grote missers dempt. Het blijft een schatting en wordt onzekerder naarmate je verder vooruit kijkt; dat laat de band zien.

**Prijsopbouw:** `(spot + toeslag + energiebelasting) × (1 + BTW)`. Met *automatisch kalibreren* vergelijkt de integratie dit met je echte sensor en corrigeert het verschil (zo klopt je leverancierstoeslag vanzelf). Standaard: energiebelasting 0,10154 en toeslag 0,0205 €/kWh excl. BTW; controleer die voor jouw contract. Alles is later aan te passen via *Configureren*.

## Databronnen en voorbehoud
- Beursprijzen: [EnergyZero](https://www.energyzero.nl/). Dit is een openbaar maar niet officieel gedocumenteerd eindpunt, dat kan zonder waarschuwing veranderen.
- Weer: [Open-Meteo.com](https://open-meteo.com/), gebruikt onder [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- De voorspelling is een statistische schatting, geen garantie en geen financieel advies.
- Deze integratie is een onafhankelijk project en is niet gelieerd aan Tibber, EnergyZero of Open-Meteo.

## Steun
Vind je deze integratie handig? Dan kun je [een kopje koffie voor me kopen](https://buymeacoffee.com/roeldie). Bedankt!
