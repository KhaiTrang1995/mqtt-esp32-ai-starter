# 📡 Learning MQTT for IoT – From Basics to AI Integration

> A hands-on learning guide for applying the **MQTT Protocol** to **IoT (Internet of Things)** projects, combined with **AI** for real-time data analysis. Includes practical code samples using **ESP32**, **Arduino UNO**, and **Python**.


## 📖 Table of Contents

1. [What is MQTT?](#-what-is-mqtt)
2. [MQTT Architecture in IoT](#-mqtt-architecture-in-iot)
3. [Technologies & Hardware Used](#-technologies--hardware-used)
4. [Lesson 1 – ESP32 Publisher (Sending Sensor Data)](#-lesson-1--esp32-publisher-sending-sensor-data)
5. [Lesson 2 – Python Subscriber (Receiving Data)](#-lesson-2--python-subscriber-receiving-data)
6. [Lesson 3 – AI Prediction Integration](#-lesson-3--ai-prediction-integration)
7. [Lesson 4 – Arduino Assembly (Hardware Control)](#-lesson-4--arduino-assembly-hardware-control)
8. [Full System Architecture](#-full-system-architecture)
9. [Setup & Getting Started](#-setup--getting-started)
10. [Exercises & Extensions](#-exercises--extensions)
11. [References](#-references)


---


## 🧠 What is MQTT?

**MQTT (Message Queuing Telemetry Transport)** is a lightweight messaging protocol designed for resource-constrained IoT devices operating on low-bandwidth networks.

### Key Features

| Feature                | Description                                                  |
|------------------------|--------------------------------------------------------------|
| **Lightweight**        | Minimum 2-byte header, ideal for small devices               |
| **Publish/Subscribe**  | Decoupled communication between senders and receivers        |
| **Central Broker**     | All messages pass through a broker, no direct connection     |
| **QoS (Quality of Service)** | 3 levels: 0 (at most once), 1 (at least once), 2 (exactly once) |
| **Retain & LWT**       | Stores last message, notifies when a device disconnects      |

### MQTT vs HTTP for IoT

| Criteria           | MQTT                     | HTTP                      |
|--------------------|--------------------------|---------------------------|
| Connection Type    | Persistent (long-lived)  | Request-Response (short)  |
| Overhead           | Very low (~2 bytes)      | High (~700+ bytes header) |
| Real-time          | Yes (push)               | No (polling)              |
| IoT Suitability    | ✅ Excellent              | ⚠️ Limited               |
| Two-way            | ✅ Yes                    | Requires WebSocket        |


---


## 🏗 MQTT Architecture in IoT

```
┌──────────────────────────────────────────────────────────────┐
│                    MQTT ARCHITECTURE                         │
│                                                              │
│   ┌───────────┐          ┌──────────────┐                    │
│   │  ESP32    │─publish─▶│              │                    │
│   │ (Sensor)  │          │              │                    │
│   └───────────┘          │  MQTT Broker │                    │
│                          │  (HiveMQ)    │                    │
│   ┌───────────┐          │              │   ┌─────────────┐  │
│   │  ESP32 #2 │─publish─▶│              │──▶│  Python     │  │
│   │ (Sensor)  │          │              │   │  Subscriber │  │
│   └───────────┘          └──────────────┘   │  + AI       │  │
│                                             └─────────────┘  │
└──────────────────────────────────────────────────────────────┘
```

### Data Flow Explained

1. **Publisher (ESP32)**: Reads sensor data → publishes to a **topic**
2. **Broker (HiveMQ)**: Receives messages → forwards to all subscribers
3. **Subscriber (Python)**: Receives data → processes, analyzes, runs AI

### Understanding Topics

A topic is a "channel" used to categorize messages. Examples:

```
sensor/ldr              → Light sensor data
sensor/traffic/distance → Distance sensor data
traffic/status          → Processed traffic status
traffic/ai/prediction   → AI prediction results
```


---


## 🔧 Technologies & Hardware Used

| Component             | Role                                                     |
|-----------------------|----------------------------------------------------------|
| **ESP32**             | WiFi-enabled microcontroller, reads sensors, publishes MQTT |
| **Arduino UNO**       | Microcontroller for sensor signal processing (Assembly)  |
| **LDR Sensor**        | Light sensor – distinguishes day/night                   |
| **IR Sensor**         | Infrared sensor – detects vehicle presence               |
| **HiveMQ Broker**     | Free public MQTT Broker for learning                     |
| **Python + paho-mqtt**| Subscriber client + AI processing                       |
| **MQTT Explorer**     | Desktop tool for visual MQTT monitoring                  |
| **Arduino IDE**       | IDE for programming ESP32 (C/C++)                        |
| **Microchip Studio**  | IDE for Assembly programming on Arduino UNO              |


---


## 📘 Lesson 1 – ESP32 Publisher (Sending Sensor Data)

> **Goal**: Learn how ESP32 connects to WiFi, connects to an MQTT Broker, and publishes sensor data.

### How It Works

```
LDR Sensor → ESP32 (analogRead) → WiFi → MQTT Broker → Topic: sensor/ldr
```

### Sample Code: [`sketch_may15a.ino`](./sketch_may15a.ino)

```c
#include <WiFi.h>
#include <PubSubClient.h>

// ① WiFi Configuration
const char* ssid = "your_wifi";
const char* password = "your_password";

// ② MQTT Broker Configuration
const char* mqtt_server = "broker.hivemq.com";
const int mqtt_port = 1883;

WiFiClient espClient;
PubSubClient client(espClient);

// ③ Read sensor and publish
void loop() {
    int ldrValue = analogRead(35);       // Read LDR value
    char ldrStr[10];
    sprintf(ldrStr, "%d", ldrValue);
    client.publish("sensor/ldr", ldrStr); // Publish to topic
    delay(5000);                          // Send every 5 seconds
}
```

### Step-by-Step Explanation

| Step | Code                          | Purpose                               |
|------|-------------------------------|---------------------------------------|
| ①    | `WiFi.begin(ssid, password)`  | Connect ESP32 to WiFi                 |
| ②    | `client.setServer(...)`       | Point to MQTT Broker                  |
| ③    | `client.publish(topic, data)` | Send data to topic                    |

### Practice Exercises

- Replace LDR with a DHT11 temperature sensor, publish to topic `sensor/temperature`
- Add QoS level 1 to publish: `client.publish(topic, data, true)`


---


## 📗 Lesson 2 – Python Subscriber (Receiving Data)

> **Goal**: Learn how to write a Python client that subscribes to and receives data from MQTT.

### Simplest Sample Code

```python
import paho.mqtt.client as mqtt

# ① Callback when a message is received
def on_message(client, userdata, msg):
    print(f"Topic: {msg.topic} → Value: {msg.payload.decode()}")

# ② Create client and connect
client = mqtt.Client()
client.on_message = on_message
client.connect("broker.hivemq.com", 1883)

# ③ Subscribe to topic and listen
client.subscribe("sensor/ldr")
client.loop_forever()  # Infinite loop, waiting for messages
```

### Explanation

| Step | Purpose                                                        |
|------|----------------------------------------------------------------|
| ①    | Define a handler function for incoming messages                |
| ②    | Create an MQTT client and connect to the broker               |
| ③    | Subscribe to a topic, `loop_forever()` keeps the connection alive |

### Advanced: Subscribing to Multiple Topics

```python
# Subscribe to multiple topics at once
client.subscribe([
    ("sensor/ldr", 0),
    ("sensor/traffic/distance", 0),
    ("traffic/ai/prediction", 0),
])

def on_message(client, userdata, msg):
    if msg.topic == "sensor/ldr":
        print(f"Light: {msg.payload.decode()}")
    elif msg.topic == "sensor/traffic/distance":
        print(f"Distance: {msg.payload.decode()}m")
```


---


## 📕 Lesson 3 – AI Prediction Integration

> **Goal**: Learn how to combine MQTT + AI to analyze IoT data in real time.

### Concept

```
Sensor → MQTT → Python Subscriber → AI Model → Publish Results → Dashboard
```

Instead of just displaying raw data, we use AI to **analyze** and **predict** the current state.

### Sample Code: [`broker.py`](./broker.py)

The `broker.py` file implements a complete MQTT subscriber with AI prediction. Here are the core parts:

#### Step 1: Data Processing Class

```python
from collections import deque

class TrafficProcessor:
    def __init__(self):
        # Store data history for AI analysis
        self.distance_history = deque(maxlen=20)
        self.timestamp_history = deque(maxlen=20)

    def process_distance(self, distance: float) -> dict:
        """Process each distance value received."""
        self.distance_history.append(distance)
        self.timestamp_history.append(time.time())

        # Analyze: is the vehicle moving or stopped?
        # ... (see broker.py for full details)

        # When enough data is collected → run AI prediction
        if len(self.distance_history) >= 10:
            return self.ai_predict_congestion()
```

#### Step 2: AI Prediction Algorithm

```python
def ai_predict_congestion(self) -> dict:
    """
    Calculate average velocity from distance history.
    Classify: low / medium / high congestion.
    """
    velocities = []
    for i in range(1, len(self.distance_history)):
        dt = self.timestamp_history[i] - self.timestamp_history[i-1]
        if dt > 0:
            v = abs(self.distance_history[i] - self.distance_history[i-1]) / dt
            velocities.append(v)

    avg_velocity = sum(velocities) / len(velocities)

    if avg_velocity < 0.3:
        return {"congestion_level": "high", "confidence": 0.9}
    elif avg_velocity < 0.9:
        return {"congestion_level": "medium", "confidence": 0.6}
    else:
        return {"congestion_level": "low", "confidence": 0.8}
```

#### Step 3: Publish AI Results via MQTT

```python
def on_message(client, userdata, msg):
    result = processor.process_distance(float(msg.payload.decode()))

    # Publish status to a new topic
    client.publish("traffic/status", json.dumps(result))

    # Publish AI prediction separately
    if "ai_prediction" in result:
        client.publish("traffic/ai/prediction", json.dumps(result["ai_prediction"]))
```

### Sample Output (JSON)

```json
{
  "congestion_level": "high",
  "avg_velocity": 0.152,
  "variance": 0.00023,
  "confidence": 0.89,
  "samples": 15,
  "recommendation": "Severe congestion! Consider rerouting."
}
```

### AI Upgrade Path

| Level                 | Method                       | Description                                 |
|-----------------------|------------------------------|---------------------------------------------|
| **Beginner** ✅       | Rule-based (thresholds)      | As in sample code – simple, easy to understand |
| **Intermediate**      | Machine Learning             | sklearn (Random Forest, SVM)                |
| **Intermediate**      | Time Series                  | ARIMA, Facebook Prophet                     |
| **Advanced**          | Deep Learning                | LSTM, Transformer for time series           |
| **Edge AI**           | TensorFlow Lite              | Run model directly on ESP32                 |


---


## 📙 Lesson 4 – Arduino Assembly (Hardware Control)

> **Goal**: Understand low-level microcontroller programming (Assembly) for sensor signal processing.

### Sample Code: [`arduino_main.asm`](./arduino_main.asm)

```asm
; Read 2 sensors (IR + LDR signal) and control LED
; PB0 = IR sensor, PB1 = LDR signal from ESP32, PD7 = LED

main_loop:
    IN      temp, PINB          ; Read Port B
    ANDI    temp, 0b00000011    ; Mask bits PB0, PB1
    CPI     temp, 0b00000011    ; Both HIGH?
    BREQ    turn_on             ; Yes → turn LED on
    RJMP    turn_off            ; No → turn LED off

turn_on:
    SBI     PORTD, 7            ; Turn LED ON
    RJMP    main_loop

turn_off:
    CBI     PORTD, 7            ; Turn LED OFF
    RJMP    main_loop
```

### Truth Table

| IR Sensor (Car) | LDR Signal (Night) | LED (Street Light) |
|-----------------|---------------------|---------------------|
| LOW (No car)    | LOW (Day)           | OFF                 |
| LOW (No car)    | HIGH (Night)        | OFF                 |
| HIGH (Car)      | LOW (Day)           | OFF                 |
| HIGH (Car)      | HIGH (Night)        | **ON**              |


---


## 🏗 Full System Architecture

```
┌─────────────┐     IR Signal     ┌──────────────┐
│  IR Sensor  │──────────────────▶│              │
└─────────────┘                   │  Arduino UNO │──▶ LED (Street Light)
                                  │  (Assembly)  │
┌─────────────┐   LDR via ESP32   │              │
│  LDR Sensor │──┐                └──────────────┘
└─────────────┘  │
                 ▼
          ┌──────────────┐   MQTT    ┌────────────────┐
          │    ESP32     │──────────▶│  HiveMQ Broker │
          │  (Arduino C) │           └───────┬────────┘
          └──────────────┘                   │
                                             ▼
                                    ┌────────────────┐
                                    │   broker.py    │
                                    │ (Python + AI)  │
                                    └───────┬────────┘
                                            │ publish
                                   ┌────────┴────────┐
                                   ▼                 ▼
                          ┌──────────────┐  ┌──────────────┐
                          │traffic/status│  │traffic/ai/   │
                          │   (MQTT)     │  │ prediction   │
                          └──────────────┘  └──────────────┘
```

### MQTT Topics Map

| Topic                       | Direction | Publisher    | Subscriber   | Content                    |
|-----------------------------|-----------|--------------|--------------|----------------------------|
| `sensor/ldr`                | Inbound   | ESP32        | broker.py    | LDR value (0–4095)        |
| `sensor/traffic/distance`   | Inbound   | ESP32        | broker.py    | Distance (meters)          |
| `traffic/status`            | Outbound  | broker.py    | Dashboard    | Current traffic status     |
| `traffic/ai/prediction`     | Outbound  | broker.py    | Dashboard    | AI prediction result       |


---


## 🛠 Setup & Getting Started

### Prerequisites

- Python 3.8+ (for `broker.py`)
- Arduino IDE (for ESP32)
- Microchip Studio (for Arduino UNO, optional)
- MQTT Explorer (for monitoring, optional)
- Docker (optional, for self-hosted broker)

### Step 1: Install Python Dependencies

```bash
pip install paho-mqtt
```

### Step 2: Run the Subscriber

```bash
python broker.py
```

### Step 3: Upload Code to ESP32

1. Open `sketch_may15a.ino` in Arduino IDE
2. Install **PubSubClient** library (Library Manager)
3. Update `ssid` and `password` with your WiFi credentials
4. Upload to ESP32

### Step 4: Run with Docker (Optional)

```bash
# Start Mosquitto broker + subscriber
docker-compose up -d

# Run simulator to test without hardware
docker-compose --profile test run --rm simulator --scenario jam

# View subscriber logs
docker-compose logs -f subscriber
```

### Step 5: Monitor with MQTT Explorer

1. Download [MQTT Explorer](https://mqtt-explorer.com/)
2. Connect to broker: `broker.hivemq.com`, port `1883`
3. Subscribe to topics: `sensor/ldr`, `traffic/status`, `traffic/ai/prediction`
4. Monitor data live


---


## 🚀 Exercises & Extensions

### Suggested Exercises

| #  | Exercise                                                  | Difficulty  |
|----|-----------------------------------------------------------|-------------|
| 1  | Add a DHT11 temperature sensor, publish to a new topic    | ⭐           |
| 2  | Send Telegram notification when congestion is detected     | ⭐⭐         |
| 3  | Store data in Firebase/ThingSpeak                          | ⭐⭐         |
| 4  | Build a real-time web dashboard (Chart.js)                 | ⭐⭐⭐       |
| 5  | Replace rule-based AI with sklearn Random Forest           | ⭐⭐⭐       |
| 6  | Use TensorFlow Lite to run AI on ESP32                     | ⭐⭐⭐⭐     |
| 7  | Add camera + OpenCV for vehicle counting                   | ⭐⭐⭐⭐     |

### Future Development Ideas

- Build an Android app for real-time monitoring
- Use PIR instead of IR for more accurate vehicle detection
- Add SMS/voice alert system
- Deploy a private Mosquitto broker on Raspberry Pi
- Use MQTT over WebSocket for web applications


---


## 📚 References

### Core Documentation

- [MQTT Protocol Specification](https://mqtt.org/mqtt-specification/) – Official MQTT protocol spec
- [ESP32 Documentation](https://docs.espressif.com/) – ESP32 microcontroller docs
- [Paho MQTT Python](https://pypi.org/project/paho-mqtt/) – MQTT library for Python
- [PubSubClient Library](https://github.com/knolleary/pubsubclient) – MQTT library for Arduino/ESP32
- [HiveMQ Public Broker](https://www.hivemq.com/public-mqtt-broker/) – Free public broker

### Tools

- [Arduino IDE](https://www.arduino.cc/en/software)
- [Microchip Studio](https://www.microchip.com/en-us/tools-resources/develop/microchip-studio)
- [MQTT Explorer](https://mqtt-explorer.com/) – Visual MQTT message explorer
- [Arduino UNO Datasheet](https://store.arduino.cc/products/arduino-uno-rev3)

### Credits & Original Source

> The original **STAR (Street Traffic Auto Response)** project was developed by **[Zynaptics](https://github.com/Zynaptics)**.
> This repo was forked and extended with **AI prediction**, **Python broker**, and **learning documentation** by **TechSpherex** for the purpose of sharing knowledge about MQTT in IoT.

| Author                                          | Contribution                                        |
|-------------------------------------------------|-----------------------------------------------------|
| **[Zynaptics](https://github.com/Zynaptics)**  | Original STAR project – ESP32 + Arduino UNO + MQTT  |
| **TechSpherex**                                     | AI integration, Python broker, learning guide       |


---

> ⭐ If you found this guide helpful, please give it a star!
