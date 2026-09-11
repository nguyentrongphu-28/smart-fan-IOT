from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import sqlite3
import os

from mqtt_service import start_mqtt, manual_override, set_auto, get_status
from database import init_database


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_database()
    start_mqtt()

    yield


app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve thư mục frontend tại /app
# → Truy cập: https://<tunnel-url>/app
_frontend_dir = os.path.join(os.path.dirname(__file__), "..", "frontend")
_frontend_dir = os.path.abspath(_frontend_dir)
if os.path.isdir(_frontend_dir):
    app.mount("/app", StaticFiles(directory=_frontend_dir, html=True), name="frontend")

DB_NAME = "sensor_data.db"


# ==================================================
# MODEL
# ==================================================

class FanSpeed(BaseModel):
    speed: int


# ==================================================
# HOME
# ==================================================

@app.get("/")
def home():
    # Redirect thẳng vào dashboard khi vào URL gốc
    return RedirectResponse(url="/app/")


# ==================================================
# GET LATEST SENSOR
# ==================================================

@app.get("/sensor/latest")
def latest_sensor():

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT timestamp, temperature, humidity, fan_speed, outdoor_temp, outdoor_humidity
        FROM sensor_data
        ORDER BY id DESC
        LIMIT 1
    """)

    row = cursor.fetchone()

    conn.close()

    if row is None:

        return {
            "message": "No sensor data"
        }

    return {
        "timestamp": row[0],
        "temperature": row[1],
        "humidity": row[2],
        "fan_speed": row[3],
        "outdoor_temp": row[4],
        "outdoor_humidity": row[5],
    }

# ==================================================
# GET SENSOR HISTORY
# ==================================================

@app.get("/sensor/history")
def sensor_history(limit: int = 100):

    # Giới hạn để tránh frontend yêu cầu quá nhiều dữ liệu
    if limit < 1:
        limit = 1

    if limit > 1000:
        limit = 1000

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT timestamp, temperature, humidity, fan_speed, outdoor_temp, outdoor_humidity
        FROM sensor_data
        ORDER BY id DESC
        LIMIT ?
    """, (limit,))

    rows = cursor.fetchall()

    conn.close()

    data = []

    # Đảo lại để dữ liệu đi từ cũ → mới
    for row in reversed(rows):

        data.append({
            "timestamp": row[0],
            "temperature": row[1],
            "humidity": row[2],
            "fan_speed": row[3],
            "outdoor_temp": row[4],
            "outdoor_humidity": row[5],
        })

    return {
        "count": len(data),
        "data": data
    }

# ==================================================
# SET FAN SPEED
# ==================================================

@app.post("/fan/speed")
def control_fan(data: FanSpeed):

    speed = data.speed

    # Test 0-100
    if speed < 0 or speed > 100:

        return {
            "success": False,
            "message": "Fan speed must be between 0 and 100"
        }

    try:

        # Gọi API này = ép tay -> tự chuyển sang MANUAL, RL dừng chọn action
        # (nhưng vẫn học ngầm từ dữ liệu thật, xem mqtt_service._run_rl_step)
        manual_override(speed)

        return {
            "success": True,
            "speed": speed,
            "mode": "manual",
            "message": f"Fan speed set to {speed}% (chuyển sang MANUAL)"
        }

    except Exception as e:

        return {
            "success": False,
            "message": str(e)
        }


# ==================================================
# TRẢ QUYỀN ĐIỀU KHIỂN LẠI CHO AI
# ==================================================

@app.post("/fan/auto")
def control_fan_auto():

    set_auto()

    return {
        "success": True,
        "mode": "auto",
        "message": "Đã chuyển lại AUTO, RL tiếp quản điều khiển quạt"
    }


# ==================================================
# TRẠNG THÁI HIỆN TẠI (mode, target, outdoor, state RL gần nhất)
# ==================================================

@app.get("/status")
def status():
    return get_status()
