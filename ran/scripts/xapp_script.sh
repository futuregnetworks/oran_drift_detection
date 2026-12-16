#!/bin/bash
# Bring up the O-RAN SC near-RT RIC (docker compose)
cd ${ORAN_SC_RIC_DIR:-/home/snsrl/oran-sc-ric}
docker compose up
