import os
import dash
from dash import dcc, html
import plotly.express as px
import pandas as pd
import psycopg2

DB_CONFIG = {
    "host": os.getenv("PGHOST", "localhost"),
    "port": os.getenv("PGPORT", "5432"),
    "dbname": os.getenv("PGDATABASE", "iot_db"),
    "user": os.getenv("PGUSER", "postgres"),
}

def run_query(query):
    conn = psycopg2.connect(**DB_CONFIG)
    df = pd.read_sql(query, conn)
    conn.close()
    return df

# 1. Real-time readings - last hour
last_hour_df = run_query("""
    SELECT timestamp, meter_id, power, voltage, current, frequency
    FROM energy_readings
    WHERE timestamp >= NOW() - INTERVAL '1 hour'
    ORDER BY timestamp DESC
    LIMIT 1000;
""")

# 2. Daily pattern: today vs yesterday
daily_pattern_df = run_query("""
    SELECT
        DATE(timestamp) AS day,
        time_bucket('1 hour', timestamp) AS hour,
        AVG(power) AS avg_power
    FROM energy_readings
    WHERE timestamp >= NOW() - INTERVAL '2 days'
    GROUP BY day, hour
    ORDER BY hour;
""")

# 3. Weekly trend
weekly_df = run_query("""
    SELECT
        time_bucket('1 day', timestamp) AS day,
        AVG(power) AS avg_power,
        SUM(energy) AS total_energy
    FROM energy_readings
    WHERE timestamp >= NOW() - INTERVAL '14 days'
    GROUP BY day
    ORDER BY day;
""")

# 4. Monthly usage by region
region_df = run_query("""
    SELECT
        SUBSTRING(meter_id FROM 1 FOR 1) AS region,
        SUM(energy) AS total_energy
    FROM energy_readings
    GROUP BY region
    ORDER BY region;
""")

# 5. Performance metrics - based on your measured results
performance_df = pd.DataFrame({
    "Query": ["Query 1", "Query 2", "Query 3", "Query 4"],
    "3h chunks": [828.954, 289.258, 2886.828, 279.391],
    "1-day chunks": [28.085, 139.525, 1055.601, 127.099],
    "1-week chunks": [126.563, 829.248, 1362.589, 169.571]
})

compression_df = pd.DataFrame({
    "Hypertable": ["1-day chunks", "3h chunks", "1-week chunks"],
    "Size_MB": [64, 128, 92]
})

app = dash.Dash(__name__)

fig_last_hour = px.line(
    last_hour_df,
    x="timestamp",
    y="power",
    color="meter_id",
    title="Real-time Meter Readings - Last Hour"
)

fig_daily = px.line(
    daily_pattern_df,
    x="hour",
    y="avg_power",
    color="day",
    title="Daily Consumption Pattern: Today vs Yesterday"
)

fig_weekly = px.line(
    weekly_df,
    x="day",
    y="avg_power",
    title="Weekly Average Power Trend"
)

fig_region = px.bar(
    region_df,
    x="region",
    y="total_energy",
    title="Monthly Energy Usage by Region"
)

fig_performance = px.bar(
    performance_df,
    x="Query",
    y=["3h chunks", "1-day chunks", "1-week chunks"],
    barmode="group",
    title="Query Execution Time Comparison by Chunk Strategy"
)

fig_compression = px.bar(
    compression_df,
    x="Hypertable",
    y="Size_MB",
    title="Storage Size After Compression"
)

app.layout = html.Div(
    style={"fontFamily": "Arial", "padding": "20px", "backgroundColor": "#f5f7fa"},
    children=[
        html.H1("Smart Energy Grid Monitoring Dashboard"),
        html.P("TimescaleDB-based monitoring and performance analysis dashboard."),

        html.Div([
            html.H3("Key Project Metrics"),
            html.P(f"Rows loaded: 1,209,600"),
            html.P("Best overall chunk strategy: 1-day chunks"),
            html.P("Raw query time: 215.272 ms | Continuous aggregate query time: 87.040 ms"),
        ], style={"backgroundColor": "white", "padding": "15px", "borderRadius": "10px"}),

        dcc.Graph(figure=fig_last_hour),
        dcc.Graph(figure=fig_daily),
        dcc.Graph(figure=fig_weekly),
        dcc.Graph(figure=fig_region),
        dcc.Graph(figure=fig_performance),
        dcc.Graph(figure=fig_compression),
    ]
)

if __name__ == "__main__":
    app.run(debug=True)