#!/usr/bin/env python3
import os

import argparse
import signal
import time
from lib.xAppBase import xAppBase
from influxdb_client import InfluxDBClient, Point
from influxdb_client.client.write_api import SYNCHRONOUS


class MyXapp(xAppBase):
    def __init__(self, config, http_server_port, rmr_port):
        super(MyXapp, self).__init__(config, http_server_port, rmr_port)

        self.influx_url = os.getenv("INFLUXDB_URL", "http://10.230.4.53:30086")
        self.influx_token = os.getenv("INFLUXDB_TOKEN", "")
        self.influx_org = "primary"
        self.influx_bucket = "DriftData_latest"

        self.influx_client = InfluxDBClient(
            url=self.influx_url,
            token=self.influx_token,
            org=self.influx_org
        )
        self.write_api = self.influx_client.write_api(write_options=SYNCHRONOUS)

    def insert_metric(self, e2_agent_id, ue_id, metric_name, value):
        if isinstance(value, list):
            for i, v in enumerate(value):
                point = Point("kpm_metric") \
                    .tag("e2_agent_id", e2_agent_id) \
                    .tag("ue_id", str(ue_id) if ue_id is not None else "unknown") \
                    .tag("metric", metric_name) \
                    .tag("index", str(i)) \
                    .field("value", float(v)) \
                    .time(time.time_ns())
                try:
                    self.write_api.write(bucket=self.influx_bucket, org=self.influx_org, record=point)
                    print(f"Abhishek: Inserted to InfluxDB: [agent={e2_agent_id}] [ue={ue_id}] [metric={metric_name}][i={i}] [value={v}]")
                except Exception as e:
                    print(f"Abhishek: Failed to insert list metric {metric_name}[{i}]: {e}")
        else:
            point = Point("kpm_metric") \
                .tag("e2_agent_id", e2_agent_id) \
                .tag("ue_id", str(ue_id) if ue_id is not None else "unknown") \
                .tag("metric", metric_name) \
                .field("value", float(value)) \
                .time(time.time_ns())
            try:
                self.write_api.write(bucket=self.influx_bucket, org=self.influx_org, record=point)
                print(f"Abhishek: Inserted to InfluxDB: [agent={e2_agent_id}] [ue={ue_id}] [metric={metric_name}] [value={value}]")
            except Exception as e:
                print(f"Abhishek: Failed to insert scalar metric {metric_name}: {e}")

    def my_subscription_callback(self, e2_agent_id, subscription_id, indication_hdr, indication_msg, kpm_report_style, ue_id):
        print(f"\nRIC Indication Received from {e2_agent_id} for Subscription ID: {subscription_id}, KPM Report Style: {kpm_report_style}")
        indication_hdr = self.e2sm_kpm.extract_hdr_info(indication_hdr)
        meas_data = self.e2sm_kpm.extract_meas_data(indication_msg)

        print("E2SM_KPM RIC Indication Content:")
        print("-ColletStartTime:", indication_hdr['colletStartTime'])

        granulPeriod = meas_data.get("granulPeriod", None)
        if granulPeriod:
            print("-granulPeriod:", granulPeriod)

        if kpm_report_style in [1, 2]:
            for metric_name, value in meas_data["measData"].items():
                print("--Metric: {}, Value: {}".format(metric_name, value))
                self.insert_metric(e2_agent_id, ue_id, metric_name, value)
        else:
            for ue_id, ue_meas_data in meas_data["ueMeasData"].items():
                print("--UE_id:", ue_id)
                granulPeriod = ue_meas_data.get("granulPeriod", None)
                if granulPeriod:
                    print("---granulPeriod:", granulPeriod)
                for metric_name, value in ue_meas_data["measData"].items():
                    print("---Metric: {}, Value: {}".format(metric_name, value))
                    self.insert_metric(e2_agent_id, ue_id, metric_name, value)

    @xAppBase.start_function
    def start(self, e2_node_id, kpm_report_style, ue_ids, metric_names):
        report_period = 1000
        granul_period = 1000
        callback = lambda agent, sub, hdr, msg: self.my_subscription_callback(agent, sub, hdr, msg, kpm_report_style, None)

        if kpm_report_style == 1:
            self.e2sm_kpm.subscribe_report_service_style_1(e2_node_id, report_period, metric_names, granul_period, callback)
        elif kpm_report_style == 2:
            callback = lambda agent, sub, hdr, msg: self.my_subscription_callback(agent, sub, hdr, msg, kpm_report_style, ue_ids[0])
            self.e2sm_kpm.subscribe_report_service_style_2(e2_node_id, report_period, ue_ids[0], metric_names, granul_period, callback)
        elif kpm_report_style == 5:
            if len(ue_ids) < 2:
                ue_ids.append(ue_ids[0] + 1)
            self.e2sm_kpm.subscribe_report_service_style_5(e2_node_id, report_period, ue_ids, metric_names, granul_period, callback)
        else:
            print(f"Unsupported report style: {kpm_report_style}")
            exit(1)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='My xApp')
    parser.add_argument("--config", type=str, default='', help="xApp config file path")
    parser.add_argument("--http_server_port", type=int, default=8092, help="HTTP server listen port")
    parser.add_argument("--rmr_port", type=int, default=4562, help="RMR port")
    parser.add_argument("--e2_node_id", type=str, default='gnbd_001_001_00019b_0', help="E2 Node ID")
    parser.add_argument("--ran_func_id", type=int, default=2, help="RAN function ID")
    parser.add_argument("--kpm_report_style", type=int, default=1, help="KPM report style")
    parser.add_argument("--ue_ids", type=str, default='0', help="UE ID(s)")
    parser.add_argument("--metrics", type=str, default='DRB.UEThpUl,DRB.UEThpDl', help="Metrics as CSV")

    args = parser.parse_args()
    ue_ids = list(map(int, args.ue_ids.split(",")))
    metrics = args.metrics.split(",")

    myXapp = MyXapp(args.config, args.http_server_port, args.rmr_port)
    myXapp.e2sm_kpm.set_ran_func_id(args.ran_func_id)

    signal.signal(signal.SIGQUIT, myXapp.signal_handler)
    signal.signal(signal.SIGTERM, myXapp.signal_handler)
    signal.signal(signal.SIGINT, myXapp.signal_handler)

    myXapp.start(args.e2_node_id, args.kpm_report_style, ue_ids, metrics)
