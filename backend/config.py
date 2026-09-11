MQTT_BROKER ="10.80.245.129" # "192.168.1.25"
MQTT_PORT = 1883

TOPIC_SENSOR = "smartcooling/sensor"
TOPIC_FAN_CMD = "smartcooling/fan/cmd"
TOPIC_FAN_STATUS = "smartcooling/fan/status"

# ========================================
# REINFORCEMENT LEARNING
# ========================================

# Nhiệt độ mục tiêu (comfort target) — CỐ ĐỊNH theo yêu cầu, sửa trực tiếp ở đây nếu cần.
COMFORT_TARGET_C = 27.0

# Mức quạt rời rạc gửi cho ESP32 (code.ino nhận "0".."100"). Số lượng phần tử PHẢI khớp
# EnvConfig.n_fan_levels trong fan_env.py (đang = 5).
FAN_LEVELS = [0, 25, 50, 75, 100]

Q_TABLE_PATH = "q_table.npy"   # tương đối so với thư mục backend/

FINETUNE_ALPHA = 0.15   # tốc độ học khi fine-tune online bằng dữ liệu MQTT thật
FINETUNE_GAMMA = 0.85   # discount factor
SAVE_EVERY = 20         # lưu lại q_table.npy sau mỗi N lần cập nhật online

# --- Thời tiết ngoài trời: Open-Meteo, MIỄN PHÍ, KHÔNG cần API key ---
# Toạ độ gần Đại học Quốc tế Miền Đông (EIU), Thủ Dầu Một, Bình Dương.
OUTDOOR_LAT = 10.98
OUTDOOR_LON = 106.65
# 15 phút/lần — thời tiết ngoài trời không đổi nhanh
OUTDOOR_REFRESH_SECONDS = 900
OUTDOOR_FALLBACK_TEMP_C = 29.0    # dùng khi gọi API lỗi hoặc mất mạng
OUTDOOR_FALLBACK_RH = 70.0
