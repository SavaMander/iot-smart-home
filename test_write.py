from influxdb_client import InfluxDBClient, Point, WritePrecision
from influxdb_client.client.write_api import SYNCHRONOUS
import datetime
import time

# InfluxDB Configuration
INFLUXDB_URL = "http://localhost:8086"
INFLUXDB_TOKEN = "ZkHr6nReGvA3_6wWJYErZdwHaGmBWyzyh62xBOHlH8JNMQVA-vJsR5_viOqPbQUSNat3pR9DEXyld6XDq8OB9A=="
INFLUXDB_ORG = "IOTProjekat"
INFLUXDB_BUCKET = "iotBucket"

print("Starting client test...")

try:
    # Set up InfluxDB client and write API
    client = InfluxDBClient(url=INFLUXDB_URL, token=INFLUXDB_TOKEN, org=INFLUXDB_ORG)
    write_api = client.write_api(write_options=SYNCHRONOUS)

    # Create a test point
    test_point = Point("test_measurement") \
        .tag("device", "test_device") \
        .tag("name", "Test\ Sensor") \
        .field("value", 10.5) \
        .time(datetime.datetime.now(datetime.timezone.utc), WritePrecision.MS)

    print(f"DEBUG: Point to be written: {test_point.to_line_protocol()}")

    # Write the point
    write_api.write(bucket=INFLUXDB_BUCKET, record=test_point)
    print("SUCCESS: Data write call completed without error.")

    # Pause for a moment to ensure the server has time to process (not strictly necessary with SYNCHRONOUS, but good practice)
    time.sleep(1)

    # Verify the write with a query
    query_api = client.query_api()
    query = f'from(bucket:"{INFLUXDB_BUCKET}") |> range(start: -1m) |> filter(fn: (r) => r._measurement == "test_measurement")'
    tables = query_api.query(query, org=INFLUXDB_ORG)
    
    if tables:
        print("SUCCESS: Data successfully found in the database!")
        for table in tables:
            for record in table.records:
                print(f"Found record: {record.values}")
    else:
        print("FAILURE: Data not found in the database.")

    client.close()
    
except Exception as e:
    print(f"ERROR: An exception occurred: {e}")