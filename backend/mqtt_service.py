import json
import threading
# pyrefly: ignore [missing-import]
import paho.mqtt.client as mqtt
from config import (
    MQTT_BROKER,
    MQTT_PORT,
    TOPIC_SENSOR,
    TOPIC_FAN_CMD,
    TOPIC_FAN_STATUS,
    COMFORT_TARGET_C,
)

from database import save_sensor_data
import rl_agent
import outdoor

# ==================================================
# TRẠNG THÁI ĐIỀU KHIỂN (AUTO = RL quyết định, MANUAL = người dùng ép qua API)
# ==================================================
MODE_AUTO = "auto"
MODE_MANUAL = "manual"

# Sau bao nhiêu giây không có thao tác manual thì tự trả về AUTO
MANUAL_TIMEOUT_SECONDS = 5 * 60  # 5 phút

_mode = MODE_AUTO
_manual_speed = 0
_last_state = None
_last_action_idx = None
_last_fan_speed = None  # Tốc độ quạt thực tế nhận từ ESP32
_manual_timer: threading.Timer | None = None  # Timer tự động trả về AUTO

# [SỬA] _mode/_manual_speed/_last_state bị đọc/ghi từ 2 luồng khác nhau (luồng MQTT
# qua on_message, và luồng API qua manual_override/set_auto) không đồng bộ -> race
# condition: đúng lúc chuyển MANUAL, một tin cảm biến đến giữa chừng vẫn thấy _mode
# còn là AUTO, tự publish đè lên lệnh MANUAL vừa gửi. Lock này gộp "đọc mode + quyết
# định + publish" thành 1 khối nguyên tử, không cho 2 luồng chen vào giữa chừng nhau.
_state_lock = threading.Lock()


# ==================================================
# MQTT CONNECT
# ==================================================

def on_connect(client, userdata, flags, rc):

    if rc == 0:

        print("Connected to MQTT Broker")

        # Backend jusr revice sensor
        client.subscribe(TOPIC_SENSOR)

        # can subscribe status to know ESP32
        # what the percentage of running fan %
        client.subscribe(TOPIC_FAN_STATUS)

        print(f"Subscribed to: {TOPIC_SENSOR}")
        print(f"Subscribed to: {TOPIC_FAN_STATUS}")

    else:

        print(f"MQTT connection failed. Code: {rc}")


# ==================================================
# MQTT MESSAGE
# ==================================================

def on_message(client, userdata, msg):

    global _last_fan_speed

    print("\n========== MQTT MESSAGE ==========")

    print("Topic:", msg.topic)

    message = msg.payload.decode()

    print("Message:", message)

    # ==================================================
    # SENSOR DATA
    # ==================================================

    if msg.topic == TOPIC_SENSOR:

        try:

            data = json.loads(message)

            temperature = data["temperature"]
            humidity = data["humidity"]

            print(f"Temperature: {temperature} °C")
            print(f"Humidity: {humidity} %")

            # Lấy dữ liệu ngoài trời một lần, dùng chung cho cả lưu DB và RL
            outdoor_t, outdoor_rh = outdoor.get_outdoor()
            print(f"Outdoor: {outdoor_t} °C, {outdoor_rh} %RH")

            save_sensor_data(
                temperature,
                humidity,
                fan_speed=_last_fan_speed,
                outdoor_temp=outdoor_t,
                outdoor_humidity=outdoor_rh,
            )

            _run_rl_step(temperature, humidity, outdoor_t)

        except json.JSONDecodeError:

            print("Invalid sensor JSON:", message)

        except KeyError as e:

            print("Missing sensor field:", e)

    # ==================================================
    # FAN STATUS
    # ==================================================

    elif msg.topic == TOPIC_FAN_STATUS:

        try:

            speed = int(message)
            _last_fan_speed = speed

            print(f"Fan speed: {speed}%")

        except ValueError:

            print("Invalid fan status:", message)


# ==================================================
# SET FAN SPEED
# Backend → MQTT → ESP32
# ==================================================

def set_fan_speed(speed):

    global _last_fan_speed

    # Ensure the speed in 0-100
    speed = int(speed)

    if speed < 0 or speed > 100:

        raise ValueError(
            "Fan speed must be between 0 and 100"
        )

    print("\n========== FAN COMMAND ==========")

    print(f"Setting fan speed: {speed}%")

    # Lưu tốc độ lệnh ngay lập tức — không cần chờ ESP32 echo lại
    # (TOPIC_FAN_STATUS có thể không về nếu broker/ESP32 chậm)
    _last_fan_speed = speed

    # Send command to ESP32
    result = mqtt_client.publish(
        TOPIC_FAN_CMD,
        str(speed)
    )

    if result.rc == mqtt.MQTT_ERR_SUCCESS:

        print(
            f"Published {speed}% "
            f"to {TOPIC_FAN_CMD}"
        )

    else:

        print("Failed to publish fan command")


# ==================================================
# REINFORCEMENT LEARNING — chạy mỗi khi có 1 lần đọc cảm biến mới
# ==================================================

def _run_rl_step(temperature, humidity, outdoor_t=None):
    global _last_state, _last_action_idx

    if outdoor_t is None:
        outdoor_t, _ = outdoor.get_outdoor()
    state, reward, perceived = rl_agent.encode_state_and_reward(
        temperature, humidity, outdoor_t
    )

    # [SỬA] Gộp trong lock: từ lúc kiểm tra _mode đến lúc publish xong phải nguyên tử,
    # nếu không manual_override() ở luồng khác có thể đổi _mode ngay giữa 2 dòng này.
    with _state_lock:
        # Fine-tune off-policy: học từ action THẬT đã áp dụng ở lần đọc trước, bất kể
        # lúc đó là AUTO (RL tự chọn) hay MANUAL (người dùng ép qua API).
        if _last_state is not None and _last_action_idx is not None:
            rl_agent.update(_last_state, _last_action_idx, reward, state)

        if _mode == MODE_AUTO:
            action_idx = rl_agent.best_action_index(state)
            speed = rl_agent.index_to_speed(action_idx)
            set_fan_speed(speed)
        else:
            action_idx = rl_agent.speed_to_nearest_index(_manual_speed)

        _last_state = state
        _last_action_idx = action_idx

    print(
        f"[RL] indoor={temperature:.1f}C rh={humidity:.0f}% outdoor={outdoor_t:.1f}C "
        f"perceived={perceived:.1f}C mode={_mode} state={state} reward={reward:.2f}"
    )


# ==================================================
# CHUYỂN AUTO / MANUAL — gọi từ api.py
# ==================================================

def _cancel_manual_timer():
    """Hủy timer cũ nếu đang chạy."""
    global _manual_timer
    if _manual_timer is not None:
        _manual_timer.cancel()
        _manual_timer = None


def _schedule_auto_resume():
    """Đặt timer: sau MANUAL_TIMEOUT_SECONDS sẽ tự trả về AUTO."""
    global _manual_timer
    _cancel_manual_timer()
    _manual_timer = threading.Timer(MANUAL_TIMEOUT_SECONDS, set_auto)
    _manual_timer.daemon = True
    _manual_timer.start()
    mins = MANUAL_TIMEOUT_SECONDS // 60
    secs = MANUAL_TIMEOUT_SECONDS % 60
    print(f"[MANUAL] Sẽ tự động trả về AUTO sau {mins}p{secs:02d}s.")


def manual_override(speed):
    """Người dùng ép tốc độ qua API -> chuyển MANUAL, RL dừng chọn action nhưng vẫn
    học ngầm ở lần đọc cảm biến kế tiếp (xem _run_rl_step).
    Timer tự động trả về AUTO sau MANUAL_TIMEOUT_SECONDS giây,
    và được reset mỗi lần user chỉnh lại."""
    global _mode, _manual_speed
    with _state_lock:
        _mode = MODE_MANUAL
        _manual_speed = int(speed)
        set_fan_speed(_manual_speed)
    _schedule_auto_resume()  # Reset timer mỗi lần user chỉnh


def set_auto():
    """Trả quyền điều khiển lại cho RL (gọi thủ công hoặc do timer)."""
    global _mode
    _cancel_manual_timer()
    with _state_lock:
        _mode = MODE_AUTO
    print("[AUTO] Đã trả quyền điều khiển về RL.")


def get_status():
    outdoor_t, outdoor_rh = outdoor.get_outdoor()
    return {
        "mode": _mode,
        "manual_speed": _manual_speed,
        "comfort_target_c": COMFORT_TARGET_C,
        "outdoor_temp_c": outdoor_t,
        "outdoor_rh": outdoor_rh,
        "last_state": _last_state,
        "last_action_idx": _last_action_idx,
    }


# ==================================================
# START MQTT
# ==================================================

mqtt_client = None


def start_mqtt():

    global mqtt_client

    mqtt_client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION1)

    mqtt_client.on_connect = on_connect
    mqtt_client.on_message = on_message

    print("Connecting to MQTT Broker...")

    mqtt_client.connect(
        MQTT_BROKER,
        MQTT_PORT,
        60
    )

    mqtt_client.loop_start()

    print("MQTT service started")
