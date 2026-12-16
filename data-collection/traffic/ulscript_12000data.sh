#!/bin/bash
# Long UL ramp (20-25 Mbps) used to build the 12000-sample datasets
iperf -c 10.45.0.1 -u -b 20M -i 1 -t 2000
iperf -c 10.45.0.1 -u -b 21M -i 1 -t 2000
iperf -c 10.45.0.1 -u -b 22M -i 1 -t 2000
iperf -c 10.45.0.1 -u -b 23M -i 1 -t 2000
iperf -c 10.45.0.1 -u -b 24M -i 1 -t 2000
iperf -c 10.45.0.1 -u -b 25M -i 1 -t 2000
