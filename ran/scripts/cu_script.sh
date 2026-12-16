#!/bin/bash
# Start the srsRAN CU (split CU/DU over ZMQ)
cd ${SRSRAN_DIR:-/home/snsrl/srsRAN_main}/srsRAN_Project/build/apps/cu
sudo ./srscu -c ./cu_zmq.yaml
