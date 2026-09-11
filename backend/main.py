import time
from outdoor import get_outdoor
from mqtt_service import start_mqtt
from database import init_database

if __name__ == "__main__":
    init_database()
    start_mqtt()
    get_outdoor()

    # start_mqtt() chỉ khởi động MQTT loop chạy NỀN (loop_start) rồi trả về ngay —
    # cần vòng lặp này để giữ tiến trình sống, nếu không script sẽ thoát luôn.
    while True:
        time.sleep(1)
