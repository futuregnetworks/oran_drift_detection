# O-RAN Model Drift Detection and Retraining

Continuous-operation pipeline that detects **data/model drift** in an O-RAN network and **retrains the model automatically**
using the O-RAN SC AI/ML Framework (AIMLFW, L release). Built for the AIMLFW hackathon at IIT Dharwad.

Based on: V. Gudepu et al., "The drift handling framework for open radio access networks: An experimental evaluation," *Computer Networks*, vol. 243, 110290, 2024.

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
| `docs/` | `RUNNING.md` (step-by-step run), `AIMLFW_API.md` (API calls), `AIMLFW_L_release_setup_guide.pdf` (full AIMLFW install + drift service guide, credentials redacted), `paper/` (demo paper draft), `logs/` (RIC bring-up output) |
| `external/` | Upstream projects as git submodules pinned to the exact commits used |

## Upstream components (git submodules in `external/`)
```bash
git clone --recurse-submodules https://github.com/futuregnetworks/oran_drift_detection.git
# or, in an existing clone:
git submodule update --init --recursive
```
| Submodule | Upstream | Commit |
|---|---|---|
| `external/srsRAN_Project` | srsran/srsRAN_Project | `d90cd4e26dba7ad652d16006045eca25ea272315` |
| `external/srsRAN_4G` (srsUE) | srsran/srsRAN_4G | `ec29b0c1ff79cebcbe66caa6d6b90778261c42b8` |
| `external/libzmq` | zeromq/libzmq | `3e5ce5c1cd75bd93b2ab51d98e0239eb8628b953` |
| `external/czmq` | zeromq/czmq | `1670d541684fee4b73d09269177ab7207961d2e3` |
| `external/oran-sc-ric` | srsran/oran-sc-ric | `e44a7ce239b3c908e842163f1d57cbb4ba43fd0a` |
| `external/TRACTOR` | genesys-neu/TRACTOR | `f2f052cbf541e25f561fae0a9ae8dbe4a9931702` |

Other: [Open5GS](https://open5gs.org) (system packages), O-RAN SC AIMLFW L release (`aimlfw-dep`, branch `l-release`).

Build srsRAN with ZMQ support (libzmq + czmq) following the upstream docs, then copy `ran/configs/*` next to the binaries.
Prebuilt `gnb`, `srscu` and `srsdu` binaries (Ubuntu, from the commit above) are in `ran/docker/` for the Docker image.

## Configuration
Secrets are not in the repo.
- Python: copy `.env.example` → `.env`, set `INFLUXDB_URL` and `INFLUXDB_TOKEN`.
- Dashboard: copy `frontend/config.example.js` → `frontend/config.js`.

See [docs/RUNNING.md](docs/RUNNING.md) to run everything end to end.
