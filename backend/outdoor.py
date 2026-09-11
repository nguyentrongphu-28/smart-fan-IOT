"""
outdoor.py — Lấy nhiệt độ/độ ẩm ngoài trời qua Open-Meteo (open-meteo.com).
Miễn phí hoàn toàn, KHÔNG cần đăng ký, KHÔNG cần API key, 10.000 request/ngày.
Cache lại và chỉ gọi API mỗi OUTDOOR_REFRESH_SECONDS — cảm biến trong nhà (DHT11) đọc
mỗi 2 giây nhưng thời tiết ngoài trời không đổi nhanh như vậy, gọi API mỗi lần là thừa.
"""
import time
import requests

from config import (
    OUTDOOR_LAT, OUTDOOR_LON, OUTDOOR_REFRESH_SECONDS,
    OUTDOOR_FALLBACK_TEMP_C, OUTDOOR_FALLBACK_RH,
)

_cached_temp = OUTDOOR_FALLBACK_TEMP_C
_cached_rh = OUTDOOR_FALLBACK_RH
_last_fetch = 0.0


def get_outdoor(force: bool = False):
    """Trả về (temp_c, rh_percent) ngoài trời hiện tại, tự làm mới theo cache."""
    global _cached_temp, _cached_rh, _last_fetch

    if not force and (time.time() - _last_fetch) < OUTDOOR_REFRESH_SECONDS:
        return _cached_temp, _cached_rh

    try:
        resp = requests.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": OUTDOOR_LAT,
                "longitude": OUTDOOR_LON,
                "current": "temperature_2m,relative_humidity_2m",
            },
            timeout=5,
        )
        resp.raise_for_status()
        current = resp.json()["current"]
        _cached_temp = float(current["temperature_2m"])
        _cached_rh = float(current["relative_humidity_2m"])
        print(
            f"[outdoor] Cập nhật từ Open-Meteo: {_cached_temp}°C, {_cached_rh}%RH")
    except Exception as exc:
        print(
            f"[outdoor] Lỗi gọi Open-Meteo, giữ giá trị cũ ({_cached_temp}°C): {exc}")

    _last_fetch = time.time()
    return _cached_temp, _cached_rh
