"""
MQTT Sensor Simulator - Giả lập cảm biến ESP32
================================================
Publish dữ liệu giả lập lên MQTT broker để test broker.py
mà KHÔNG cần phần cứng ESP32/Arduino.

Sử dụng:
    python simulator.py                    # Chế độ mặc định (mixed)
    python simulator.py --scenario jam     # Giả lập tắc nghẽn
    python simulator.py --scenario moving  # Giả lập xe di chuyển
    python simulator.py --scenario night   # Giả lập ban đêm
"""

import paho.mqtt.client as mqtt
import time
import random
import argparse
import os

# Config (dùng chung ENV với broker.py)
MQTT_BROKER = os.getenv("MQTT_BROKER", "broker.hivemq.com")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))

TOPIC_DISTANCE = "sensor/traffic/distance"
TOPIC_LDR = "sensor/ldr"


def simulate_moving(client, duration: int = 30):
    """Giả lập xe đang di chuyển (khoảng cách thay đổi liên tục)."""
    print(f"--- Scenario: XE DI CHUYEN ({duration}s) ---")
    distance = 10.0
    for _ in range(duration):
        distance += random.uniform(0.5, 3.0) * random.choice([1, -1])
        distance = max(0.5, min(50.0, distance))
        client.publish(TOPIC_DISTANCE, f"{distance:.2f}")
        print(f"  [DISTANCE] {distance:.2f}m")
        time.sleep(1)


def simulate_jam(client, duration: int = 30):
    """Giả lập tắc nghẽn (khoảng cách gần như không đổi)."""
    print(f"--- Scenario: TAC NGHEN ({duration}s) ---")
    base_distance = random.uniform(2.0, 5.0)
    for _ in range(duration):
        distance = base_distance + random.uniform(-0.1, 0.1)
        client.publish(TOPIC_DISTANCE, f"{distance:.2f}")
        print(f"  [DISTANCE] {distance:.2f}m (jam)")
        time.sleep(1)


def simulate_night(client, duration: int = 20):
    """Giả lập chuyển sang ban đêm (LDR giảm dần)."""
    print(f"--- Scenario: BAN DEM ({duration}s) ---")
    ldr = 3000
    for _ in range(duration):
        ldr = max(200, ldr - random.randint(100, 300))
        client.publish(TOPIC_LDR, str(ldr))
        print(f"  [LDR] {ldr}")
        time.sleep(1)


def simulate_mixed(client):
    """Giả lập kịch bản hỗn hợp: di chuyển → tắc nghẽn → di chuyển."""
    print("=== MIXED SCENARIO ===")
    simulate_moving(client, 15)
    simulate_jam(client, 15)
    simulate_moving(client, 10)
    simulate_night(client, 10)
    print("=== DONE ===")


def main():
    parser = argparse.ArgumentParser(description="MQTT Sensor Simulator")
    parser.add_argument("--scenario", choices=["moving", "jam", "night", "mixed"],
                        default="mixed", help="Kịch bản giả lập")
    parser.add_argument("--duration", type=int, default=30, help="Thời gian (giây)")
    args = parser.parse_args()

    client = mqtt.Client(client_id="sensor-simulator")
    print(f"Kết nối tới {MQTT_BROKER}:{MQTT_PORT}...")
    client.connect(MQTT_BROKER, MQTT_PORT)
    client.loop_start()

    scenarios = {
        "moving": lambda: simulate_moving(client, args.duration),
        "jam": lambda: simulate_jam(client, args.duration),
        "night": lambda: simulate_night(client, args.duration),
        "mixed": lambda: simulate_mixed(client),
    }

    try:
        scenarios[args.scenario]()
    except KeyboardInterrupt:
        print("\nDừng bởi người dùng")
    finally:
        client.loop_stop()
        client.disconnect()
        print("Đã ngắt kết nối")


if __name__ == "__main__":
    main()
