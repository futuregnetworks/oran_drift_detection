# O-RAN Model Drift Detection and Retraining

Continuous-operation pipeline that detects **data/model drift** in an O-RAN network and **retrains the model automatically**
using the O-RAN SC AI/ML Framework (AIMLFW, L release). Built for the AIMLFW hackathon at IIT Dharwad.

![Drift detection](docs/images/drift_detection.png)

## How it works
```
 srsUE ──ZMQ── srsDU ──F1── srsCU ──N2/N3── Open5GS core
                 │ E2 (KPM)
          O-RAN SC near-RT RIC ── KPM xApp ──► InfluxDB (AIMLFW)
                                                   │
          AIMLFW Training Manager + Kubeflow ◄─────┤ feature group (Ul_Throughput)
          (LSTM train / retrain pipelines)         │
                    │ deploy (KServe)              ▼
              model service :30969 ──predict──► Dashboard (frontend/)
                                                   │ RMSE over sliding window > threshold
                                                   └──► drift flagged ──► retraining job
```
1. srsUE generates UL traffic with iperf; the DU's E2 agent reports UE throughput (KPM style 5).
2. The KPM xApp writes `Ul_Throughput` to InfluxDB.
3. An LSTM (look-ahead forecaster) is trained by an AIMLFW Kubeflow pipeline on the 5–10 Mbps traffic.
4. The dashboard compares actual and predicted throughput. When the windowed RMSE stays above the threshold
   (`RMSE_THRESHOLD = 4500`, `WINDOW_SIZE = 5`, `FLAG_VTH = 3`), it flags drift and triggers the retraining pipeline,
   then redeploys the new model.

## Repository layout
| Path | Contents |
|---|---|
| `ran/` | srsRAN CU/DU/UE/gNB ZMQ configs, start scripts, Dockerfile for prebuilt srsRAN binaries |
| `ric/` | KPM monitoring xApps that write to InfluxDB (drop into `oran-sc-ric`) |
| `data-collection/` | KPM output parsers, InfluxDB loaders, iperf traffic scripts |
| `ml-pipeline/` | Kubeflow notebooks: LSTM training, retraining, multi-output variant |
| `frontend/` | Drift monitoring dashboard (Chart.js + InfluxDB browser client) |
| `script-runner/` | Node/Express server that starts/stops the testbed scripts and streams their logs (SSE) |
| `datasets/` | Testbed throughput captures, operator KPI dataset, Spotlight sample (see `datasets/README.md`) |
| `docs/` | `RUNNING.md` (step-by-step run), `AIMLFW_API.md` (feature group, registration, training calls) |

## Upstream components
| Component | Version |
|---|---|
| [srsRAN_Project](https://github.com/srsran/srsRAN_Project) | `d90cd4e26dba7ad652d16006045eca25ea272315` |
| [srsRAN_4G](https://github.com/srsran/srsRAN_4G) (srsUE) | `ec29b0c1ff79cebcbe66caa6d6b90778261c42b8` |
| [oran-sc-ric](https://github.com/srsran/oran-sc-ric) | `e44a7ce239b3c908e842163f1d57cbb4ba43fd0a` |
| [Open5GS](https://open5gs.org) | system packages |
| O-RAN SC AIMLFW | L release |

Build srsRAN with ZMQ support (libzmq + czmq) following the upstream docs, then copy `ran/configs/*` next to the binaries.

## Configuration
Secrets are not in the repo.
- Python: copy `.env.example` → `.env`, set `INFLUXDB_URL` and `INFLUXDB_TOKEN`.
- Dashboard: copy `frontend/config.example.js` → `frontend/config.js`.

See [docs/RUNNING.md](docs/RUNNING.md) to run everything end to end.
