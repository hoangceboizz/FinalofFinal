import time
import threading
import paho.mqtt.client as mqtt

DEFAULT_KEEPALIVE = 60

#Class MQTTCLIENT
class MQTTClientWrapper:
    def __init__(self, broker, port=1883, topic="farmbot/state", username=None, password=None, client_id=None):
        self.broker = broker
        self.port = port
        self.topic = topic
        self.username = username
        self.password = password
        self.client = mqtt.Client(client_id=client_id)
        if username and password:
            self.client.username_pw_set(username, password)
        #Gọi client connect kết nối tới mqtt broker

        # Attach callbacks
        self.client.on_connect = self._on_connect
        self.client.on_disconnect = self._on_disconnect
        self.client.on_message = self._on_message

        # internal flags
        self._connected_flag = threading.Event()
        self._stop_reconnect = threading.Event()

    def _on_connect(self, client, userdata, flags, rc):
        #rc: return code => check connection
        if rc == 0:
            print("✅ MQTT: Kết nối thành công.")
            self._connected_flag.set()
            # subscribe nếu cần (có thể thay đổi ở runtime)
            try:
                client.subscribe(self.topic)
            except Exception as e:
                print("⚠️ Lỗi subscribe:", e)
        else:
            print(f"❌ MQTT: Kết nối trả về mã lỗi {rc}")

    def _on_disconnect(self, client, userdata, rc):
        print(f"⚠️ MQTT: Đã ngắt kết nối (rc={rc}).") 
        print(f"🔁 Thử reconnect...")
        self._connected_flag.clear()
        # reconnect sẽ được xử lý bởi background thread

    def _on_message(self, client, userdata, msg):
        print(f"📩 MQTT nhận từ {msg.topic}: {msg.payload.decode(errors='ignore')}")

    def connect(self, max_retries=5, retry_delay=5):
        """Kết nối và khởi động loop. Có background reconnect."""
        for attempt in range(1, max_retries + 1):
            try:
                self.client.connect(self.broker, self.port, DEFAULT_KEEPALIVE)
                self.client.loop_start()
                # đợi on_connect set flag trong vài giây
                if self._connected_flag.wait(timeout=10):
                    # start background reconnect monitor
                    threading.Thread(target=self._reconnect_monitor, daemon=True).start()
                    return True
                else:
                    print(f"❌ MQTT: Không nhận on_connect (thử {attempt}/{max_retries})")
            except Exception as e:
                print(f"❌ MQTT: Lỗi kết nối (thử {attempt}/{max_retries}): {e}")
            time.sleep(retry_delay)
        print("⛔ MQTT: Không thể kết nối sau nhiều lần thử.")
        return False

    def _reconnect_monitor(self):
        """Nếu mất kết nối, cố gắng reconnect mỗi vài giây. Dừng khi stop() được gọi."""
        while not self._stop_reconnect.is_set():
            if not self._connected_flag.is_set():
                try:
                    print("🔁 MQTT: Thử reconnect...")
                    self.client.reconnect()
                    # on_connect sẽ set flag
                    time.sleep(2)
                except Exception:
                    time.sleep(5)
            else:
                time.sleep(1)

    def publish(self, payload, topic=None, qos=0, retain=False, timeout=2):
        """Publish và chờ xác nhận publish (không block vô hạn). Trả về True nếu publish thành công."""
        if not topic:
            topic = self.topic
        if not self._connected_flag.is_set():
            print("⚠️ MQTT: Chưa kết nối. Bỏ publish.")
            return False
        try:
            info = self.client.publish(topic, payload, qos=qos, retain=retain)
            # info là MQTTMessageInfo
            # wait_for_publish sẽ block cho tới khi gửi xong (hoặc timeout)
            ok = info.wait_for_publish(timeout)
            if ok:
                # is_published sẽ trả True nếu đã publish (QoS 0 thường nhanh)
                if getattr(info, "is_published", lambda: True)():
                    return True
            print("⚠️ MQTT: publish không xác nhận kịp thời.")
            return False
        except Exception as e:
            print("❌ MQTT: Lỗi publish:", e)
            return False

    def stop(self):
        self._stop_reconnect.set()
        try:
            self.client.loop_stop()
            self.client.disconnect()
        except Exception:
            pass
