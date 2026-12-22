import os
import paho.mqtt.client as mqtt
import psycopg2
import json

# DATABASE CONNECTION
conn = psycopg2.connect(
    dbname=os.getenv("PGDATABASE", "iot_db"),
    user=os.getenv("PGUSER", "postgres"),
    host=os.getenv("PGHOST", "localhost"),
    port=os.getenv("PGPORT", "5432")
)

conn.autocommit = True
cursor = conn.cursor()

# MQTT SETTINGS
broker_url = "localhost"
broker_port = 1883
topic = "energy/meters/#"
client_id = "energy_subscriber"

def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print("Connected to EMQX broker")
        client.subscribe(topic, qos=2)
        print(f"Subscribed to topic: {topic}")
    else:
        print(f"Connection failed with code {rc}")

def on_message(client, userdata, msg):
    try:
        payload = msg.payload.decode()
        data = json.loads(payload)

        cursor.execute("""
            INSERT INTO energy_readings
            (meter_id, timestamp, power, voltage, current, frequency, energy)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (
            data["meter_id"],
            data["timestamp"],
            data["power"],
            data["voltage"],
            data["current"],
            data["frequency"],
            data["energy"]
        ))

        print(f"Stored reading from meter {data['meter_id']}")

    except Exception as e:
        print("Error storing message:", e)

client = mqtt.Client(client_id, clean_session=True)
client.on_connect = on_connect
client.on_message = on_message

client.connect(broker_url, broker_port, 60)

print("Subscriber running... waiting for smart meter data")
client.loop_forever()