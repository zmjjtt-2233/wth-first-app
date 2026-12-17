"""P5 tests: weather mapping, travel advice, provider fetch and cache rules."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "server"))
sys.path.insert(0, str(ROOT / "tests"))

from store import Store  # noqa: E402
from tmp_utils import cleanup_tempdir, make_tempdir  # noqa: E402
from api import Api  # noqa: E402
from weather import (  # noqa: E402
    WeatherError,
    build_advice,
    build_weather,
    condition_from_code,
    fetch_weather,
    geocode_city,
    wind_level_text,
)


def sample_forecast():
    return {
        "current": {
            "time": "2026-12-15T23:00",
            "temperature_2m": 8.2,
            "apparent_temperature": 6.1,
            "relative_humidity_2m": 68,
            "weather_code": 3,
            "wind_speed_10m": 12.5,
        },
        "hourly": {
            "time": ["2026-12-15T22:00", "2026-12-15T23:00", "2026-12-16T00:00"],
            "precipitation_probability": [10, 40, 60],
            "uv_index": [0, 1, 2],
        },
        "daily": {
            "time": ["2026-12-15", "2026-12-16", "2026-12-17", "2026-12-18"],
            "weather_code": [3, 61, 0, 2],
            "temperature_2m_max": [11, 9, 10, 12],
            "temperature_2m_min": [2, 1, 0, 3],
            "precipitation_probability_max": [40, 80, 10, 20],
        },
    }


def weather_fixture(city="武汉"):
    return {
        "fetchedAt": "2026-12-15T15:00:00Z",
        "location": {"name": city, "latitude": 30.5928, "longitude": 114.3055},
        "current": {
            "temperature": 24,
            "apparentTemperature": 25,
            "condition": "多云",
            "humidity": 68,
            "windSpeed": 12.5,
            "windLevel": "3级",
            "precipitationProbability": 40,
        },
        "daily": [
            {"date": "2026-12-15", "condition": "多云", "max": 24, "min": 18, "precipitationProbability": 40},
            {"date": "2026-12-16", "condition": "雨", "max": 21, "min": 16, "precipitationProbability": 80},
            {"date": "2026-12-17", "condition": "多云", "max": 20, "min": 15, "precipitationProbability": 20},
        ],
        "advice": ["可能有阵雨，出门带伞", "早晚温差较大，带一件薄外套"],
    }


class WeatherMappingTests(unittest.TestCase):
    def test_condition_mapping(self):
        self.assertEqual(condition_from_code(0), "晴")
        self.assertEqual(condition_from_code(1), "多云")
        self.assertEqual(condition_from_code(3), "多云")
        self.assertEqual(condition_from_code(45), "雾")
        self.assertEqual(condition_from_code(48), "雾")
        self.assertEqual(condition_from_code(51), "毛毛雨")
        self.assertEqual(condition_from_code(57), "毛毛雨")
        self.assertEqual(condition_from_code(61), "雨")
        self.assertEqual(condition_from_code(67), "雨")
        self.assertEqual(condition_from_code(71), "雪")
        self.assertEqual(condition_from_code(77), "雪")
        self.assertEqual(condition_from_code(85), "阵雪")
        self.assertEqual(condition_from_code(86), "阵雪")
        self.assertEqual(condition_from_code(80), "阵雨")
        self.assertEqual(condition_from_code(82), "阵雨")
        self.assertEqual(condition_from_code(95), "雷阵雨")
        self.assertEqual(condition_from_code(99), "雷阵雨")
        self.assertEqual(condition_from_code(123), "未知")
        self.assertEqual(condition_from_code(None), "未知")

    def test_wind_levels(self):
        self.assertEqual(wind_level_text(0), "1级")
        self.assertEqual(wind_level_text(5.9), "1级")
        self.assertEqual(wind_level_text(6), "2级")
        self.assertEqual(wind_level_text(12), "3级")
        self.assertEqual(wind_level_text(20), "4级")
        self.assertEqual(wind_level_text(29), "5级")
        self.assertEqual(wind_level_text(39), "6级")
        self.assertEqual(wind_level_text(50), "7级")
        self.assertEqual(wind_level_text(62), "8级")
        self.assertEqual(wind_level_text(100), "8级")


class WeatherAdviceTests(unittest.TestCase):
    def base(self, **overrides):
        current = {
            "condition": "多云",
            "precipitationProbability": 0,
            "apparentTemperature": 20,
            "windSpeed": 5,
        }
        current.update(overrides)
        return current

    def base_daily(self, max_temp=22, min_temp=18, **overrides):
        daily = {"max": max_temp, "min": min_temp, "condition": "多云"}
        daily.update(overrides)
        return daily

    def test_advice_contains_rain_and_fallbacks(self):
        advice = build_advice(
            self.base(precipitationProbability=40, condition="多云"),
            self.base_daily(),
            uv_index=0,
        )
        self.assertIn("可能有降雨，出门带伞", advice)
        self.assertTrue(2 <= len(advice) <= 4)
        # A high precipitation chance later today should still prompt an umbrella.
        daily_precip = build_advice(
            self.base(precipitationProbability=5, condition="多云"),
            self.base_daily(precipitationProbability=80),
            uv_index=0,
        )
        self.assertEqual(daily_precip[0], "降水概率较高，建议带伞并注意防滑")

    def test_advice_precipitation_high_band(self):
        advice = build_advice(
            self.base(precipitationProbability=70, condition="雨"),
            self.base_daily(),
            uv_index=0,
            weather_code=61,
        )
        self.assertEqual(advice[0], "降水概率较高，建议带伞并注意防滑")

    def test_advice_shower_and_thunder(self):
        shower = build_advice(
            self.base(precipitationProbability=30, condition="多云"),
            self.base_daily(),
            uv_index=0,
            weather_code=80,
        )
        self.assertEqual(shower[0], "可能有阵雨，出门带伞")
        thunder = build_advice(
            self.base(precipitationProbability=30, condition="多云"),
            self.base_daily(),
            uv_index=0,
            weather_code=95,
        )
        self.assertEqual(thunder[0], "可能有雷阵雨，出门带伞")

    def test_advice_snow_drizzle_and_unknown_code(self):
        snow = build_advice(
            self.base(precipitationProbability=10, condition="多云"),
            self.base_daily(),
            uv_index=0,
            weather_code=71,
        )
        self.assertEqual(snow[0], "可能有降雪，出门带伞并注意防滑")
        drizzle = build_advice(
            self.base(precipitationProbability=10, condition="毛毛雨"),
            self.base_daily(),
            uv_index=0,
        )
        self.assertEqual(drizzle[0], "可能有毛毛雨，出门带把伞")
        unknown_with_rain_text = build_advice(
            self.base(precipitationProbability=10, condition="小雨"),
            self.base_daily(),
            uv_index=0,
        )
        self.assertEqual(unknown_with_rain_text[0], "可能有降雨，出门带伞")

    def test_advice_clothing_and_temperature_difference(self):
        thin = build_advice(
            self.base(apparentTemperature=10),
            self.base_daily(max_temp=22, min_temp=18),
            uv_index=0,
        )
        self.assertIn("气温偏低，记得添衣", thin)
        hot = build_advice(
            self.base(apparentTemperature=30),
            self.base_daily(),
            uv_index=0,
        )
        self.assertIn("气温偏高，注意防暑补水", hot)
        swing = build_advice(
            self.base(),
            self.base_daily(max_temp=26, min_temp=18),
            uv_index=0,
        )
        self.assertIn("早晚温差较大，带一件薄外套", swing)

    def test_advice_wind_uv_and_truncation(self):
        advice = build_advice(
            self.base(
                precipitationProbability=75,
                condition="雨",
                apparentTemperature=5,
                windSpeed=25,
            ),
            self.base_daily(max_temp=22, min_temp=12),
            uv_index=8,
            weather_code=61,
        )
        self.assertEqual(len(advice), 4)
        self.assertEqual(advice[0], "降水概率较高，建议带伞并注意防滑")
        self.assertEqual(advice[1], "气温偏低，记得添衣")
        self.assertIn("风力较大，注意防风", advice)
        self.assertNotIn("紫外线较强，注意防晒", advice)

    def test_advice_minimum_two(self):
        advice = build_advice(self.base(), self.base_daily(), uv_index=0)
        self.assertEqual(len(advice), 2)
        self.assertIn("天气总体平稳，适合正常出行", advice)


class WeatherFetchTests(unittest.TestCase):
    def test_geocode_city_success_and_not_found(self):
        calls = []

        def fake(url, timeout):
            calls.append((url, timeout))
            return {"results": [{"name": "武汉", "latitude": 30.5928, "longitude": 114.3055}]}

        location = geocode_city("武汉", fetch=fake)
        self.assertEqual(location, {"name": "武汉", "latitude": 30.5928, "longitude": 114.3055})
        self.assertEqual(len(calls), 1)
        self.assertIn("name=%E6%AD%A6%E6%B1%89", calls[0][0])
        self.assertIn("count=1", calls[0][0])
        self.assertIn("language=zh", calls[0][0])
        self.assertEqual(calls[0][1], 10)

        with self.assertRaises(WeatherError) as ctx:
            geocode_city("不存在市", fetch=lambda url, timeout: {"results": []})
        self.assertEqual(ctx.exception.code, "city_not_found")
        self.assertIn("未找到城市", ctx.exception.message)

    def test_fetch_weather_builds_cache_payload(self):
        calls = []

        def fake(url, timeout):
            calls.append(url)
            if "geocoding-api" in url:
                return {"results": [{"name": "武汉", "latitude": 30.5928, "longitude": 114.3055}]}
            return sample_forecast()

        weather = fetch_weather("武汉", fetch=fake)
        self.assertEqual(len(calls), 2)
        self.assertIn("api.open-meteo.com/v1/forecast", calls[1])
        self.assertIn("forecast_days=4", calls[1])
        self.assertIn("timezone=Asia", calls[1])
        self.assertIn("current=temperature_2m", calls[1])
        self.assertIn("hourly=precipitation_probability", calls[1])
        self.assertEqual(weather["location"]["name"], "武汉")
        self.assertEqual(weather["current"]["temperature"], 8)
        self.assertEqual(weather["current"]["apparentTemperature"], 6)
        self.assertEqual(weather["current"]["condition"], "多云")
        self.assertEqual(weather["current"]["humidity"], 68)
        self.assertEqual(weather["current"]["windSpeed"], 12.5)
        self.assertEqual(weather["current"]["windLevel"], "3级")
        self.assertEqual(weather["current"]["precipitationProbability"], 40)
        self.assertEqual(len(weather["daily"]), 3)
        self.assertEqual(weather["daily"][0]["date"], "2026-12-15")
        self.assertEqual(weather["daily"][1]["condition"], "雨")
        self.assertEqual(weather["daily"][1]["max"], 9)
        self.assertEqual(weather["daily"][2]["min"], 0)
        self.assertEqual(weather["daily"][2]["precipitationProbability"], 10)
        self.assertIn("可能有降雨，出门带伞", weather["advice"])
        self.assertIn("气温偏低，记得添衣", weather["advice"])
        self.assertIn("早晚温差较大，带一件薄外套", weather["advice"])
        self.assertTrue(2 <= len(weather["advice"]) <= 4)
        self.assertTrue(weather["fetchedAt"].endswith("Z"))

    def test_fetch_weather_errors(self):
        def timeout_fetch(url, timeout):
            raise TimeoutError

        with self.assertRaises(WeatherError) as ctx:
            fetch_weather("武汉", fetch=timeout_fetch)
        self.assertEqual(ctx.exception.code, "timeout")

        def network_fetch(url, timeout):
            raise OSError("boom")

        with self.assertRaises(WeatherError) as ctx:
            fetch_weather("武汉", fetch=network_fetch)
        self.assertEqual(ctx.exception.code, "network_error")

        with self.assertRaises(WeatherError) as ctx:
            geocode_city("", fetch=lambda url, timeout: {})
        self.assertEqual(ctx.exception.code, "city_required")

    def test_build_weather_rejects_incomplete_data(self):
        location = {"name": "武汉", "latitude": 30.59, "longitude": 114.3}
        with self.assertRaises(WeatherError) as ctx:
            build_weather("武汉", location, {"current": {}, "daily": {}})
        self.assertEqual(ctx.exception.code, "data_error")

        broken = sample_forecast()
        broken["daily"]["temperature_2m_max"] = [1, 2]
        with self.assertRaises(WeatherError) as ctx:
            build_weather("武汉", location, broken)
        self.assertEqual(ctx.exception.code, "data_error")


class WeatherApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = make_tempdir()
        self.store = Store(Path(self.tmp_dir) / "app-data.json")

    def tearDown(self):
        cleanup_tempdir(self.tmp_dir)

    def call(self, api, method, path, payload=None):
        raw = json.dumps(payload).encode("utf-8") if payload is not None else b""
        response = api.handle(method, path, {}, {}, raw)
        body = json.loads(response.body.decode("utf-8")) if response.body else None
        return response.status, body

    def set_city(self, api, city):
        status, body = self.call(api, "PUT", "/api/settings", {"city": city})
        self.assertEqual(status, 200, body)
        return body

    def test_get_weather_empty_and_refresh_success(self):
        api = Api(self.store, weather_fetcher=lambda city: weather_fixture(city))
        self.set_city(api, "武汉")
        status, body = self.call(api, "GET", "/api/weather")
        self.assertEqual(status, 200)
        self.assertIsNone(body["data"]["weather"])

        status, body = self.call(api, "POST", "/api/weather/refresh")
        self.assertEqual(status, 200, body)
        self.assertEqual(body["data"]["weather"]["location"]["name"], "武汉")
        self.assertTrue(self.store.path.exists())

        status, body = self.call(api, "GET", "/api/weather")
        self.assertEqual(status, 200)
        self.assertEqual(body["data"]["weather"]["current"]["temperature"], 24)
        self.assertEqual(self.store.snapshot()["weatherCache"]["location"]["name"], "武汉")

    def test_refresh_requires_city(self):
        api = Api(self.store, weather_fetcher=lambda city: weather_fixture(city))
        status, body = self.call(api, "POST", "/api/weather/refresh")
        self.assertEqual(status, 400)
        self.assertEqual(body["error"]["code"], "CITY_REQUIRED")

    def test_refresh_failure_keeps_previous_cache(self):
        ok_api = Api(self.store, weather_fetcher=lambda city: weather_fixture(city))
        self.set_city(ok_api, "武汉")
        status, _ = self.call(ok_api, "POST", "/api/weather/refresh")
        self.assertEqual(status, 200)
        before = self.store.snapshot()["weatherCache"]

        def failing(city):
            raise WeatherError("timeout", "请求天气服务超时，请稍后重试")

        bad_api = Api(self.store, weather_fetcher=failing)
        status, body = self.call(bad_api, "POST", "/api/weather/refresh")
        self.assertEqual(status, 502)
        self.assertEqual(body["error"]["code"], "WEATHER_ERROR")
        self.assertIn("超时", body["error"]["message"])
        self.assertEqual(self.store.snapshot()["weatherCache"], before)

    def test_city_change_clears_weather_cache(self):
        api = Api(self.store, weather_fetcher=lambda city: weather_fixture(city))
        self.set_city(api, "武汉")
        status, _ = self.call(api, "POST", "/api/weather/refresh")
        self.assertEqual(status, 200)
        self.assertIsNotNone(self.store.snapshot()["weatherCache"])

        self.set_city(api, "北京")
        self.assertIsNone(self.store.snapshot()["weatherCache"])
        self.assertEqual(self.store.snapshot()["settings"]["city"], "北京")


if __name__ == "__main__":
    unittest.main()
