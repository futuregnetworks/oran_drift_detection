# Running the testbed

Hosts used in our deployment (adjust to yours):

| Host | Role |
|---|---|
| `10.230.4.41` | Open5GS core network, Kubernetes (`continuous-operation` pod running `watch.py`) |
| `10.230.4.42` | srsRAN CU + DU, srsUE, O-RAN SC near-RT RIC (docker compose), KPM xApp, script-runner |
| `10.230.4.50` / `.52` | O-RAN AIMLFW (L release): InfluxDB, Training Manager, Kubeflow, model serving |

## 1. Core network (10.230.4.41)
```bash
sudo systemctl restart open5gs-*
sudo systemctl status open5gs-*
```

## 2. RIC, CU, DU, UE (10.230.4.42) — run as root, one terminal each, in this order
```bash
./ran/scripts/xapp_script.sh        # near-RT RIC (docker compose up)
./ran/scripts/cu_script.sh          # srsCU
./ran/scripts/du_script.sh          # srsDU, E2 agent -> 10.0.2.10 (e2term)
./ran/scripts/ue_script.sh          # srsUE over ZMQ
```
Generate UL traffic (as normal user):
```bash
./data-collection/traffic/ulscript.sh
```
Watch live KPMs (UL/DL throughput) and push them to InfluxDB:
```bash
./ran/scripts/real_time_kpimon.sh
```
Copy `ric/xapps/*` into `oran-sc-ric/xApps/python/` first (see `ric/README.md`).

## 3. Drift detection (10.230.4.41)
```bash
kubectl get pods --all-namespaces
./drift_detect.sh          # exec into the continuous-operation pod
./run_watch.sh             # inside the pod: starts watch.py
```

## 4. Dashboard
```bash
cd script-runner && npm install && node index.js   # on the testbed host
cp frontend/config.example.js frontend/config.js   # fill in hosts + token
python -m http.server 8000 --directory frontend    # open http://localhost:8000
```
