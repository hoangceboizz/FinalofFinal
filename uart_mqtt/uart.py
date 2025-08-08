import serial
import time
from datetime import datetime

class UART:
    def __init__(self, port="/dev/serial0", baudrate=9600, parity=serial.PARITY_NONE,
                 stopbits=serial.STOPBITS_ONE, bytesize=serial.EIGHTBITS, timeout=1):
        self.port = port
        self.baudrate = baudrate
        self.parity = parity
        self.stopbits = stopbits
        self.bytesize = bytesize
        self.timeout = timeout
        self.serial_connection = None

    def connect(self, retries=3, delay=2):
        for attempt in range(1, retries+1):
            try:
                self.serial_connection = serial.Serial(
                    port=self.port,
                    baudrate=self.baudrate,
                    parity=self.parity,
                    stopbits=self.stopbits,
                    bytesize=self.bytesize,
                    timeout=self.timeout
                )
                if self.serial_connection.is_open:
                    print(f"✅ UART: Đã mở {self.port} @ {self.baudrate} baud.")
                    # flush input to start clean
                    try:
                        self.serial_connection.reset_input_buffer()
                    except Exception:
                        pass
                    return True
            except Exception as e:
                print(f"❌ UART: Lỗi mở cổng (thử {attempt}/{retries}): {e}")
            time.sleep(delay)
        print("⛔ UART: Không thể mở cổng sau nhiều lần thử.")
        return False

    def lines(self, max_bytes=2048):
        """
        Generator: trả về từng dòng (strip) khi có newline. Nếu lỗi decode thì trả "".
        Dòng kết thúc bằng '\\n' hoặc khi đọc đủ max_bytes.
        """
        if not self.serial_connection or not self.serial_connection.is_open:
            raise RuntimeError("UART chưa kết nối.")
        while True:
            try:
                raw = self.serial_connection.readline(max_bytes)
                if not raw:
                    yield None  # không có dữ liệu, caller có thể sleep
                    continue
                try:
                    line = raw.decode('utf-8', errors='strict').strip()
                except UnicodeDecodeError:
                    # ghi log file thô nếu cần
                    try:
                        with open("uart_error.log", "a") as f:
                            f.write(f"{datetime.now().isoformat()} - UNICODE ERROR - {raw}\n")
                    except Exception:
                        pass
                    line = ""
                yield line
            except serial.SerialException as e:
                print("⚠️ UART: Lỗi khi đọc:", e)
                # thử reopen ngắn
                try:
                    self.serial_connection.close()
                except Exception:
                    pass
                time.sleep(1)
                # không raise để caller tiếp tục vòng
                yield None

    def disconnect(self):
        if self.serial_connection:
            try:
                self.serial_connection.close()
                print("✅ UART: Đóng cổng.")
            except Exception:
                pass
