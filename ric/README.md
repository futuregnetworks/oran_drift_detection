# RIC and xApps

Built on [srsran/oran-sc-ric](https://github.com/srsran/oran-sc-ric) at commit
`e44a7ce239b3c908e842163f1d57cbb4ba43fd0a` (O-RAN SC i-release images).

```bash
git clone https://github.com/srsran/oran-sc-ric && cd oran-sc-ric
git checkout e44a7ce239b3c908e842163f1d57cbb4ba43fd0a
cp ../oran-drift-detection/ric/xapps/* xApps/python/
docker compose up
```

| File | Purpose |
|---|---|
| `kpm_mon_xapp_v2_test1.py` | **Used in the demo.** Subscribes to `DRB.UEThpDl`/`DRB.UEThpUl` (KPM report style 5) and writes non-zero UL throughput (> 6000 kbps) to InfluxDB as `driftmetricss.Ul_Throughput`. |
| `kpm_mon_xapp_v2.py` | Generic version: writes every KPM metric with `e2_agent_id`/`ue_id`/`metric` tags. |
| `kpm_mon_xapp_v1.py` | First InfluxDB-enabled version. |
| `realTime.py` | Host-side wrapper: runs the xApp, parses its output, caches the last sample in Redis and pushes to InfluxDB. |
| `run_xapp.sh` | `docker-compose exec python_xapp_runner ./kpm_mon_xapp_v2_test1.py --metrics=DRB.UEThpDl,DRB.UEThpUl --kpm_report_style=5` |

The xApps need `influxdb-client` inside the `python_xapp_runner` container
(`pip install influxdb-client`) and `INFLUXDB_URL` / `INFLUXDB_TOKEN` set.

`archive/` keeps earlier experiment variants (test copies, the upstream `kpm_mon_xapp.py`/`simple_mon_xapp.py` with InfluxDB imports, `realTimeData.py`).
