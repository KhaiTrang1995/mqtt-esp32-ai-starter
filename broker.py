"""
MQTT Broker Client - Traffic Monitoring with AI Integration
============================================================
Nhận dữ liệu từ cảm biến khoảng cách qua MQTT, phân tích trạng thái giao thông
và tích hợp AI để dự đoán tắc nghẽn.

Tác giả gốc: Zynaptics (Zynaptics)
Mở rộng bởi: TechSpherex - Tích hợp AI & cải thiện kiến trúc code

Mục đích: Code mẫu để học cách áp dụng MQTT vào IoT + AI
"""

import paho.mqtt.client as mqtt
import time
import json
import logging
import os
import csv
from datetime import datetime
from collections import deque
from pathlib import Path

# ============================================================
# CẤU HÌNH LOGGING
# ============================================================
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
logger = logging.getLogger("TrafficMQTT")

# ============================================================
# CẤU HÌNH TỪ BIẾN MÔI TRƯỜNG (Environment Variables)
# Cho phép thay đổi config mà không cần sửa code.
# Ví dụ: MQTT_BROKER=192.168.1.100 python broker.py
# ============================================================
MQTT_BROKER = os.getenv("MQTT_BROKER", "broker.hivemq.com")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
MQTT_KEEPALIVE = int(os.getenv("MQTT_KEEPALIVE", "60"))

# Topics
TOPIC_DISTANCE = "sensor/traffic/distance"       # Nhận dữ liệu khoảng cách
TOPIC_LDR = "sensor/ldr"                          # Nhận dữ liệu ánh sáng (LDR)
TOPIC_STATUS = "traffic/status"                   # Publish trạng thái giao thông
TOPIC_AI_PREDICTION = "traffic/ai/prediction"     # Publish dự đoán AI

# ============================================================
# NGƯỠNG LOGIC
# ============================================================
STOP_THRESHOLD = float(os.getenv("STOP_THRESHOLD", "0.5"))
STOP_TIME_LIMIT = int(os.getenv("STOP_TIME_LIMIT", "5"))
LDR_NIGHT_THRESHOLD = int(os.getenv("LDR_NIGHT_THRESHOLD", "1000"))

# ============================================================
# AI CONFIG - Cấu hình cho mô hình AI đơn giản
# ============================================================
AI_WINDOW_SIZE = int(os.getenv("AI_WINDOW_SIZE", "20"))
AI_JAM_VELOCITY_THRESHOLD = float(os.getenv("AI_JAM_VELOCITY_THRESHOLD", "0.3"))

# Data logging
DATA_LOG_DIR = os.getenv("DATA_LOG_DIR", "./data_logs")


# ============================================================
# DATA LOGGER - Lưu dữ liệu ra CSV để phân tích offline
# Template: Thay đổi format hoặc đích lưu trữ (SQLite, InfluxDB...)
# ============================================================
class DataLogger:
    """
    Ghi dữ liệu cảm biến ra file CSV để phân tích offline.

    Ví dụ:
        logger = DataLogger("./data_logs")
        logger.log({"distance": 3.5, "status": "moving"})
    """

    def __init__(self, log_dir: str = DATA_LOG_DIR):
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self._current_file = None
        self._writer = None
        self._date = None

    def log(self, data: dict):
        """Ghi 1 dòng dữ liệu vào CSV (tự tạo file mới mỗi ngày)."""
        today = datetime.now().strftime("%Y-%m-%d")
        if today != self._date:
            self._rotate(today)
        if self._writer:
            self._writer.writerow(data)
            self._current_file.flush()

    def _rotate(self, date_str: str):
        if self._current_file:
            self._current_file.close()
        filepath = self.log_dir / f"traffic_{date_str}.csv"
        file_exists = filepath.exists()
        self._current_file = open(filepath, "a", newline="", encoding="utf-8")
        self._writer = csv.DictWriter(
            self._current_file,
            fieldnames=["timestamp", "distance", "ldr", "status",
                        "congestion_level", "avg_velocity", "confidence"]
        )
        if not file_exists:
            self._writer.writeheader()
        self._date = date_str

    def close(self):
        if self._current_file:
            self._current_file.close()


# ============================================================
# ALERT HANDLER - Template cảnh báo mở rộng
# Template: Thêm Telegram, Email, SMS, Webhook...
# ============================================================
class AlertHandler:
    """
    Xử lý cảnh báo khi phát hiện sự kiện quan trọng.
    Mở rộng bằng cách thêm các method send_* tương ứng.

    Ví dụ:
        alert = AlertHandler(cooldown=30)
        alert.check_and_alert("high", 0.9)
    """

    def __init__(self, cooldown: int = 60):
        self.cooldown = cooldown  # Giây giữa 2 lần alert
        self.last_alert_time = 0

    def check_and_alert(self, congestion_level: str, confidence: float):
        """Gửi cảnh báo nếu tắc nghẽn cao và đã qua cooldown."""
        if congestion_level != "high" or confidence < 0.7:
            return
        now = time.time()
        if now - self.last_alert_time < self.cooldown:
            return
        self.last_alert_time = now
        self._send_log_alert(congestion_level, confidence)
        # self._send_telegram(congestion_level, confidence)
        # self._send_webhook(congestion_level, confidence)

    def _send_log_alert(self, level: str, confidence: float):
        logger.warning(f"[ALERT] Congestion={level}, confidence={confidence:.0%}")

    # --- Template: Telegram Bot ---
    # def _send_telegram(self, level, confidence):
    #     import requests
    #     TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
    #     CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")
    #     text = f"Traffic Alert: {level} (confidence {confidence:.0%})"
    #     requests.post(f"https://api.telegram.org/bot{TOKEN}/sendMessage",
    #                   json={"chat_id": CHAT_ID, "text": text})

    # --- Template: Webhook (Discord, Slack, etc.) ---
    # def _send_webhook(self, level, confidence):
    #     import requests
    #     url = os.getenv("WEBHOOK_URL")
    #     requests.post(url, json={"congestion": level, "confidence": confidence})


# ============================================================
# LỚP XỬ LÝ DỮ LIỆU GIAO THÔNG (Traffic Data Processor)
# ============================================================
class TrafficProcessor:
    """
    Xử lý dữ liệu giao thông từ cảm biến.
    
    Ví dụ sử dụng:
        processor = TrafficProcessor()
        processor.process_distance(3.5)
        processor.process_distance(3.5)  # Không đổi
        # Sau 5 giây → phát hiện xe dừng
    """
    
    def __init__(self):
        self.last_distance = None
        self.last_move_time = time.time()
        self.is_stopped = False
        self.is_night = False
        self.current_ldr = 0
        
        # Lưu lịch sử dữ liệu cho AI phân tích
        self.distance_history = deque(maxlen=AI_WINDOW_SIZE)
        self.timestamp_history = deque(maxlen=AI_WINDOW_SIZE)
        
        # Data logger & alert handler
        self.data_logger = DataLogger()
        self.alert_handler = AlertHandler(cooldown=60)
        
        # Thống kê
        self.stats = {
            "total_messages": 0,
            "stop_events": 0,
            "move_events": 0,
            "ai_predictions": 0,
            "start_time": datetime.now().isoformat()
        }
    
    def process_distance(self, distance: float) -> dict:
        """
        Xử lý dữ liệu khoảng cách từ cảm biến.
        
        Args:
            distance: Khoảng cách đo được (mét)
        
        Returns:
            dict: Kết quả phân tích gồm status, distance, is_stopped, ...
            
        Ví dụ:
            >>> result = processor.process_distance(2.5)
            >>> print(result["status"])  # "moving" hoặc "stopped"
        """
        current_time = time.time()
        self.stats["total_messages"] += 1
        
        # Lưu vào lịch sử cho AI
        self.distance_history.append(distance)
        self.timestamp_history.append(current_time)
        
        result = {
            "distance": distance,
            "timestamp": datetime.now().isoformat(),
            "is_night": self.is_night,
            "status": "unknown"
        }
        
        if self.last_distance is not None:
            diff = abs(distance - self.last_distance)
            
            if diff > STOP_THRESHOLD:
                # Xe đang di chuyển
                self.last_move_time = current_time
                if self.is_stopped:
                    logger.info(f"Xe bắt đầu di chuyển. Khoảng cách: {distance:.2f}m")
                    self.is_stopped = False
                    self.stats["move_events"] += 1
                result["status"] = "moving"
            else:
                # Khoảng cách không đổi đáng kể
                if not self.is_stopped and (current_time - self.last_move_time) > STOP_TIME_LIMIT:
                    logger.warning(f"Xe đang DỪNG (Traffic Jam!). Khoảng cách: {distance:.2f}m")
                    self.is_stopped = True
                    self.stats["stop_events"] += 1
                result["status"] = "stopped" if self.is_stopped else "slow"
        
        self.last_distance = distance
        result["is_stopped"] = self.is_stopped
        
        # Chạy AI prediction nếu đủ dữ liệu
        if len(self.distance_history) >= AI_WINDOW_SIZE // 2:
            ai_result = self.ai_predict_congestion()
            result["ai_prediction"] = ai_result
            # Kiểm tra cảnh báo
            self.alert_handler.check_and_alert(
                ai_result.get("congestion_level", "unknown"),
                ai_result.get("confidence", 0)
            )
        
        # Ghi log ra CSV
        self.data_logger.log({
            "timestamp": result["timestamp"],
            "distance": distance,
            "ldr": self.current_ldr,
            "status": result["status"],
            "congestion_level": result.get("ai_prediction", {}).get("congestion_level", ""),
            "avg_velocity": result.get("ai_prediction", {}).get("avg_velocity", ""),
            "confidence": result.get("ai_prediction", {}).get("confidence", ""),
        })
        
        return result
    
    def process_ldr(self, ldr_value: int):
        """
        Xử lý dữ liệu cảm biến ánh sáng (LDR).
        
        Args:
            ldr_value: Giá trị analog từ LDR (0-4095 cho ESP32)
            
        Ví dụ:
            >>> processor.process_ldr(800)   # Ban đêm
            >>> processor.process_ldr(3000)  # Ban ngày
        """
        self.current_ldr = ldr_value
        was_night = self.is_night
        self.is_night = ldr_value < LDR_NIGHT_THRESHOLD
        
        if was_night != self.is_night:
            status = "🌙 Ban đêm" if self.is_night else "☀️ Ban ngày"
            logger.info(f"{status} - LDR: {ldr_value}")
    
    # ============================================================
    # AI PREDICTION - Thuật toán dự đoán tắc nghẽn đơn giản
    # ============================================================
    def ai_predict_congestion(self) -> dict:
        """
        AI Prediction: Dự đoán tắc nghẽn giao thông.
        
        Thuật toán: Tính vận tốc trung bình dựa trên sự thay đổi khoảng cách
        theo thời gian. Nếu vận tốc quá thấp → có khả năng tắc nghẽn.
        
        Đây là mô hình AI đơn giản (rule-based). Trong thực tế, bạn có thể
        thay thế bằng:
        - Machine Learning (sklearn, TensorFlow Lite)
        - Time Series Analysis (ARIMA, Prophet)
        - Deep Learning (LSTM, Transformer)
        
        Returns:
            dict: {
                "congestion_level": "low" | "medium" | "high",
                "avg_velocity": float,
                "confidence": float,
                "recommendation": str
            }
            
        Ví dụ:
            >>> result = processor.ai_predict_congestion()
            >>> print(result["congestion_level"])  # "high"
            >>> print(result["recommendation"])    # "Nên chuyển hướng..."
        """
        if len(self.distance_history) < 3:
            return {"congestion_level": "unknown", "confidence": 0.0}
        
        # Tính vận tốc trung bình (m/s) từ lịch sử
        velocities = []
        distances = list(self.distance_history)
        timestamps = list(self.timestamp_history)
        
        for i in range(1, len(distances)):
            dt = timestamps[i] - timestamps[i - 1]
            if dt > 0:
                velocity = abs(distances[i] - distances[i - 1]) / dt
                velocities.append(velocity)
        
        if not velocities:
            return {"congestion_level": "unknown", "confidence": 0.0}
        
        avg_velocity = sum(velocities) / len(velocities)
        
        # Tính độ biến thiên (variance) - thể hiện mức độ ổn định
        variance = sum((v - avg_velocity) ** 2 for v in velocities) / len(velocities)
        
        # Phân loại mức tắc nghẽn
        if avg_velocity < AI_JAM_VELOCITY_THRESHOLD:
            congestion = "high"
            confidence = min(0.95, 0.7 + (1 - avg_velocity / AI_JAM_VELOCITY_THRESHOLD) * 0.25)
            recommendation = "Tắc nghẽn nghiêm trọng! Nên chuyển hướng di chuyển."
        elif avg_velocity < AI_JAM_VELOCITY_THRESHOLD * 3:
            congestion = "medium"
            confidence = 0.6
            recommendation = "🟡 Giao thông đông đúc. Lưu ý giảm tốc độ."
        else:
            congestion = "low"
            confidence = 0.8
            recommendation = "🟢 Giao thông thông thoáng."
        
        self.stats["ai_predictions"] += 1
        
        result = {
            "congestion_level": congestion,
            "avg_velocity": round(avg_velocity, 3),
            "variance": round(variance, 5),
            "confidence": round(confidence, 2),
            "samples": len(velocities),
            "recommendation": recommendation,
            "timestamp": datetime.now().isoformat()
        }
        
        logger.info(f"AI Prediction: {congestion.upper()} "
                     f"(velocity={avg_velocity:.3f} m/s, confidence={confidence:.0%})")
        
        return result
    
    def get_stats(self) -> dict:
        """Trả về thống kê hoạt động của hệ thống."""
        return {**self.stats, "current_time": datetime.now().isoformat()}


# ============================================================
# MQTT CALLBACKS
# ============================================================
processor = TrafficProcessor()


def on_connect(client, userdata, flags, rc):
    """Callback khi kết nối thành công đến MQTT Broker."""
    if rc == 0:
        logger.info(f"✅ Đã kết nối thành công đến {MQTT_BROKER}")
        # Subscribe nhiều topic
        topics = [
            (TOPIC_DISTANCE, 0),
            (TOPIC_LDR, 0),
        ]
        client.subscribe(topics)
        logger.info(f"📡 Đã subscribe: {[t[0] for t in topics]}")
    else:
        logger.error(f"Kết nối thất bại với mã lỗi: {rc}")


def on_disconnect(client, userdata, rc):
    """Callback khi mất kết nối – tự động reconnect."""
    logger.warning(f"Mất kết nối (rc={rc}). Đang thử kết nối lại...")
    if rc != 0:
        retry_delay = 5
        while True:
            try:
                logger.info(f"Reconnect sau {retry_delay}s...")
                time.sleep(retry_delay)
                client.reconnect()
                logger.info("Reconnect thành công!")
                break
            except Exception as e:
                logger.error(f"Reconnect thất bại: {e}")
                retry_delay = min(retry_delay * 2, 60)  # Exponential backoff, max 60s


def on_message(client, userdata, msg):
    """
    Callback khi nhận được message từ MQTT.
    
    Xử lý các topic:
    - sensor/traffic/distance: Dữ liệu khoảng cách
    - sensor/ldr: Dữ liệu ánh sáng
    """
    topic = msg.topic
    
    try:
        payload = msg.payload.decode("utf-8")
        
        if topic == TOPIC_DISTANCE:
            # Xử lý dữ liệu khoảng cách
            distance = float(payload)
            result = processor.process_distance(distance)
            
            # Publish kết quả phân tích lên topic status
            client.publish(TOPIC_STATUS, json.dumps(result, ensure_ascii=False))
            
            # Nếu có AI prediction, publish riêng
            if "ai_prediction" in result:
                client.publish(
                    TOPIC_AI_PREDICTION,
                    json.dumps(result["ai_prediction"], ensure_ascii=False)
                )
        
        elif topic == TOPIC_LDR:
            # Xử lý dữ liệu LDR
            ldr_value = int(payload)
            processor.process_ldr(ldr_value)
        
        else:
            logger.debug(f"Topic không xử lý: {topic} → {payload}")
    
    except ValueError as e:
        logger.error(f"Dữ liệu không đúng định dạng từ {topic}: {e}")
    except Exception as e:
        logger.error(f"Lỗi xử lý message: {e}", exc_info=True)


# ============================================================
# KHỞI CHẠY CLIENT
# ============================================================
def main():
    """
    Hàm chính khởi chạy MQTT Client.
    
    Sử dụng:
        $ python broker.py
        
    Hoặc import và gọi:
        from broker import main
        main()
    """
    # Tạo MQTT Client
    client = mqtt.Client(client_id="traffic-monitor-ai", clean_session=True)
    
    # Gán callbacks
    client.on_connect = on_connect
    client.on_disconnect = on_disconnect
    client.on_message = on_message
    
    # (Tùy chọn) Cấu hình xác thực nếu dùng broker riêng
    # client.username_pw_set("username", "password")
    
    # (Tùy chọn) Cấu hình TLS/SSL cho kết nối bảo mật
    # client.tls_set()
    
    logger.info(f"🔌 Đang kết nối tới Broker {MQTT_BROKER}:{MQTT_PORT}...")
    
    try:
        client.connect(MQTT_BROKER, MQTT_PORT, MQTT_KEEPALIVE)
        logger.info(" Bắt đầu vòng lặp nhận dữ liệu (Ctrl+C để dừng)")
        client.loop_forever()
    except KeyboardInterrupt:
        logger.info("Dừng bởi người dùng")
        stats = processor.get_stats()
        logger.info(f"Thống kê: {json.dumps(stats, indent=2, ensure_ascii=False)}")
    except ConnectionRefusedError:
        logger.error(f"Không thể kết nối đến {MQTT_BROKER}:{MQTT_PORT}")
    except Exception as e:
        logger.error(f"Lỗi: {e}", exc_info=True)
    finally:
        processor.data_logger.close()
        client.disconnect()
        logger.info("Đã ngắt kết nối")


if __name__ == "__main__":
    main()