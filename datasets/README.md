# Datasets

## `testbed/` — our O-RAN testbed captures (srsRAN + O-RAN SC RIC, KPM style 5)
1-second UE throughput reported by the KPM xApp (`DRB.UEThpUl` / `DRB.UEThpDl`, kbps), while srsUE sends UDP iperf traffic.
JSON files are newline-delimited: `{"Timestamp": <unix s>, "Ul_Throughput": <kbps>}`.

| File | Samples | Traffic profile |
|---|---|---|
| `ul_throughput_data_5to10MB.json` | 2,260 | UL 5–10 Mbps |
| `ul_throughput_data_20to25MB.json` | 2,270 | UL 20–25 Mbps |
| `ul_throughput_data_realtime_11to14MB_2400.json` | 2,257 | UL 11–14 Mbps |
| `ul_throughput_data_realtime_5to10MB_12000.json` | 11,373 | UL 5–10 Mbps, long run (training set) |
| `ul_throughput_data_realtime_20to25MB_12000.json` | 11,315 | UL 20–25 Mbps, long run (drifted distribution) |
| `ul_throughput_data.csv`, `dl_throughput_data_NZ.csv`, `uldl_throughput_data_NZ.csv` | 120–210 | early UL/DL captures (`NZ` = zero samples removed) |

The drift experiment trains the LSTM on the 5–10 Mbps data and then streams 20–25 Mbps data to trigger drift and retraining.
Load into InfluxDB with `data-collection/influxdb/read_insert1.py`.

## `kpi_tsfm/` — operator cell KPIs
`dataset_Only_KPIs_Final_v1.zip` contains one CSV (≈141 MB unzipped, 37 columns, 15-minute granularity):
handover attempts, cell/site code, cell-down %, DL PDCP volume, DL packet delay, DL PRB usage, VoLTE traffic,
UL SINR, timing-advance distribution (TA0–TA9), CQI, DL modulation shares (16/64/256QAM),
RRC/ERAB setup success rates and attempts, intra-frequency HO success rate.

> Note: the CSV has exactly 1,048,576 lines (Excel's row limit), so it may have been truncated when saved from Excel.

## `spotlight/` — gNB platform + radio telemetry with injected anomalies
Only `sample/` (one 1-UE baseline capture: `platform.csv` = per-thread CPU stats, `radio.csv` = windowed radio KPI statistics) is in git.
The full set (~815 MB) has this layout:
```
Spotlight/
├── Baseline/{1UE,5UE,7UE-Ping}/telco-2.csv.<start>...<end>.zip   (10-minute captures)
└── Anomaly/{MAC/MAC2, NETWORK, PDCP, RADIO, MIXED/mixed1..6, MIXED/MIXED_SHORT}/{platform,radio}.csv
```
Full download: **TODO — add link** (place it at `datasets/spotlight/full/`, which is git-ignored).

## TRACTOR — traffic classification KPIs (external)
From [genesys-neu/TRACTOR](https://github.com/genesys-neu/TRACTOR) (MIT), used at commit `f2f052c`:
```bash
git clone https://github.com/genesys-neu/TRACTOR datasets/tractor
git -C datasets/tractor checkout f2f052c
```
Cite: J. Groen et al., "TRACTOR: Traffic Analysis and Classification Tool for Open RAN," IEEE ICC 2024.
