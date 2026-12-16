#!/bin/bash
# Start the srsRAN DU and connect its E2 agent to the RIC E2 termination (10.0.2.10)
cd ${SRSRAN_DIR:-/home/snsrl/srsRAN_main}/srsRAN_Project/build/apps/du
sudo ./srsdu -c ./du_zmq.yaml e2 --addr="10.0.2.10" --bind_addr="${DU_BIND_ADDR:-10.230.4.42}"
