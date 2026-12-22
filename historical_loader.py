import os
import psycopg2
from psycopg2.extras import execute_values
import random
import math
from datetime import datetime, timedelta
import time

DB_CONFIG = {
    "host": os.getenv("PGHOST", "localhost"),
    "port": os.getenv("PGPORT", "5432"),
    "dbname": os.getenv("PGDATABASE", "iot_db"),
    "user": os.getenv("PGUSER", "postgres"),
}

METER_COUNT = 300
WEEKS = 2
BATCH_SIZE = 20000

def generate_meter_ids(count):
    ids = set()
    while len(ids) < count:
        ids.add(str(random.randint(1000000000, 9999999999)))
    return list(ids)

def time_of_day_factor(hour, minute):
    t = hour + minute / 60.0
    base = 0.2
    morning_peak = 0.8 * math.exp(-0.5 * ((t - 8.0) / 1.0) ** 2)
    evening_peak = 1.0 * math.exp(-0.5 * ((t - 19.5) / 1.5) ** 2)
    return base + morning_peak + evening_peak

meter_ids = generate_meter_ids(METER_COUNT)
cumulative_energy = {
    meter_id: random.uniform(1000, 50000)
    for meter_id in meter_ids
}

conn = psycopg2.connect(**DB_CONFIG)
cursor = conn.cursor()

start_date = datetime.now() - timedelta(weeks=WEEKS)
end_date = datetime.now()

current_time = start_date
batch = []
total_rows = 0

expected_rows = METER_COUNT * 288 * WEEKS * 7

print(f"Loading {WEEKS} weeks of smart meter data")
print(f"From: {start_date}")
print(f"To:   {end_date}")
print(f"Expected rows: {expected_rows:,}")

start_clock = time.time()

while current_time < end_date:
    factor = time_of_day_factor(current_time.hour, current_time.minute)

    for meter_id in meter_ids:
        meter_base = (int(meter_id) % 100) / 100.0
        base_power = 500 + meter_base * 3000

        power = base_power * factor * random.uniform(0.85, 1.15)
        voltage = random.gauss(230, 2.0)
        current = power / voltage
        frequency = random.gauss(50.0, 0.05)

        energy_kwh = (power / 1000) * (5 / 60)
        cumulative_energy[meter_id] += energy_kwh

        batch.append((
            meter_id,
            current_time.isoformat(),
            round(power, 2),
            round(voltage, 2),
            round(current, 4),
            round(frequency, 3),
            round(cumulative_energy[meter_id], 4)
        ))

    if len(batch) >= BATCH_SIZE:
        execute_values(cursor, """
            INSERT INTO energy_readings
            (meter_id, timestamp, power, voltage, current, frequency, energy)
            VALUES %s
        """, batch)

        conn.commit()
        total_rows += len(batch)

        elapsed = time.time() - start_clock
        print(
            f"Inserted {total_rows:,} rows | "
            f"Current timestamp: {current_time.strftime('%Y-%m-%d %H:%M')} | "
            f"Elapsed: {elapsed:.1f}s"
        )

        batch = []

    current_time += timedelta(minutes=5)

if batch:
    execute_values(cursor, """
        INSERT INTO energy_readings
        (meter_id, timestamp, power, voltage, current, frequency, energy)
        VALUES %s
    """, batch)

    conn.commit()
    total_rows += len(batch)

end_clock = time.time()

print(f"\nDone. Total inserted: {total_rows:,}")
print(f"Total loading time: {(end_clock - start_clock) / 60:.2f} minutes")

cursor.execute("SELECT COUNT(*) FROM energy_readings;")
print(f"Verified total rows in table: {cursor.fetchone()[0]:,}")

cursor.close()
conn.close()