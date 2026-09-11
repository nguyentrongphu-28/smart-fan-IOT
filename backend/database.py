import sqlite3
from datetime import datetime

DB_NAME = "sensor_data.db"


def init_database():
    conn = sqlite3.connect(DB_NAME)

    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sensor_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            temperature REAL NOT NULL,
            humidity REAL NOT NULL,
            fan_speed INTEGER,
            outdoor_temp REAL,
            outdoor_humidity REAL
        )
    """)

    # Migration: thêm cột nếu DB cũ chưa có (không mất dữ liệu)
    for col_def in [
        "ALTER TABLE sensor_data ADD COLUMN fan_speed INTEGER",
        "ALTER TABLE sensor_data ADD COLUMN outdoor_temp REAL",
        "ALTER TABLE sensor_data ADD COLUMN outdoor_humidity REAL",
    ]:
        try:
            cursor.execute(col_def)
        except sqlite3.OperationalError:
            pass  # Cột đã tồn tại, bỏ qua

    conn.commit()
    conn.close()


def save_sensor_data(temperature, humidity, fan_speed=None,
                     outdoor_temp=None, outdoor_humidity=None):
    conn = sqlite3.connect(DB_NAME)

    cursor = conn.cursor()

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    cursor.execute("""
        INSERT INTO sensor_data
        (timestamp, temperature, humidity, fan_speed, outdoor_temp, outdoor_humidity)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (timestamp, temperature, humidity, fan_speed, outdoor_temp, outdoor_humidity))

    conn.commit()
    conn.close()

    print(f"Saved to database (outdoor: {outdoor_temp}°C, {outdoor_humidity}%RH)")
