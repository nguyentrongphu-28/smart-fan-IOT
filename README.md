# IoT Smart Cooling System Powered by Reinforcement Learning

An IoT-based cooling system that combines manual remote control (web app, physical switch, voice commands) with an **AI automatic mode** driven by a lightweight Q-learning agent. The agent decides fan speed based on real-time indoor sensor data and outdoor weather conditions, aiming to reach a comfortable temperature faster while saving energy.

> Authors: Phu Nguyen, Cuong Phan — School of Computing and Information Technology, Eastern International University

📄 Full research paper: [`EIUSC2026_FullPaper_IoT_Smart_Cooling_System.md`](./EIUSC2026_FullPaper_IoT_Smart_Cooling_System.md)

## Overview

Conventional cooling systems take time to reach a comfortable temperature and don't take advantage of outdoor conditions. This project addresses that by:

- Collecting **indoor temperature/humidity** via a DHT11 sensor on an ESP32.
- Fetching **outdoor temperature/humidity** from the free [Open-Meteo API](https://open-meteo.com/en/docs).
- Using a **49-state, 5-action Q-learning agent** (reward based on wet-bulb temperature) trained offline in simulation and fine-tuned online, to automatically set fan speed.
- Letting users switch to **manual mode** and control fan speed directly via web app, physical switch, or voice commands.

## Features

- 🌡️ Real-time indoor/outdoor temperature & humidity monitoring
- 🤖 Automatic mode: fan speed controlled by a Q-learning agent
- 🎛️ Manual mode: control via web dashboard, physical button, or voice
- 📊 Historical data & graphs (temperature, humidity, fan speed over time)
- 🌐 Remote access from outside the local network via Cloudflare Tunnel
- 📱 Responsive dashboard for both browser and mobile

## System Architecture

Three-tier architecture:

1. **ESP32 firmware** — reads DHT11 sensor, controls fan via PWM, communicates over MQTT (`WiFi.h`, `PubSubClient`, `DHT.h`).
2. **Backend (Python / FastAPI)** — REST API, MQTT service (Paho MQTT), SQLite storage, and the Q-learning control logic.
3. **Web dashboard (HTML/CSS/JS)** — live sensor data, mode control, voice commands, and history charts.

Communication flow: `ESP32 → MQTT (Mosquitto) → Backend (FastAPI) → Dashboard`, with Cloudflare Tunnel exposing the API publicly without a custom domain.

## Tech Stack

| Layer | Technologies |
|---|---|
| Hardware | ESP32 (DOIT DEVKIT V1), DHT11 sensor, 5V 4-pin PWM fan |
| Firmware | Arduino IDE, `WiFi.h`, `PubSubClient`, `DHT.h` |
| Backend | Python 3, FastAPI, Uvicorn, Paho MQTT, NumPy, Requests, SQLite |
| Messaging | Mosquitto (MQTT broker) |
| Remote access | Cloudflare Tunnel (`cloudflared`) |
| Weather data | Open-Meteo API |
| Dashboard | HTML, CSS, JavaScript |

## Getting Started

### Prerequisites

- ESP32 board + DHT11 sensor + 5V PWM fan
- Arduino IDE (with `WiFi.h`, `PubSubClient`, `DHT.h` libraries)
- Python 3.x
- Mosquitto MQTT broker
- (Optional) Cloudflare account for remote tunneling

### Backend setup

```bash
git clone https://github.com/<your-username>/smart-fan-IoT.git
cd smart-fan-IoT/backend
pip install -r requirements.txt
uvicorn main:app --reload
```

### ESP32 firmware

1. Open the firmware sketch in Arduino IDE.
2. Set your Wi-Fi credentials and MQTT broker address in `config.h` / `config.py`.
3. Upload to the ESP32 board.

### Dashboard

Open the web dashboard in your browser (served by the backend, or open `index.html` directly) and connect it to your backend's API URL.

## Database Schema

`sensor_data.db` (SQLite) stores:

| Field | Type | Description |
|---|---|---|
| id | INTEGER | Record sequence number |
| timestamp | TEXT | Time the data was recorded |
| temperature | REAL | Indoor temperature (DHT11) |
| humidity | REAL | Indoor humidity (DHT11) |
| fan_speed | INTEGER | Fan speed (0–100%) |
| outdoor_temp | REAL | Outdoor temperature (Open-Meteo) |
| outdoor_humidity | REAL | Outdoor humidity (Open-Meteo) |

## Results

Testing confirmed stable ESP32–MQTT–backend connectivity, accurate execution of manual fan-speed commands, and reasonable automatic fan-speed decisions from the Q-learning agent under varying indoor/outdoor conditions.

## Future Work

- Improve housing insulation / add dampers to reduce outdoor air infiltration
- Expand the reward function to jointly account for comfort, energy efficiency, and fan wear
- Explore finer-grained state representations or Deep Q-Networks, plus multi-room/multi-season testing

## License

This project is licensed under the [MIT License](./LICENSE).
