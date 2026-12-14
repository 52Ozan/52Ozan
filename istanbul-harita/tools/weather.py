"""Hourly weather forecast for Istanbul (Open-Meteo, 16 days) -> OUT_JSON for the map's weather badge.

Usage: python3 weather.py OUT_JSON
The published page cannot reach other sites, so the forecast is saved beside it; the page shows the
hour that matches the viewer's clock and says when the forecast was taken. Run again to refresh it.
"""
import json, sys, urllib.request
from datetime import datetime, timezone

URL = ("https://api.open-meteo.com/v1/forecast?latitude=41.01&longitude=28.97"
       "&hourly=temperature_2m,apparent_temperature,weather_code,precipitation_probability,wind_speed_10m,is_day"
       "&daily=temperature_2m_max,temperature_2m_min,weather_code&timezone=Europe%2FIstanbul&forecast_days=16")


def compact(d, taken):
    h, dy = d["hourly"], d["daily"]
    r = lambda xs: [None if x is None else round(x) for x in xs]
    return {
        "src": "Open-Meteo", "at": taken, "tz": "Europe/Istanbul", "start": h["time"][0],
        "t": r(h["temperature_2m"]), "f": r(h["apparent_temperature"]), "c": h["weather_code"],
        "p": r(h["precipitation_probability"]), "w": r(h["wind_speed_10m"]), "d": h["is_day"],
        "days": [{"g": g, "hi": round(hi), "lo": round(lo), "c": c}
                 for g, hi, lo, c in zip(dy["time"], dy["temperature_2m_max"], dy["temperature_2m_min"], dy["weather_code"])],
    }


if __name__ == "__main__":
    req = urllib.request.Request(URL, headers={"User-Agent": "istanbul-map/1.0"})
    data = json.load(urllib.request.urlopen(req, timeout=30))
    out = compact(data, datetime.now(timezone.utc).isoformat(timespec="minutes"))
    with open(sys.argv[1], "w", encoding="utf-8") as f:
        json.dump(out, f, separators=(",", ":"))
    print(len(out["t"]), "hours from", out["start"], "taken", out["at"])
