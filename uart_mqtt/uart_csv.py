import csv
import os
from datetime import datetime

CSV_FILE = "uart_log.csv"
CSV_HEADERS = ["timestamp", "x", "y", "state"]
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB

# Try to import fcntl (POSIX). If unavailable, skip locking.
try:
    import fcntl
    _HAS_FCNTL = True
except Exception:
    _HAS_FCNTL = False

def create_csv_if_not_exists():
    if not os.path.exists(CSV_FILE):
        with open(CSV_FILE, mode='w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(CSV_HEADERS)

def rotate_csv_file():
    if os.path.exists(CSV_FILE) and os.path.getsize(CSV_FILE) > MAX_FILE_SIZE:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        new_filename = f"uart_log_{timestamp}.csv"
        os.rename(CSV_FILE, new_filename)
        create_csv_if_not_exists()

def log_to_csv(x, y, state):
    rotate_csv_file()
    try:
        with open(CSV_FILE, mode='a', newline='') as f:
            if _HAS_FCNTL:
                try:
                    fcntl.flock(f, fcntl.LOCK_EX)
                except Exception:
                    pass
            writer = csv.writer(f)
            writer.writerow([datetime.now().isoformat(), x, y, state])
            f.flush()
            os.fsync(f.fileno())
            if _HAS_FCNTL:
                try:
                    fcntl.flock(f, fcntl.LOCK_UN)
                except Exception:
                    pass
    except Exception as e:
        print("⚠️ CSV: Lỗi ghi file:", e)

# tạo file khi import
create_csv_if_not_exists()
