import os
import argparse
import signal
import time
from influxdb_client import InfluxDBClient, Point
from influxdb_client.client.write_api import SYNCHRONOUS


class MyXapp():
    def __init__(self):

        self.influx_url = os.getenv("INFLUXDB_URL", "http://10.230.4.41:30086")
        self.influx_token = os.getenv("INFLUXDB_TOKEN", "")
        self.influx_org = "primary"
        self.influx_bucket = "RTData2"

        self.influx_client = InfluxDBClient(
            url=self.influx_url,
            token=self.influx_token,
            org=self.influx_org
        )
        self.write_api = self.influx_client.write_api(write_options=SYNCHRONOUS)

    # Modified insert_metric – now only accepts 'value'
    def insert_metric(self, value):
        if isinstance(value, list):
            for i, v in enumerate(value):
                if int(v)==0 or int(v)<=6000:
                    continue
                point = Point("driftmetricss") \
                    .field("Ul_Throughput", int(v)) \
                    .time(time.time_ns())
                try:
                    self.write_api.write(bucket=self.influx_bucket, org=self.influx_org, record=point)
                    print(f"Inserted to InfluxDB: [i={i}] [value={v}]")
                    time.sleep(1)
                except Exception as e:
                    print(f"Failed to insert list metric [{i}]: {e}")
        else:
            if int(value)==0 or int(value)<=6000:
                return
            point = Point("driftmetricss") \
                .field("Ul_Throughput", int(value)) \
                .time(time.time_ns())
            try:
                self.write_api.write(bucket=self.influx_bucket, org=self.influx_org, record=point)
                print(f"Inserted to InfluxDB: [value={value}]")
            except Exception as e:
                print(f"Failed to insert scalar metric: {e}")

a= MyXapp()
a.insert_metric([9800, 9900, 9500, 10000, 11000, 10500, 10800, 11500, 12000,16700, 17000, 19500, 21000,22200,23000,23500,23700,24000,24100,24200,24300,24600,24900,25000,25100,25050,25001,25010,25001,25010,25500,25000,25000,25000,25000,25200,25000,25000,25000,25000,25100,25200,25000])

