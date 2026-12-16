import os
import pandas as pd
from influxdb_client import InfluxDBClient
from influxdb_client.client.write_api import SYNCHRONOUS
import datetime


class INSERTDATA:
    def __init__(self):
        self.client = InfluxDBClient(
            url=os.getenv("INFLUXDB_URL", "http://10.230.4.52:31225"),
            token=os.getenv("INFLUXDB_TOKEN", "")
        )


def explode(df):
    for col in df.columns:
        if isinstance(df.iloc[0][col], list):
            df = df.explode(col)
        d = df[col].apply(pd.Series)
        df[d.columns] = d
        df = df.drop(col, axis=1)
    return df


def jsonToTable(df):
    df.index = range(len(df))
    cols = [col for col in df.columns if isinstance(df.iloc[0][col], (dict, list))]
    if len(cols) == 0:
        return df
    for col in cols:
        d = explode(pd.DataFrame(df[col], columns=[col]))
        d = d.dropna(axis=1, how='all')
        df = pd.concat([df, d], axis=1)
        df = df.drop(col, axis=1).dropna()
    return jsonToTable(df)


def time(df):
    # Convert 'Time' column (assumed to be seconds) to datetime and set it as index
    df['Time'] = pd.to_datetime(df['Time'], unit='s', errors='coerce')
    df = df.set_index('Time')
    return df


def populatedb():
    df = pd.read_json('ul_throughput_data_realtime_20to25MB_12000.json')

    df = jsonToTable(df)

    df = time(df)

    print("\n DataFrame dtypes:")
    print(df.dtypes)
    print("\n DataFrame head:")
    print(df.head(4))
    # Write to InfluxDB
    db = INSERTDATA()
    write_api = db.client.write_api(write_options=SYNCHRONOUS)
    write_api.write(bucket="RTData4", record=df, data_frame_measurement_name="driftmetricss", org="primary")


# Execute
populatedb()

