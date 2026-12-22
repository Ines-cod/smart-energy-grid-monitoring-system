# Smart energy monitoring

This project follows simulated electricity readings from individual meters to a dashboard. It explores how to store time-series data for two different tasks — checking recent readings and comparing consumption over longer periods.

## Data flow

```mermaid
flowchart LR
    A[Python meter simulator] --> B[MQTT broker]
    B --> C[Python subscriber]
    C --> D[(TimescaleDB)]
    E[Historical loader] --> D
    D --> F[Dash and Plotly]
```

## What to look at

- [Simulator](Simulator.py) generates readings for 1,000 simulated meters at five-minute intervals in simulated time. The default run represents one hour.
- [Subscriber](Subscriber.py) receives JSON messages over MQTT and writes them to the `energy_readings` table.
- [Historical loader](historical_loader.py) generates a separate history for longer comparisons and inserts records in batches.
- [Dashboard](dashboard.py) visualises recent readings, daily patterns and regional consumption. It also includes charts comparing query times and storage across database configurations.

## What the charts measure

The dashboard queries the database at startup. Restart it after loading new readings to refresh the plots. Its query-time and compression comparisons use fixed benchmark values from the project, so they will stay the same when you switch databases.

## Run locally

Use a fresh PostgreSQL database with TimescaleDB enabled and a local MQTT broker listening on port 1883. The simulator and subscriber both use localhost. Use only simulated data for this demo.

Install the Python packages in a virtual environment. The MQTT clients use the Paho 1.x constructor.

```sh
python -m pip install "paho-mqtt==1.6.1" psycopg2-binary dash plotly pandas
```

The default connection is to database `iot_db` on localhost port 5432 as `postgres`. Set `PGHOST`, `PGPORT`, `PGDATABASE` and `PGUSER` to override these defaults. Use a dedicated local role with read and insert access and configure its password in your PostgreSQL password file. Keep credentials outside the repository.

In the new database, create a table for the demo using a role with schema permissions.

```sql
CREATE TABLE energy_readings (
  meter_id text NOT NULL,
  timestamp timestamptz NOT NULL,
  power double precision,
  voltage double precision,
  current double precision,
  frequency double precision,
  energy double precision
);
SELECT create_hypertable('energy_readings', 'timestamp');
```

1. Start `python Subscriber.py` and wait for the broker connection.
2. In another terminal run `python Simulator.py`. The simulated hour is accelerated.
3. Check that rows arrived with `SELECT count(*) FROM energy_readings;`.
4. Run `python dashboard.py` and open the local address it prints.

The optional historical loader generates 14 days of five-minute readings for 300 meters, about 1.2 million rows. Run it only in a disposable database with sufficient capacity. Repeated runs append data.
