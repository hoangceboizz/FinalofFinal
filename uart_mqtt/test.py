import json
import time
import serial
import paho.mqtt.client as mqtt

UART_PORT = "/dev/serial0"  # hoặc /dev/ttyUSB0 nếu dùng USB-UART
UART_BAUD = 9600
MQTT_BROKER = "test.mosquitto.org"
MQTT_PORT = 1883
TOPIC_PUB = "farmbot/listpos"

# ===== Kết nối UART =====
try:
    uart = serial.Serial(UART_PORT, UART_BAUD, timeout=1)
    print(f"✅ UART: Kết nối {UART_PORT} @ {UART_BAUD}")
except Exception as e:
    print(f"❌ Lỗi mở UART: {e}")
    exit(1)

# ===== MQTT Callbacks =====
def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print("✅ MQTT: Kết nối thành công")
    else:
        print(f"❌ MQTT: Lỗi kết nối, rc={rc}")

mqtt_client = mqtt.Client()
mqtt_client.on_connect = on_connect

try:
    mqtt_client.connect(MQTT_BROKER, MQTT_PORT, 60)
except Exception as e:
    print(f"❌ Lỗi kết nối MQTT: {e}")
    exit(1)

mqtt_client.loop_start()

# ===== Vòng lặp chính =====
try:
    while True:
        if uart.in_waiting > 0:
            line = uart.readline().decode(errors='ignore').strip()
            if not line:
                continue

            print(f"📡 UART nhận: {line}")
            try:
                data = json.loads(line)  # parse JSON từ Bot
                if "listPos" in data:
                    mqtt_client.publish(TOPIC_PUB, json.dumps(data))
                    print(f"📤 MQTT gửi: {data}")
            except json.JSONDecodeError:
                print("⚠️ Dữ liệu UART không phải JSON hợp lệ")
        time.sleep(0.05)

except KeyboardInterrupt:
    print("⏹ Dừng chương trình.")
finally:
    mqtt_client.loop_stop()
    uart.close()
