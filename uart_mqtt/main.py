import json
import signal
import sys
import time
import threading

from mqtt_config import MQTTClientWrapper
from uart import UART
import uart_csv

# Cấu hình (thay đổi nếu cần)
UART_PORT = "/dev/serial0"
UART_BAUDRATE = 9600
MQTT_BROKER = "test.mosquitto.org"
MQTT_PORT = 1883
MQTT_TOPIC = "farmbot/state"
MQTT_USERNAME = None
MQTT_PASSWORD = None

# Tùy chỉnh
PUBLISH_QOS = 0
PUBLISH_RETAIN = False

stop_event = threading.Event()

def parse_line_to_xy(line):
    """
    Nhận một string như "12,34" hoặc "12.3,34.5" và trả về (x:int, y:int).
    Trả về None nếu không parse được.
    """
    if not line:
        return None
    # loại bỏ khoảng trắng, newline
    line = line.strip()
    # có thể Bot gửi kèm các ký tự khác, giữ phần số/ dấu phẩy
    if ',' not in line:
        return None
    try:
        parts = [p.strip() for p in line.split(',')]
        if len(parts) < 2:
            return None
        x = int(float(parts[0]))
        y = int(float(parts[1]))
        return x, y
    except Exception:
        return None

def uart_worker(uart, mqtt_client):
    gen = uart.lines()
    while not stop_event.is_set():
        try:
            item = next(gen)
        except StopIteration:
            break
        except Exception as e:
            print("⚠️ UART worker error:", e)
            time.sleep(0.1)
            continue

        if item is None:
            # không có dữ liệu
            time.sleep(0.05)
            continue
        line = item
        if line == "":
            # dòng nhưng decode lỗi — bỏ qua
            continue

        parsed = parse_line_to_xy(line)
        if parsed is None:
            print(f"⚠️ Dòng UART không hợp lệ: '{line}'")
            continue

        x, y = parsed
        payload = {
            "x": x,
            "y": y,
            "state": "Đang chạy Tọa độ"
        }
        json_payload = json.dumps(payload, ensure_ascii=False)
        # publish
        ok = mqtt_client.publish(json_payload, topic=MQTT_TOPIC, qos=PUBLISH_QOS, retain=PUBLISH_RETAIN)
        if ok:
            print(f"📤 Đã gửi MQTT: {json_payload}")
        else:
            print(f"❌ Không gửi được MQTT: {json_payload}")
        # log to CSV (song song)
        try:
            uart_csv.log_to_csv(x, y, payload["state"])
        except Exception as e:
            print("⚠️ Lỗi khi ghi CSV:", e)
        # cho 1 khoảng nhỏ
        time.sleep(0.01)

def main():
    # init mqtt
    mqtt_client = MQTTClientWrapper(
        broker=MQTT_BROKER,
        port=MQTT_PORT,
        topic=MQTT_TOPIC,
        username=MQTT_USERNAME,
        password=MQTT_PASSWORD
    )
    if not mqtt_client.connect():
        print("⛔ Không kết nối được MQTT. Thoát.")
        sys.exit(1)

    # init uart
    uart = UART(port=UART_PORT, baudrate=UART_BAUDRATE, timeout=1)
    if not uart.connect(retries=5, delay=2):
        print("⛔ Không mở được UART. Thoát.")
        mqtt_client.stop()
        sys.exit(1)

    # khởi worker thread
    t = threading.Thread(target=uart_worker, args=(uart, mqtt_client), daemon=True)
    t.start()

    def _signal_handler(sig, frame):
        print("🛑 Bắt tín hiệu dừng, đang tắt...")
        stop_event.set()

    signal.signal(signal.SIGINT, _signal_handler)
    signal.signal(signal.SIGTERM, _signal_handler)

    # Chờ stop khi chưa kết nối được 1 trong 2 _ MQTT hoặc UART
    try:
        while not stop_event.is_set():
            time.sleep(0.5)
    finally:
        print("🔧 Đang dừng dịch vụ...")
        mqtt_client.stop()
        uart.disconnect()
        t.join(timeout=2)
        print("✅ Đã dừng xong.")

if __name__ == "__main__":
    main()
