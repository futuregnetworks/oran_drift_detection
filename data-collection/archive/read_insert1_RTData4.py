import os
import pandas as pd
from influxdb_client import InfluxDBClient
from influxdb_client.client.write_api import SYNCHRONOUS

class INSERTDATA:
    def __init__(self):
        self.client = InfluxDBClient(
            url=os.getenv("INFLUXDB_URL", "http://10.230.4.50:30086"),
            token=os.getenv("INFLUXDB_TOKEN", ""),
            org="primary"
        )

def loaded_and_time_indexed_df():
    # Reads NDJSON: each line is a separate JSON object
#    df = pd.read_json('ul_throughput_data_realtime.json', lines=True)
    df = pd.read_json('ul_throughput_data_realtime_11to14MB_2400.json', lines=True)
    df['Timestamp'] = pd.to_datetime(df['Timestamp'], unit='s', errors='coerce')
    df = df.set_index('Timestamp')
    return df

def populatedb():
    df = loaded_and_time_indexed_df()
    print("\n DataFrame dtypes:")
    print(df.dtypes)
    print("\n DataFrame head:")
    print(df.head(4))
    db = INSERTDATA()
    write_api = db.client.write_api(write_options=SYNCHRONOUS)
    write_api.write(
        bucket="RTData4",
        record=df,
        data_frame_measurement_name="driftmetricss",
        org="primary"
    )
    print("Upload to remote InfluxDB complete.")

# Run the upload
populatedb()
