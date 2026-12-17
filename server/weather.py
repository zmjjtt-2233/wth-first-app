"""Weather geocoding, forecast fetching, WMO mapping and travel advice (P5)."""
from __future__ import annotations

import json
import socket
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

GEO_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
DEFAULT_TIMEOUT = 10

# Open-Meteo weather codes (WMO) grouped per the development plan.
RAIN_CODES = set(range(51, 58)) | set(range(61, 68)) | {80, 81, 82} | set(range(95, 100))
SNOW_CODES = set(range(71, 78)) | {85, 86}
SHOWER_CODES = {80, 81, 82}
THUNDER_CODES = set(range(95, 100))


class WeatherError(Exception):
    """Readable weather failure with a stable machine code."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def condition_from_code(code) -> str:
    """Map a WMO weather code to a short Chinese condition label."""
    try:
        value = int(code)
    except (TypeError, ValueError):
        return "未知"
    if value == 0:
        return "晴"
    if 1 <= value <= 3:
        return "多云"
    if value in (45, 48):
        return "雾"
    if 51 <= value <= 57:
        return "毛毛雨"
    if 61 <= value <= 67:
        return "雨"
    if 71 <= value <= 77:
        return "雪"
    if value in (85, 86):
        return "阵雪"
    if 80 <= value <= 82:
        return "阵雨"
    if 95 <= value <= 99:
        return "雷阵雨"
    return "未知"


def wind_level_text(speed_kmh) -> str:
    """Approximate Beaufort level label from wind speed in km/h."""
    try:
        speed = float(speed_kmh)
    except (TypeError, ValueError):
        speed = 0.0
    thresholds = [
        (6, "1级"),
        (12, "2级"),
        (20, "3级"),
        (29, "4级"),
        (39, "5级"),
        (50, "6级"),
        (62, "7级"),
    ]
    for limit, label in thresholds:
        if speed < limit:
            return label
    return "8级"


def _as_number(value, default=None):
    try:
        if isinstance(value, bool):
            return default
        number = float(value)
        return number
    except (TypeError, ValueError):
        return default


def _hourly_index(hourly_times: list, current_time: str) -> int:
    if not hourly_times:
        return 0
    key = str(current_time or "")[:13]  # YYYY-MM-DDTHH
    if key:
        for index, item in enumerate(hourly_times):
            if str(item)[:13] == key:
                return index
    # Fall back to local clock hour if the provider omitted current.time.
    try:
        now_key = datetime.now().strftime("%Y-%m-%dT%H")
        for index, item in enumerate(hourly_times):
            if str(item)[:13] == now_key:
                return index
    except Exception:
        pass
    return 0


def build_advice(current: dict, today_daily: dict, uv_index=0, weather_code=None) -> list[str]:
    """Generate 2-4 ordered travel suggestions from current/daily weather."""
    advice: list[str] = []
    current_precip = _as_number(current.get("precipitationProbability"), 0) or 0
    daily_precip = _as_number(today_daily.get("precipitationProbability"), 0) or 0
    precip = max(current_precip, daily_precip)
    condition = str(current.get("condition") or "")
    try:
        code = int(weather_code if weather_code is not None else current.get("weatherCode"))
    except (TypeError, ValueError):
        code = None

    if code is not None:
        is_snow = code in SNOW_CODES
        is_shower = code in SHOWER_CODES
        is_thunder = code in THUNDER_CODES
        is_rain = code in RAIN_CODES
        is_drizzle = 51 <= code <= 57
    else:
        is_snow = "雪" in condition
        is_thunder = "雷" in condition
        is_shower = "阵雨" in condition
        is_drizzle = "毛毛雨" in condition
        is_rain = any(token in condition for token in ("雨", "毛毛雨"))

    if precip >= 40 or is_rain or is_snow or is_shower or is_thunder:
        if is_snow:
            advice.append("可能有降雪，出门带伞并注意防滑")
        elif precip >= 70:
            advice.append("降水概率较高，建议带伞并注意防滑")
        elif is_thunder:
            advice.append("可能有雷阵雨，出门带伞")
        elif is_shower:
            advice.append("可能有阵雨，出门带伞")
        elif is_drizzle:
            advice.append("可能有毛毛雨，出门带把伞")
        else:
            advice.append("可能有降雨，出门带伞")

    apparent = _as_number(current.get("apparentTemperature"))
    if apparent is not None:
        if apparent <= 10:
            advice.append("气温偏低，记得添衣")
        elif apparent >= 30:
            advice.append("气温偏高，注意防暑补水")

    if isinstance(today_daily, dict):
        high = _as_number(today_daily.get("max"))
        low = _as_number(today_daily.get("min"))
        if high is not None and low is not None and high - low >= 8:
            advice.append("早晚温差较大，带一件薄外套")

    wind = _as_number(current.get("windSpeed"))
    if wind is not None and wind >= 20:
        advice.append("风力较大，注意防风")

    uv = _as_number(uv_index)
    if uv is not None and uv >= 6:
        advice.append("紫外线较强，注意防晒")

    fillers = [
        "天气总体平稳，适合正常出行",
        "出门前可再确认一次天气变化",
    ]
    for filler in fillers:
        if len(advice) >= 2:
            break
        advice.append(filler)
    return advice[:4]


def _http_get_json(url: str, timeout: float):
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "PersonalHomeApp/1.0",
            "Accept": "application/json",
        },
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        raw = response.read()
    return json.loads(raw.decode("utf-8"))


def _fetch_json(url: str, fetch=None, timeout: float = DEFAULT_TIMEOUT):
    """Fetch JSON, accepting an injected callable for tests."""
    try:
        if fetch is not None:
            return fetch(url, timeout)
        return _http_get_json(url, timeout)
    except WeatherError:
        raise
    except (TimeoutError, socket.timeout) as exc:
        raise WeatherError("timeout", "请求天气服务超时，请稍后重试") from exc
    except urllib.error.HTTPError as exc:
        raise WeatherError("network_error", f"天气服务返回错误（HTTP {exc.code}）") from exc
    except urllib.error.URLError as exc:
        reason = exc.reason
        if isinstance(reason, (TimeoutError, socket.timeout)):
            raise WeatherError("timeout", "请求天气服务超时，请稍后重试") from exc
        raise WeatherError("network_error", f"无法连接天气服务：{reason}") from exc
    except json.JSONDecodeError as exc:
        raise WeatherError("data_error", "天气服务返回的数据无法解析") from exc
    except Exception as exc:
        raise WeatherError("network_error", f"网络请求失败：{exc}") from exc


def geocode_city(city: str, fetch=None, timeout: float = DEFAULT_TIMEOUT) -> dict:
    city = str(city or "").strip()
    if not city:
        raise WeatherError("city_required", "请先在“数据与设置”中填写城市")
    query = urllib.parse.urlencode(
        {"name": city, "count": 1, "language": "zh", "format": "json"}
    )
    payload = _fetch_json(f"{GEO_URL}?{query}", fetch=fetch, timeout=timeout)
    if not isinstance(payload, dict):
        raise WeatherError("data_error", "天气服务返回的数据格式异常")
    results = payload.get("results")
    if not isinstance(results, list) or not results:
        raise WeatherError("city_not_found", f"未找到城市“{city}”，请检查城市名称")
    first = results[0]
    if not isinstance(first, dict):
        raise WeatherError("data_error", "天气服务返回的数据格式异常")
    latitude = _as_number(first.get("latitude"))
    longitude = _as_number(first.get("longitude"))
    if latitude is None or longitude is None:
        raise WeatherError("data_error", "天气服务返回的城市坐标无效")
    return {
        "name": str(first.get("name") or city),
        "latitude": round(latitude, 4),
        "longitude": round(longitude, 4),
    }


def fetch_forecast(latitude: float, longitude: float, fetch=None, timeout: float = DEFAULT_TIMEOUT) -> dict:
    params = {
        "latitude": f"{float(latitude):.4f}",
        "longitude": f"{float(longitude):.4f}",
        "current": "temperature_2m,apparent_temperature,relative_humidity_2m,weather_code,wind_speed_10m",
        "hourly": "precipitation_probability,uv_index",
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max",
        "timezone": "Asia/Shanghai",
        "forecast_days": "4",
    }
    url = f"{FORECAST_URL}?{urllib.parse.urlencode(params)}"
    payload = _fetch_json(url, fetch=fetch, timeout=timeout)
    if not isinstance(payload, dict):
        raise WeatherError("data_error", "天气服务返回的数据格式异常")
    return payload


def build_weather(city: str, location: dict, forecast: dict, now_utc: datetime | None = None) -> dict:
    """Build the stored weatherCache object from raw Open-Meteo forecast JSON."""
    if not isinstance(forecast, dict):
        raise WeatherError("data_error", "天气服务返回的数据格式异常")
    current_raw = forecast.get("current")
    daily_raw = forecast.get("daily")
    hourly_raw = forecast.get("hourly") or {}
    if not isinstance(current_raw, dict) or not isinstance(daily_raw, dict):
        raise WeatherError("data_error", "天气服务返回的数据不完整")

    temperature = _as_number(current_raw.get("temperature_2m"))
    apparent = _as_number(current_raw.get("apparent_temperature"))
    humidity = _as_number(current_raw.get("relative_humidity_2m"))
    wind_speed = _as_number(current_raw.get("wind_speed_10m"))
    weather_code = _as_number(current_raw.get("weather_code"))
    if None in (temperature, apparent, humidity, wind_speed, weather_code):
        raise WeatherError("data_error", "天气服务返回的当前天气字段不完整")

    dates = daily_raw.get("time")
    codes = daily_raw.get("weather_code")
    highs = daily_raw.get("temperature_2m_max")
    lows = daily_raw.get("temperature_2m_min")
    precipitations = daily_raw.get("precipitation_probability_max")
    if not isinstance(dates, list) or not isinstance(codes, list) or not isinstance(highs, list) or not isinstance(lows, list):
        raise WeatherError("data_error", "天气服务返回的每日预报不完整")
    if not isinstance(precipitations, list):
        precipitations = []
    if len(dates) < 3 or len(codes) < 3 or len(highs) < 3 or len(lows) < 3:
        raise WeatherError("data_error", "未来 3 天天气数据不完整")

    hourly_times = hourly_raw.get("time") if isinstance(hourly_raw, dict) else None
    hourly_times = hourly_times if isinstance(hourly_times, list) else []
    hourly_precip = hourly_raw.get("precipitation_probability") if isinstance(hourly_raw, dict) else None
    hourly_uv = hourly_raw.get("uv_index") if isinstance(hourly_raw, dict) else None
    hourly_precip = hourly_precip if isinstance(hourly_precip, list) else []
    hourly_uv = hourly_uv if isinstance(hourly_uv, list) else []
    hour_index = _hourly_index(hourly_times, str(current_raw.get("time") or ""))
    current_precip = _as_number(hourly_precip[hour_index]) if hour_index < len(hourly_precip) else 0
    uv_index = _as_number(hourly_uv[hour_index]) if hour_index < len(hourly_uv) else 0

    daily = []
    for index in range(3):
        high = _as_number(highs[index])
        low = _as_number(lows[index])
        if high is None or low is None:
            raise WeatherError("data_error", "天气服务返回的每日预报字段无效")
        precip = _as_number(precipitations[index]) if index < len(precipitations) else 0
        daily.append(
            {
                "date": str(dates[index]),
                "condition": condition_from_code(codes[index]),
                "max": round(high),
                "min": round(low),
                "precipitationProbability": round(precip or 0),
            }
        )

    current = {
        "temperature": round(temperature),
        "apparentTemperature": round(apparent),
        "condition": condition_from_code(weather_code),
        "humidity": round(humidity),
        "windSpeed": round(wind_speed, 1),
        "windLevel": wind_level_text(wind_speed),
        "precipitationProbability": round(current_precip or 0),
    }
    advice = build_advice(
        current,
        daily[0],
        uv_index=uv_index or 0,
        weather_code=int(weather_code),
    )
    if now_utc is None:
        now_utc = datetime.now(timezone.utc)
    fetched_at = now_utc.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {
        "fetchedAt": fetched_at,
        "location": {
            "name": str(location.get("name") or city),
            "latitude": location.get("latitude"),
            "longitude": location.get("longitude"),
        },
        "current": current,
        "daily": daily,
        "advice": advice,
    }


def fetch_weather(city: str, fetch=None, timeout: float = DEFAULT_TIMEOUT) -> dict:
    location = geocode_city(city, fetch=fetch, timeout=timeout)
    forecast = fetch_forecast(location["latitude"], location["longitude"], fetch=fetch, timeout=timeout)
    return build_weather(city, location, forecast)
