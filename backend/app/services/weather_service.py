"""
Weather service — Open-Meteo API (free, no API key required)
Uses synchronous httpx to work with LangChain tools.
"""
import httpx
from dataclasses import dataclass
from typing import Optional

BASE_URL = "https://api.open-meteo.com/v1/forecast"
GEO_URL = "https://geocoding-api.open-meteo.com/v1/search"


@dataclass
class Weather:
    temperature: float
    feels_like: float
    humidity: int
    weather_code: int
    wind_speed: float
    description: str

    def summary(self) -> str:
        return (
            f"🌡️ {self.temperature:.1f}°C (feels like {self.feels_like:.1f}°C)\n"
            f"💧 Humidity: {self.humidity}%\n"
            f"🌬️ Wind: {self.wind_speed:.1f} km/h\n"
            f"☁️ {self.description}"
        )


WMO_CODES: dict[int, str] = {
    0: "Clear sky", 1: "Mostly clear", 2: "Partly cloudy", 3: "Overcast",
    45: "Fog", 48: "Rime fog",
    51: "Light drizzle", 53: "Drizzle", 55: "Heavy drizzle",
    61: "Light rain", 63: "Rain", 65: "Heavy rain",
    71: "Light snow", 73: "Snow", 75: "Heavy snow",
    80: "Rain showers", 81: "Heavy rain showers", 82: "Violent rain showers",
    95: "Thunderstorm", 96: "Thunderstorm with light hail", 99: "Thunderstorm with heavy hail",
}


def geocode(city: str, country: str = "") -> list[dict]:
    """City name → coordinates"""
    params = {"name": city, "count": 5, "language": "en", "format": "json"}
    with httpx.Client(timeout=10) as client:
        resp = client.get(GEO_URL, params=params)
        if resp.status_code != 200:
            return []
        data = resp.json()
        results = []
        for r in data.get("results", []):
            results.append({
                "name": r.get("name", city),
                "country": r.get("country", ""),
                "country_code": r.get("country_code", ""),
                "lat": r.get("latitude"),
                "lon": r.get("longitude"),
                "admin1": r.get("admin1", ""),
            })
        return results


def get_weather(lat: float, lon: float) -> Optional[Weather]:
    """Get current weather for coordinates"""
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m,relative_humidity_2m,apparent_temperature,weather_code,wind_speed_10m",
        "timezone": "auto",
    }
    with httpx.Client(timeout=10) as client:
        resp = client.get(BASE_URL, params=params)
        if resp.status_code != 200:
            return None
        data = resp.json()
        current = data.get("current", {})
        code = current.get("weather_code", 0)
        return Weather(
            temperature=current.get("temperature_2m", 0),
            feels_like=current.get("apparent_temperature", 0),
            humidity=current.get("relative_humidity_2m", 0),
            weather_code=code,
            wind_speed=current.get("wind_speed_10m", 0),
            description=WMO_CODES.get(code, f"Unknown ({code})"),
        )


def get_weather_by_city(city: str) -> str:
    """Get weather by city name — synchronous, for LangChain tools"""
    results = geocode(city)
    if not results:
        return f"Can't find location for '{city}'. Try the English name or add the country (e.g. 'Shenzhen, CN')."

    best = results[0]
    weather = get_weather(best["lat"], best["lon"])
    if not weather:
        return "Failed to fetch weather. Try again later."

    return f"📍 {best['name']}, {best.get('country', '')}\n{weather.summary()}"
