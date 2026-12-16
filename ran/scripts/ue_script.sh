#!/bin/bash
# Start the srsUE (ZMQ virtual radio)
cd ${SRSRAN_DIR:-/home/snsrl/srsRAN_main}/srsRAN_4G/build/srsue/src
sudo ./srsue ue_zmq.conf
