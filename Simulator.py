import paho.mqtt.client as mqtt
import json
import time
import random
import math
from datetime import datetime, timedelta

# PROJECT CONFIGURATION
METER_COUNT = 1000
MQTT_BROKER = "localhost"
MQTT_PORT = 1883
TOPIC_PREFIX = "energy/meters"

# CREATE MQTT CLIENT
client = mqtt.Client("energy_simulator", clean_session=True)
client.connect(MQTT_BROKER, MQTT_PORT, 60)
client.loop_start()

# GENERATE UNIQUE 10-DIGIT METER IDS
def generate_meter_ids(count):
    ids = set()

    while len(ids) < count:
        ids.add(str(random.randint(1000000000, 9999999999)))

    return list(ids)

meter_ids = generate_meter_ids(METER_COUNT)

# STORE CUMULATIVE ENERGY PER METER
cumulative_energy = {
    meter_id: random.uniform(1000, 50000)
    for meter_id in meter_ids
}

# REALISTIC DAILY USAGE PATTERN
def time_of_day_factor(hour, minute):
    t = hour + minute / 60.0

    base = 0.2
    morning_peak = 0.8 * math.exp(-0.5 * ((t - 8.0) / 1.0) ** 2)
    evening_peak = 1.0 * math.exp(-0.5 * ((t - 19.5) / 1.5) ** 2)

    return base + morning_peak + evening_peak

# GENERATE ONE READING FOR ONE METER
def generate_reading(meter_id, timestamp):
    factor = time_of_day_factor(timestamp.hour, timestamp.minute)

    meter_base = (int(meter_id) % 100) / 100.0
    base_power = 500 + meter_base * 3000

    power = base_power * factor * random.uniform(0.85, 1.15)
    voltage = random.gauss(230, 2.0)
    current = power / voltage
    frequency = random.gauss(50.0, 0.05)

    energy_kwh = (power / 1000) * (5 / 60)
    cumulative_energy[meter_id] += energy_kwh

    return {
        "meter_id": meter_id,
        "timestamp": timestamp.isoformat(),
        "power": round(power, 2),
        "voltage": round(voltage, 2),
        "current": round(current, 4),
        "frequency": round(frequency, 3),
        "energy": round(cumulative_energy[meter_id], 4)
    }

# SIMULATE 1 HOUR OF DATA
def simulate_realtime(duration_minutes=60):
    print(f"Simulating {METER_COUNT} meters for {duration_minutes} minutes")

    start_time = datetime.now()

    for interval in range(duration_minutes // 5):
        timestamp = start_time + timedelta(minutes=interval * 5)

        for meter_id in meter_ids:
            reading = generate_reading(meter_id, timestamp)
            topic = f"{TOPIC_PREFIX}/{meter_id}"

            client.publish(topic, json.dumps(reading), qos=2)

        print(f"Interval {interval + 1}: published 1000 readings at {timestamp.strftime('%H:%M')}")
        time.sleep(2)

    print("Simulation complete")

simulate_realtime(60)

client.loop_stop()
client.disconnect()